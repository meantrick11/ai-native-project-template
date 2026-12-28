import unittest
from harness_core.gates import Decision as D, Fact, decide


class Gates(unittest.TestCase):
    def test_all_workflow_contracts(self):
        from pathlib import Path
        import tempfile
        from check_workflows import OUTPUTS, check
        from harness_core.lifecycle import artifacts
        root = Path(__file__).resolve().parents[1]
        check(root)
        with tempfile.TemporaryDirectory(dir=root / ".cache") as tmp:
            for stage, file in OUTPUTS.items():
                folder = Path(tmp) / stage
                folder.mkdir()
                with self.assertRaises(ValueError):
                    artifacts(folder, [file])
                (folder / file).write_bytes(b"review")
                artifacts(folder, [file])

    def test_priority(self):
        for a in D:
            for b in D:
                pair = [Fact("x", "machine", a, "test"), Fact("y", "review", b, "test")]
                for order in [pair, pair[::-1]]:
                    self.assertEqual(decide({"x": "machine", "y": "review"}, order)[0],
                                     min((a, b), key=list(D).index))

    def test_missing_and_forged(self):
        ok = Fact("test", "machine", D.ALLOW, "ran")
        self.assertEqual(decide({}, [])[0], D.UNKNOWN)
        self.assertEqual(decide({"test": "machine"}, [])[0], D.UNKNOWN)
        for role in ("review", "human"):
            self.assertEqual(decide({"test": "machine", "accept": role}, [ok])[0],
                             D.REQUIRE_APPROVAL)
            self.assertEqual(decide({"test": role}, [ok])[0], D.BLOCKED)
        self.assertEqual(decide({"test": "machine"}, [ok, ok])[0], D.BLOCKED)
        self.assertEqual(decide({"test": "machine"}, [Fact("test", "machine", "ALLOW", "x")])[0],
                         D.BLOCKED)
