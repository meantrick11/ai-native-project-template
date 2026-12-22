"""项目级机器检查。只记录技术事实，保留 Workflow 原有状态归属。"""

import argparse
from pathlib import Path
import subprocess
import sys

from harness_core.config import policy
from harness_core.evidence import digest
from harness_core.repository import cache, git, head, preflight, snapshot
from harness_core.results import evaluate, normalize
from harness_core.subject import check_subject
from harness_core.validation import require
from harness_core.workflow import audit, latest, verify

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["doctor", "verify", "audit", "preflight", "summary"])
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--subject")
    args = parser.parse_args()
    cmd = args.command
    if cmd != "preflight" and (args.staged or args.subject is not None):
        parser.error("提交选项仅用于 preflight")
    try:
        require(not git(ROOT, "rev-parse", "--show-prefix").strip(), "请在仓库根安装 Harness")
        specs = policy(ROOT)
        cache(ROOT)
        if cmd == "doctor":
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
                check_subject(args.subject)
            preflight(ROOT, delivery=True, staged=args.staged)
            audit(ROOT, path)
        if cmd == "summary":
            for name, record in results.items():
                print(f"{name} | exit={record['exit']} | {record['duration_ms']} ms")
        print(f"{cmd} 通过 | {len(results)} 项 | {path.relative_to(ROOT)} | 人工决策另记")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"未通过 | {exc}")


if __name__ == "__main__":
    main()
