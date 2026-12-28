import json
import shutil
import subprocess
import sys
from unittest import TestCase, mock

import test_adoption
from harness_core import adoption, control, environment, workspace
from harness_core.workflow import verify


class Reliability(TestCase):
    setUp = test_adoption.Project.setUp
    git = test_adoption.Project.git
    write = test_adoption.Project.write
    commit = test_adoption.Project.commit

    def test_interruption_and_repeat(self):
        target = self.root / "governance.json"
        target.unlink()
        intent = adoption.recover(self.root)["intent"]
        with mock.patch.object(adoption.os, "link", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                adoption.recover(self.root, intent)
        self.assertFalse(target.exists())
        self.assertEqual(adoption.recover(self.root, intent)["state"], "created")
        before = target.stat().st_mtime_ns
        self.assertEqual(adoption.recover(self.root, intent)["state"], "complete")
        self.assertEqual(target.stat().st_mtime_ns, before)

    def test_conflict(self):
        self.write("governance.json", "partial")
        with self.assertRaises(ValueError):
            adoption.recover(self.root)
        self.assertEqual((self.root / "governance.json").read_text(), "partial")

    def test_stale_intent(self):
        (self.root / "governance.json").unlink()
        intent = adoption.recover(self.root)["intent"]
        self.cfg["stages"]["implementation"]["roles"] = ["human"]
        self.write("governance.draft.json", json.dumps(self.cfg))
        with self.assertRaises(ValueError):
            adoption.recover(self.root, intent)

    def test_worktree_identity(self):
        self.commit()
        linked = self.base / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        a, b = workspace.inspect(self.root), workspace.inspect(linked)
        self.assertEqual(a["repository"], b["repository"])
        self.assertNotEqual(a["worktree"], b["worktree"])
        self.assertIsNone(b["upstream_tip"])

    def test_candidate(self):
        self.commit()
        verify(self.root)
        ref = self.git("rev-parse", "HEAD").decode().strip()
        self.assertEqual(workspace.candidate(self.root, ref)["commit"], ref)
        self.write("untracked", "new")
        verify(self.root)
        with self.assertRaises(ValueError):
            workspace.candidate(self.root, ref)

    def test_environment(self):
        cfg = json.loads((self.root / "harness.json").read_text())
        cfg["environment"] = dict(variables=["HARNESS_TEST_VAR"], tools=["git"], effects=False)
        self.write("harness.json", json.dumps(cfg))
        with mock.patch.object(environment, "getenv", return_value=""):
            with self.assertRaises(ValueError):
                verify(self.root)
        with mock.patch.object(environment, "getenv", return_value="hidden-value"):
            self.assertNotIn("hidden-value", str(environment.inspect(self.root)))
            verify(self.root)
            cfg["environment"]["effects"] = True
            self.write("harness.json", json.dumps(cfg))
            with self.assertRaises(ValueError):
                verify(self.root)

    def test_cli_copy_and_resume(self):
        import test_contracts
        from pathlib import Path
        shutil.copytree(Path(__file__).parent, self.root / ".harness")
        (self.root / "governance.json").unlink()
        self.cfg["contract"] = {"path": "plan.md", "approval": False}
        self.write("governance.draft.json", json.dumps(self.cfg))
        self.write("work/active/A/plan.md", "```harness-plan\n" + json.dumps(test_contracts.sample())
                   + "\n```\n")

        def cli(*args, expected=0):
            run = subprocess.run([sys.executable, "-B", "-X", "utf8", ".harness/harness.py", *args],
                                 cwd=self.root, capture_output=True, timeout=30)
            self.assertEqual(run.returncode, expected, run.stderr)
            return run.stdout

        token = json.loads(cli("recover", "preview"))["intent"]
        cli("recover", "resume", "--intent", "wrong", expected=1)
        for expected in ("created", "complete"):
            data = json.loads(cli("recover", "resume", "--intent", token))
            self.assertEqual(data["state"], expected)
        self.assertEqual(json.loads(cli("plan"))["item"], "A")
        self.commit()
        cli("verify")
        self.assertEqual(json.loads(cli("ready"))["decision"], "ALLOW")
        self.assertTrue(json.loads(cli("brief"))["trace"])
        commit = self.git("rev-parse", "HEAD").decode().strip()
        cli("candidate", "--ref", commit)
        cli("candidate", "--ref", "HEAD", expected=1)
        self.assertFalse(json.loads(cli("workspace"))["remote_verified"])
        self.assertFalse(json.loads(cli("environment"))["configured"])
