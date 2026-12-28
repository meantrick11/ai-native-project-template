import json
import unittest

import test_adoption
from harness_core import contracts, control
from harness_core.workflow import verify


def sample():
    return dict(version=1, revision=1, objective="连接失败后能恢复", background="超时后无提示",
                outcomes="重新请求可用", scope="错误处理", approach="显式重试",
                steps=["复现请求超时", "显示重试按钮"], risks="重复请求",
                permissions="仅本地", decisions="人工核对文案",
                acceptance=[dict(id="AC1", expect="重试成功只出现一条记录", checks=["smoke"])])


class ContractTests(unittest.TestCase):
    def test_adapters(self):
        text = json.dumps(sample())
        self.assertEqual(contracts.parse(text), contracts.parse("说明\n```harness-plan\n" + text + "\n```"))
        for body in ("{}", '{"a":1,"a":2}', text + text, "```harness-plan\n{}\n```\n" * 2):
            with self.assertRaises(ValueError):
                contracts.validate(contracts.parse(body), ["smoke"])

    def test_invalid_fields(self):
        for key, value in (("objective", "待填写"), ("steps", []), ("revision", True),
                           ("scope", "  "), ("risks", "TODO"), ("steps", ["x", "x"]),
                           ("acceptance", sample()["acceptance"] * 2)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                contracts.validate(dict(sample(), **{key: value}), ["smoke"])

    def test_coverage(self):
        for checks in (["other"], ["smoke", "extra"]):
            with self.assertRaises(ValueError):
                contracts.validate(sample(), checks)


class Integration(unittest.TestCase):
    setUp = test_adoption.Project.setUp
    git = test_adoption.Project.git
    write = test_adoption.Project.write
    commit = test_adoption.Project.commit

    def configure(self, approval=False):
        self.cfg["contract"] = {"path": "plan.json", "approval": approval}
        self.write("governance.json", json.dumps(self.cfg))
        self.write("work/active/A/plan.json", json.dumps(sample()))

    def test_brief_and_gate(self):
        self.configure()
        self.assertEqual(control.brief(self.root)["evidence"], "rerun")
        verify(self.root)
        card = control.brief(self.root)
        self.assertEqual(card["trace"]["AC1"]["smoke"]["exit"], 0)
        self.assertEqual(control.gate(self.root, "ready")["decision"], "ALLOW")
        self.write("work/active/A/plan.json", json.dumps(dict(sample(), objective="")))
        verify(self.root)
        self.assertNotEqual(control.gate(self.root, "gate")["decision"], "ALLOW")

    def test_revision_and_history(self):
        self.configure()
        self.commit()
        for change in (dict(scope="扩围"), dict(revision=2, steps=["新步骤"])):
            data = dict(sample(), **change)
            if data["revision"] == 2:
                data["acceptance"][0]["id"] = "AC2"
            self.write("work/active/A/plan.json", json.dumps(data))
            with self.assertRaises(ValueError):
                control.plan(self.root)
        self.write("work/active/A/plan.json", json.dumps(dict(sample(), revision=2, scope="扩围")))
        self.assertEqual(control.plan(self.root)["revision"], 2)

    def test_approval_target(self):
        self.configure(True)
        verify(self.root)
        result = control.gate(self.root, "gate")
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        previous = result["requests"]["human"]
        self.write("work/active/A/plan.json", json.dumps(dict(sample(), objective="修订")))
        self.assertNotEqual(control.plan(self.root)["digest"], previous["contract"])

    def test_progress_is_versioned_and_not_evidence(self):
        self.configure()
        token = control.plan(self.root)["digest"]
        note = json.dumps(dict(digest=token, done=1, blocker="等待资源"))
        self.write("work/active/A/index.md", '<!-- harness ["implementation"] -->\n'
                   + f"<!-- harness-progress {note} -->\n")
        view = control.brief(self.root)
        self.assertEqual(view["declared_progress"]["remaining"], sample()["steps"][1:])
        self.assertFalse(view["trace"])
        self.write("work/active/A/plan.json", json.dumps(dict(sample(), scope="扩大")))
        with self.assertRaises(ValueError):
            control.brief(self.root)

    def test_ignored_plan(self):
        self.configure()
        self.write(".gitignore", ".cache/\nplan.json\n")
        with self.assertRaises(ValueError):
            control.plan(self.root)

    def test_verification_view(self):
        self.configure()
        self.commit()
        self.write("work/active/A/index.md", '<!-- harness ["implementation","verification"] -->')
        verify(self.root)
        view = control.brief(self.root)
        self.assertIn("history", view["details"])
        self.assertNotIn("planned_steps", view["details"])
        self.assertEqual(view["evidence"], "verified")
        self.assertEqual(control.gate(self.root, "ready")["decision"], "BLOCKED")
