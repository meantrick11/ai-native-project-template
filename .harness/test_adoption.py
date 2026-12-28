"""用一次性仓库验证接入、拒绝、恢复与卸载。"""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

from harness_core import adoption, authorization, control, git_policy, hooks, lifecycle
from harness_core.results import evaluate
from harness_core.workflow import verify
from harness_core.repository import preflight

ROOT = Path(__file__).resolve().parents[1]


class Project(unittest.TestCase):
    def setUp(self):
        (ROOT / ".cache").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=ROOT / ".cache")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.git("init", "-q", "-b", "test")
        self.old = self.base / "old hooks"
        self.old.mkdir()
        self.git("config", "core.hooksPath", self.old.as_posix())
        self.write(".gitignore", ".cache/\n")
        self.write("harness.json", json.dumps({"version": 1, "required": ["smoke"],
                   "checks": {"smoke": {"parser": "exit", "argv": ["{python}", "-c", "print(1)"]}}}))
        self.write("work/active/A/index.md", '<!-- harness ["implementation"] -->\n')
        self.write("work/active/A/plan.md", "scope")
        self.cfg = adoption.adapt(self.root)["proposal"]
        self.cfg["project_checks"] = ["smoke"]
        self.write("governance.draft.json", json.dumps(self.cfg))
        adoption.apply(self.root)

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c",
                "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *args],
                cwd=self.root, stderr=subprocess.PIPE)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf8", newline="\n")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "test: 验证接入")

    def test_recovery(self):
        self.commit()
        for command in [("clone", "-q", ".", str(self.base / "clone")),
                        ("worktree", "add", "-q", "--detach", str(self.base / "linked"))]:
            self.git(*command)
            state = control.status(Path(command[-1]))
            self.assertEqual(state["stage"], "implementation")
            self.assertEqual(state["evidence"], "rerun")
        self.write("work/active/A/index.md", '<!-- harness ["verification"] -->\n')
        with self.assertRaises(ValueError):
            control.status(self.root)

    def test_stages(self):
        with self.assertRaises(FileExistsError):
            adoption.apply(self.root)
        self.commit()
        verify(self.root)
        self.assertEqual(control.gate(self.root, "ready")["decision"], "ALLOW")
        self.write("work/active/A/index.md", '<!-- harness ["implementation","verification"] -->\n')
        verify(self.root)
        self.assertEqual(control.gate(self.root, "ready")["decision"], "BLOCKED")
        self.write("work/active/A/verification.md", "manual review")
        verify(self.root)
        self.assertEqual(control.gate(self.root, "ready")["decision"], "REQUIRE_APPROVAL")
        self.write("governance.json", "{}")
        with self.assertRaises(ValueError):
            control.unchanged_policy(self.root)

    def test_hooks(self):
        shutil.copytree(ROOT / ".harness", self.root / ".harness")
        for name, body in [("pre-push", 'cat > .git/input\necho "$1" > .git/arg\nexit 7'),
                           ("commit-msg", 'grep -q reject "$1" && exit 8\nexit 0')]:
            path = self.old / name
            path.write_bytes(("#!/bin/sh\n" + body + "\n").encode())
            path.chmod(0o755)
        for mode in ("preview", "install", "install", "audit"):
            hooks.manage(self.root, mode)
        self.write(".git/refs-in", "refs\n")
        test = subprocess.run(["git", "hook", "run", "--to-stdin=.git/refs-in", "pre-push", "--", "origin"],
                              cwd=self.root, capture_output=True)
        self.assertEqual((self.root / ".git/input").read_bytes().strip(), b"refs")
        self.assertNotEqual(test.returncode, 0)
        self.assertEqual((self.root / ".git/arg").read_bytes().strip(), b"origin")
        verify(self.root)
        for title in ("bad", "test: reject"):
            self.git("add", "-A")
            with self.assertRaises(subprocess.CalledProcessError):
                self.git("commit", "-qm", title)
        try:
            self.commit()
        except subprocess.CalledProcessError as exc:
            self.fail(exc.stderr.decode(errors="replace"))
        hooks.manage(self.root, "uninstall")
        self.assertEqual(hooks.config(self.root), self.old.as_posix())

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH 未安装")
    def test_signed_approval(self):
        key = self.base / "key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        trust = self.base / "trust"
        trust.write_bytes(b"human " + key.with_suffix(".pub").read_bytes())
        expires = int(time.time()) + 180
        target = {"role": "human", "action": "publish", "head": "a"}
        msg = self.base / "request"
        msg.write_bytes(authorization.message(target, expires))
        subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(key), "-n", "project-harness",
                        str(msg)], check=True, capture_output=True)

        def check(data=target, expiry=expires, actor="human"):
            authorization.verify(trust, msg.with_suffix(".sig"), data, expiry,
                                 actor, self.base / "used", True)

        for change in ({"action": "merge"}, {"head": "b"}, {"role": "review"}):
            with self.assertRaises(ValueError):
                check(dict(target, **change))
        with self.assertRaises(ValueError):
            check(expiry=0)
        check()
        with self.assertRaises(ValueError):
            check()

    def test_required_check_removal(self):
        self.commit()
        self.write("harness.json", json.dumps({"version": 1, "required": ["dummy"],
                   "checks": {"dummy": {"parser": "exit", "argv": ["echo", "PASS"]}}}))
        with self.assertRaises(ValueError):
            control.unchanged_policy(self.root)
        with self.assertRaises(ValueError):
            control.settings(self.root)

    def test_timeout_and_startup(self):
        from harness_core.runner import execute
        for argv, code in [(["{python}", "-c", "import time; time.sleep(5)"], "timeout"),
                           (["missing-harness-command-12345"], "startup")]:
            self.assertEqual(execute(self.root, dict(argv=argv, cwd=".", timeout=1))[0], code)

    def test_custom_policy(self):
        self.write("git-policy.json", '{"protected":["test"],"types":["docs"]}')
        rules = git_policy.load(self.root)
        git_policy.subject("docs: 说明", rules)
        with self.assertRaises(ValueError):
            git_policy.subject("feat: 开发", rules)
        with self.assertRaises(ValueError):
            preflight(self.root, delivery=True)

    def test_groups(self):
        spec = dict(parser="groups", groups=["unit"])
        for passed, failed in [(0, 0), (1, 1), (True, 0), (2, 0)]:
            raw = json.dumps({"unit": dict(passed=passed, failed=failed, skipped=1)}).encode()
            if passed == 2:
                evaluate(spec, 0, raw, self.root)
            else:
                with self.assertRaises(ValueError):
                    evaluate(spec, 0, raw, self.root)
        with self.assertRaises(ValueError):
            evaluate(spec, 0, b"{}", self.root)

    def test_paths(self):
        for route in [["fix", "check"], ["plan", "build", "check"]]:
            lifecycle.validate(route, route)
            lifecycle.validate(route, route + [route[0]], route)
            for bad in [route + [route[-1]], route[1:], []]:
                with self.assertRaises(ValueError):
                    lifecycle.validate(route, bad)
        with self.assertRaises(ValueError):
            lifecycle.validate(["a", "b", "c"], ["a", "c"])
