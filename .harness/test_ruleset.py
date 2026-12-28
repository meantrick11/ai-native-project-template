"""规则反例和本地 Git 全生命周期。不调用远端服务。"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from harness_core import git_policy, ruleset, task_state, task_store
from harness_core.coverage import coverage
from harness_core.workflow import verify


class Rules(unittest.TestCase):
    def test_file_cases(self):
        for name, data in (("a.py", b"\xff"), ("a.md", b"\xef\xbb\xbftext"),
                           ("a.sql", b"a\r\n"), ("x.json", b"<<<<<<< HEAD"),
                           ("a.ts", b"-----BEGIN " + b"PRIVATE KEY-----"),
                           ("folder/.env", b"x"), ("node_modules/x", b"x")):
            with self.subTest(name=name):
                self.assertTrue(ruleset.inspect_file(name, data, ruleset.DEFAULT))
        self.assertIsNone(ruleset.inspect_file("ok.md", b"example\n", ruleset.DEFAULT))
        self.assertIsNone(ruleset.inspect_file("ok.png", b"\xff", ruleset.DEFAULT))

    def test_dependencies(self):
        task_state.dependencies({"A": ["B"], "B": []}, "A", {"B"})
        for graph in ({"A": ["B"]}, {"A": ["A"]}, {"A": ["B"], "B": ["A"]},
                      {"A": ["B"], "B": []}, {"A": ["B", "B"]}):
            with self.assertRaises(ValueError):
                task_state.dependencies(graph, "A", set())

    def test_replay(self):
        events = []
        for action, dest in (("create", "DRAFT"), ("submit", "PLAN_REVIEW"),
                             ("start", "RUNNING"), ("block", "BLOCKED"), ("resume", "RUNNING"),
                             ("fail", "FAILED"), ("retry", "RUNNING"), ("review", "REVIEW"),
                             ("reject", "REWORK"), ("revise", "DRAFT"), ("cancel", "CANCELLED")):
            events.append(task_store.event(action, dest, "fixture"))
            self.assertEqual(task_state.replay(events), dest)
        for history in (events[1:], events + [events[2]], events[:1] + [events[3], events[4]]):
            with self.assertRaises(ValueError):
                task_state.replay(history)

    def test_policy(self):
        cfg = dict(protected=["prod"], types=["feat"], branch_pattern=r"feature/.*")
        git_policy.branch("feature/A", cfg, "A")
        git_policy.subject("feat(api): [A] 新增查询", cfg, "A")
        for name in ("prod", "fix/A", "feature/A2"):
            with self.assertRaises(ValueError):
                git_policy.branch(name, cfg, "A")
        for title in ("feat: [AB] 不匹配", "bad", "fix: [A] 不是允许类型"):
            with self.assertRaises(ValueError):
                git_policy.subject(title, cfg, "A")


class Sandbox(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1]
        tmp = tempfile.TemporaryDirectory(dir=base / ".cache")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "demo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "trunk")
        self.git("config", "core.hooksPath", ".git/nohooks")
        self.write(".gitignore", ".cache/\n")
        self.spec = dict(version=1, tasks=dict(base="trunk", checks=["smoke"]),
                         quality=dict(test="smoke"))
        self.write("rules.json", json.dumps(self.spec))
        self.write("harness.json", json.dumps(dict(version=1, required=["smoke"],
                   checks={"smoke": dict(parser="exit", argv=["{python}", "-c", "print(1)"])})))

    def write(self, rel, text):
        (self.root / rel).write_bytes(text.encode())

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c",
                    "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=.git/nohooks", *args], cwd=self.root, stderr=subprocess.PIPE)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-qm", msg)

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", ".harness/harness.py", *args],
                                cwd=self.root, capture_output=True, timeout=25)
        self.assertEqual(result.returncode == 0, ok, (args, result.stdout, result.stderr))
        return result.stdout

    def test_rule_activation(self):
        for change in (dict(typo=1), dict(quality={"lint": "unknown"}), dict(text=[])):
            self.write("rules.json", json.dumps(dict(self.spec, **change)))
            with self.assertRaises(ValueError):
                ruleset.load(self.root)
        self.write("rules.json", json.dumps(self.spec))
        self.write("governance.json", "{}")
        with self.assertRaises(ValueError):
            ruleset.load(self.root)
        (self.root / "governance.json").unlink()
        self.write(".env", "example")
        with self.assertRaises(ValueError):
            verify(self.root)
        (self.root / ".env").unlink()
        self.assertEqual(coverage(self.root)["quality"]["test"]["status"], "RERUN")
        self.write("harness.json", (self.root / "harness.json").read_text().replace(
            "print(1)", "raise SystemExit(1)"))
        with self.assertRaises(ValueError):
            verify(self.root)

    def test_new_project_from_windows_checkout(self):
        # 空项目会扫描整个复制目录，已有仓库只检查变更会掩盖 CRLF。
        template = Path(__file__).resolve().parents[1]
        shutil.copytree(template / ".harness", self.root / ".harness")
        shutil.copyfile(template / ".gitattributes", self.root / ".gitattributes")
        self.commit("chore: 准备模板副本")
        clone = self.root.parent / "windows"
        self.git("-c", "core.autocrlf=true", "clone", "-q", ".", str(clone))
        for p in (clone / ".harness").rglob("*"):
            if p.suffix in (".md", ".py"):
                self.assertIsNone(ruleset.inspect_file(p.relative_to(clone).as_posix(),
                                  p.read_bytes(), ruleset.DEFAULT), p.name)

    def test_lifecycle_clone(self):
        shutil.copytree(Path(__file__).parent, self.root / ".harness")
        shutil.copyfile(Path(__file__).resolve().parents[1] / ".gitattributes", self.root / ".gitattributes")
        self.commit("chore: 初始化示例")
        task = lambda cmd, *args, **kw: self.cli("task", cmd, "A", *args, **kw)
        create = ("--branch", "feat/A", "--goal", "恢复查询")
        task("create", *create, "--depends", "missing", ok=False)
        task("create", *create)
        task("create", *create, ok=False)
        task("start", "--reason", "A", ok=False)
        task("submit", "--reason", "draft", ok=False)
        plan = "work/active/A/plan.json"
        doc = json.loads((self.root / plan).read_bytes())
        doc.update(background="列表超时", outcomes="可重试", scope="列表", approach="按钮",
                   steps=["复现", "修复"], risks="重复", permissions="本地", decisions="检查")
        doc["acceptance"][0]["expect"] = "恢复后只有一条数据"
        self.write(plan, json.dumps(doc))
        task("submit", "--reason", "送审")
        task("start", "--reason", "演练批准 AB", ok=False)
        task("start", "--reason", "演练批准 A")
        task("block", "--reason", "演练资源缺失")
        task("resume", "--reason", "资源就绪")
        task("review", "--reason", "复核")
        task("accept", "--reason", "演练验收 A", ok=False)
        task("reject", "--reason", "A 反例遗漏")
        task("retry", "--reason", "补充反例")
        self.write("check.py", "print(1)\n")
        task("review", "--reason", "复核修订")
        self.cli("verify")
        task("accept", "--reason", "演练验收 A")
        self.cli("verify")
        self.cli("gate", "--subject", "feat: 缺编号", ok=False)
        self.cli("ready")
        path = self.root / "work/active/A/task.json"
        sealed = path.read_bytes()
        path.write_bytes(sealed.replace("演练验收".encode(), "变更".encode()))
        task("show", ok=False)
        path.write_bytes(sealed)
        self.write("check.py", "print(2)\n")
        self.cli("verify")
        self.cli("gate", ok=False)
        self.write("check.py", "print(1)\n")
        self.cli("verify")
        self.git("add", "-A")
        self.cli("gate", "--staged", "--subject", "feat: [A] 完成查询")
        self.commit("feat: [A] 完成查询")
        task("archive", "--branch", "archive/A", ok=False)
        self.git("switch", "trunk")
        self.git("merge", "--no-ff", "feat/A", "-m", "chore: 整合 A")
        self.cli("verify")
        self.assertNotIn(b"\r", (self.root / "work/active/A/task.json").read_bytes())
        task("archive", "--branch", "archive/A")
        self.cli("verify")
        self.cli("gate", "--subject", "chore: [A] 归档")
        self.commit("chore: [A] 归档")
        self.git("switch", "trunk")
        self.git("merge", "--ff-only", "archive/A")
        dest = self.root.parent / "fresh"
        self.git("clone", "-q", "--no-local", ".", str(dest))
        self.root = dest
        receipt = task("recover")
        self.assertEqual(receipt, task("recover"))
        self.assertEqual(json.loads(receipt)["outcome"], "ACCEPTED")
        cached = self.root / ".cache/harness/receipts/A.json"
        cached.write_bytes(b"conflict")
        task("recover", ok=False)
        self.assertEqual(cached.read_bytes(), b"conflict")
        cached.write_bytes(task_store.encode(json.loads(receipt)))
        task("create", *create, ok=False)
        self.cli("task", "create", "B", "--goal", "检查", "--branch", "fix/B", "--depends", "A")
        self.cli("task", "cancel", "B", "--reason", "取消 B")
        self.write("extra.py", "print(2)\n")
        self.cli("verify")
        self.cli("gate", ok=False)
        self.write("work/archive/A/plan.json", "{}")
        task("recover", ok=False)
