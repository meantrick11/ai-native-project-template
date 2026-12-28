"""项目级机器检查。只记录技术事实，保留 Workflow 原有状态归属。"""

import argparse
import json
from harness_core import adoption, control, hooks, environment, workspace, tasks, ruleset
from harness_core.coverage import coverage
from harness_core.report import report
from pathlib import Path
import subprocess
import sys

from harness_core.config import policy
from harness_core import git_policy
from harness_core.evidence import digest
from harness_core.repository import cache, git, head, preflight, snapshot
from harness_core.results import evaluate, normalize
from harness_core.subject import check_subject
from harness_core.validation import require
from harness_core.workflow import audit, latest, verify

ROOT = Path(__file__).resolve().parents[1]


def task_command():
    parser = argparse.ArgumentParser(prog="harness.py task")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("create", "show", "archive", "recover", "block", "resume", "cancel",
                 *tasks.state.EDGES):
        action = actions.add_parser(name)
        action.add_argument("item")
        if name in ("create", "archive"):
            action.add_argument("--branch", required=True)
        if name == "create":
            action.add_argument("--goal", required=True)
            action.add_argument("--depends", nargs="*", default=[])
        elif name not in ("show", "archive", "recover"):
            action.add_argument("--reason", required=True)
    try:
        require(not git(ROOT, "rev-parse", "--show-prefix").strip(), "请在仓库根安装 Harness")
        result = tasks.run(ROOT, **vars(parser.parse_args(sys.argv[2:])))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"未通过 | {exc}")


def main():
    if sys.argv[1:2] == ["task"]:
        return task_command()
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["doctor", "verify", "audit", "preflight", "summary",
                        "status", "gate", "ready", "report", "inspect", "adapt", "apply", "hooks", "plan", "brief",
                        "recover", "workspace", "candidate", "environment", "rules", "task"])
    parser.add_argument("mode", nargs="?", choices=["preview", "install", "audit", "uninstall", "resume"])
    parser.add_argument("--intent")
    parser.add_argument("--ref")
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--subject")
    args = parser.parse_args()
    cmd = args.command
    if cmd == "recover":
        if args.mode not in (None, "preview", "resume") or (args.mode == "resume") != bool(args.intent):
            parser.error("请使用 recover preview 或 recover resume --intent <摘要>")
    elif args.intent is not None or args.mode and (cmd != "hooks" or args.mode == "resume"):
        parser.error("操作参数仅用于 hooks 或 recover")
    if (cmd == "candidate") != (args.ref is not None):
        parser.error("candidate 需要 --ref <完整提交 SHA>")
    if cmd not in ("preflight", "gate") and (args.staged or args.subject is not None):
        parser.error("提交选项仅用于 preflight 或 gate")
    try:
        require(not git(ROOT, "rev-parse", "--show-prefix").strip(), "请在仓库根安装 Harness")
        if cmd in ("inspect", "adapt", "hooks"):
            result = (hooks.manage(ROOT, args.mode or "preview") if cmd == "hooks"
                      else getattr(adoption, cmd)(ROOT))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if cmd == "rules":
            result = coverage(ROOT)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if result["files"] and result["files"]["violations"]:
                sys.exit(1)
            return
        if cmd == "workspace":
            print(json.dumps(workspace.inspect(ROOT), ensure_ascii=False, indent=2))
            return
        specs = policy(ROOT)
        if cmd == "recover":
            print(json.dumps(adoption.recover(ROOT, args.intent), ensure_ascii=False))
            return
        if cmd == "environment":
            print(json.dumps(environment.inspect(ROOT), ensure_ascii=False))
            environment.ensure(ROOT)
            return
        if cmd == "candidate":
            print(json.dumps(workspace.candidate(ROOT, args.ref), ensure_ascii=False))
            return
        cache(ROOT)
        if cmd in ("gate", "ready"):
            result = control.gate(ROOT, cmd, args.staged, args.subject)
            print(json.dumps(result, ensure_ascii=False))
            sys.exit(0 if result["decision"] == "ALLOW" else 1)
        actions = {"plan": control.plan, "brief": control.brief,
                   "status": control.status, "report": report, "apply": adoption.apply}
        if cmd in actions:
            print(json.dumps(actions[cmd](ROOT), ensure_ascii=False, indent=2))
            return
        if cmd == "doctor":
            git_policy.load(ROOT)
            ruleset.load(ROOT)
            control.settings(ROOT)
            snapshot(ROOT)
            print("配置可用 | 必检 " + ", ".join(specs))
            return
        if cmd == "verify":
            path = verify(ROOT)
        else:
            path = latest(ROOT)
        results = audit(ROOT, path)
        if cmd == "preflight":
            if args.subject is not None:
                git_policy.subject(args.subject, git_policy.load(ROOT))
            ruleset.enforce(ROOT)
            preflight(ROOT, delivery=True, staged=args.staged)
            audit(ROOT, path)
        if cmd == "summary":
            for name, record in results.items():
                print(f"{name} | exit={record['exit']} | {record['duration_ms']} ms")
        print(f"{cmd} 通过 | {len(results)} 项 | {path.relative_to(ROOT)} | 人工决策另记")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        if cmd in ("gate", "ready"):
            print(json.dumps({"decision": "BLOCKED", "issues": [{"reason": str(exc),
                              "next_step": "核对配置和输入后重试"}]}, ensure_ascii=False))
            sys.exit(1)
        sys.exit(f"未通过 | {exc}")


if __name__ == "__main__":
    main()
