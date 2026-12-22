"""用另一份项目配置验证复制边界和模块契约。"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Modules(unittest.TestCase):
    def test_evidence_with_supplied_inputs(self):
        from harness_core import evidence

        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as tmp:
            root = Path(tmp)
            path = evidence.begin(root)
            inputs = {"source": "sample"}
            spec = {"parser": "exit"}
            item, error = evidence.record(root, path, "demo", spec, 0, b"example", 1)
            self.assertIsNone(error)
            evidence.finish(path, inputs, {"demo": item}, [])
            records = evidence.audit_records(root, path, {"demo": spec}, inputs)
            self.assertEqual(records["demo"], item)
            with self.assertRaises(ValueError):
                evidence.audit_records(root, path, {"demo": spec}, {"source": "changed"})

    def test_execution_without_repository(self):
        from harness_core.runner import execute
        from harness_core.results import evaluate

        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as tmp:
            root = Path(tmp)
            spec = dict(argv=["{python}", "-c", "print(42)"], cwd=".", timeout=10,
                        parser="exit")
            code, raw, elapsed = execute(root, spec)
            self.assertEqual(evaluate(spec, code, raw, root), b"42\n")
            self.assertGreaterEqual(elapsed, 0)
            self.assertFalse(list(root.iterdir()))

    def test_copy_and_adapt(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "experiment"], cwd=root, check=True)
            shutil.copytree(ROOT / ".harness", root / ".harness",
                            ignore=shutil.ignore_patterns("__pycache__"))
            (root / ".gitignore").write_bytes(b".cache/\n")
            (root / "tools").mkdir()
            (root / "tools/check.py").write_bytes(b"print('adapted')\n")
            config = {"version": 1, "required": ["local"], "checks": {
                "local": {"argv": ["{python}", "-B", "check.py"], "cwd": "tools",
                          "parser": "exit"}}}
            (root / "harness.json").write_text(json.dumps(config), encoding="utf8")

            def cli(*args, expected=0):
                run = subprocess.run([sys.executable, "-B", "-X", "utf8",
                                      str(root / ".harness/harness.py"), *args],
                                     cwd=root / "tools", capture_output=True, timeout=30)
                self.assertEqual(run.returncode, expected, run.stderr)
                return run.stdout

            cli("doctor")
            cli("verify")
            cli("audit")
            self.assertIn(b"local | exit=0", cli("summary"))
            cli("preflight", "--subject", "test: 校验项目适配")
            manifest, = (root / ".cache/harness").glob("*/manifest.json")
            data = json.loads(manifest.read_bytes())
            self.assertEqual(data["version"], 1)
            self.assertEqual(set(data["checks"]), {"local"})
            log = manifest.with_name("local.txt")
            self.assertEqual(log.read_bytes(), b"adapted\n")
            log.write_bytes(b"altered\n")
            cli("audit", expected=1)
            cli("preflight", expected=1)

    def setUp(self):
        (ROOT / ".cache").mkdir(exist_ok=True)
