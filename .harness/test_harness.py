"""用独立临时仓库验证门禁。只调用本地 Git，不访问远端。"""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

import harness as h
from check_context import check


class Documentation(unittest.TestCase):
    def test_harness_navigation(self):
        """接入指南移动或拆分时，检查工具文档及首页指向它们的链接。"""
        root = Path(__file__).resolve().parents[1]
        for doc in [root / "README.md", *(root / ".harness").glob("*.md")]:
            body = re.sub(r"(?ms)^\x60{3}.*?^\x60{3}.*?$", "", doc.read_text(encoding="utf8"))
            for href in re.findall(r"\]\(([^()\s]+)\)", body):
                if doc.parent == root and not href.startswith(".harness/"):
                    continue
                link = urlsplit(href)
                if link.scheme or link.netloc or link.path.startswith("/"):
                    continue
                target = doc.parent / unquote(link.path) if link.path else doc
                with self.subTest(doc=doc.name, link=href):
                    self.assertTrue(target.exists())
                    if link.fragment and target.parent == root / ".harness":
                        titles = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf8"), re.M)
                        anchors = [re.sub(r"[^\w -]", "", s.lower()).strip().replace(" ", "-")
                                   for s in titles]
                        self.assertIn(unquote(link.fragment), anchors)


class Gates(unittest.TestCase):
    def setUp(self):
        cache = Path(__file__).resolve().parents[1] / ".cache"
        cache.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=cache)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.git("init", "-q", "-b", "feature/test")
        self.git("config", "--local", "core.hooksPath", ".git/no-hooks")
        self.write(".gitignore", ".cache/\n")
        self.write("a file.txt", "base\n")
        self.git("add", "--", ".gitignore", "a file.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "test: 初始化隔离仓库")
        self.config()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE)

    def write(self, rel, content):
        file = self.root / rel
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf8", newline="\n")

    def config(self, program="print('OK')", parser="exit"):
        self.write("harness.json", json.dumps({
            "version": 1, "required": ["smoke"],
            "checks": {"smoke": {"argv": ["{python}", "-c", program], "parser": parser}}
        }))

    def test_run_and_audit(self):
        path = h.verify(self.root)
        h.audit(self.root, path)
        self.assertTrue((path / "smoke.txt").exists())
        (path / "smoke.txt").write_bytes(b"replacement")
        with self.assertRaises(ValueError):
            h.audit(self.root, path)

    def test_failing_command_cannot_be_overridden(self):
        self.config("raise SystemExit(9)")
        with self.assertRaises(ValueError):
            h.verify(self.root)
        run = next((self.root / ".cache/harness").glob("*/manifest.json"))
        data = json.loads(run.read_text(encoding="utf8"))
        self.assertEqual(data["checks"]["smoke"]["exit"], 9)
        data["passed"] = True
        run.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            h.audit(self.root, run.parent)

    def test_empty_suite(self):
        self.config("print('Ran 0 tests in 0.01s')", "unittest")
        with self.assertRaises(ValueError):
            h.verify(self.root)

    def test_input_drift(self):
        path = h.verify(self.root)
        self.write("new.txt", "untracked\n")
        with self.assertRaises(ValueError):
            h.audit(self.root, path)
        self.git("add", "--", "new.txt")
        second = h.verify(self.root)
        self.config("print(123)")
        with self.assertRaises(ValueError):
            h.audit(self.root, second)

    def test_index_and_untracked(self):
        self.write("a file.txt", "staged\n")
        self.git("add", "--", "a file.txt")
        before = self.git("ls-files", "--stage")
        self.write("新文件.txt", "content\n\n")
        with self.assertRaises(ValueError):
            h.preflight(self.root)
        self.write("新文件.txt", "content\n")
        h.preflight(self.root)
        self.assertEqual(before, self.git("ls-files", "--stage"))

    def test_config_not_optional(self):
        for bad in ["{}", '{"version":1,"required":[],"checks":{}}']:
            self.write("harness.json", bad)
            with self.assertRaises(ValueError):
                h.verify(self.root)

    def test_normalization(self):
        self.assertEqual(h.normalize(b"\x1b[33mFAIL\x1b[0m\r\n\r\n", self.root), b"FAIL\n")
        with self.assertRaises(ValueError):
            h.normalize(b"Authorization: Bearer example", self.root)

    def test_protected_branch(self):
        self.git("switch", "-c", "master")
        h.preflight(self.root)
        with self.assertRaises(ValueError):
            h.preflight(self.root, delivery=True)

    def test_unborn_branch(self):
        self.git("switch", "--orphan", "fresh")
        self.write(".gitignore", ".cache/\n")
        self.assertIsNone(h.snapshot(self.root)["head"])
        h.preflight(self.root, delivery=True)

    def test_staged_must_match(self):
        self.git("add", "--", "harness.json")
        h.preflight(self.root, staged=True)
        self.write("a file.txt", "different\n")
        with self.assertRaises(ValueError):
            h.preflight(self.root, staged=True)

    def test_subject(self):
        h.check_subject("feat(core)!: 新增检查")
        for bad in ("update", "FEAT: 大写", "fix:  ", "fix(): 无范围"):
            with self.assertRaises(ValueError):
                h.check_subject(bad)

    def test_raw_and_latest_run(self):
        path = h.verify(self.root)
        self.assertEqual(path, h.latest(self.root))
        (path.parent / "9999999999999999999-interrupted").mkdir()
        with self.assertRaises(ValueError):
            h.latest(self.root)
        (path / "raw/smoke").write_bytes(b"OK\n\n\n")
        with self.assertRaises(ValueError):
            h.audit(self.root, path)

    def test_context(self):
        for file in ("AGENTS.md", "README.md", ".agents/context-protocol.md",
                     ".agents/workflows/index.md", "work/README.md"):
            self.write(file, "ok")
        (self.root / "work/archive").mkdir()
        self.write("work/active/A/index.md", "[plan](plan.md)")
        with self.assertRaises(ValueError):
            check(self.root)
        self.write("work/active/A/plan.md", "ok")
        self.assertEqual(check(self.root), 1)
        self.write("work/archive/A/index.md", "duplicate")
        with self.assertRaises(ValueError):
            check(self.root)

    def test_invalid_directory(self):
        file = self.root / "harness.json"
        config = json.loads(file.read_text())
        config["checks"]["smoke"]["cwd"] = ".."
        self.write("harness.json", json.dumps(config))
        with self.assertRaises(ValueError):
            h.verify(self.root)

    def test_skipped_suite_and_valid_suite(self):
        raw = b"Ran 1 test in 0.01s\n\nOK"
        spec = {"parser": "unittest"}
        with self.assertRaises(ValueError):
            h.evaluate(spec, 0, raw + b" (skipped=1)\n", self.root)
        self.assertEqual(h.evaluate(spec, 0, raw, self.root), raw + b"\n")

    def test_mutating_command(self):
        self.config("from pathlib import Path; Path('changed').touch()")
        with self.assertRaisesRegex(ValueError, "工作树"):
            h.verify(self.root)
        with self.assertRaises(ValueError):
            h.audit(self.root, h.latest(self.root))
