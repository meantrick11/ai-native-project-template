"""报告配置、实际执行与人工判断，缺少结果不能冒充通过。"""
from pathlib import Path
import subprocess

from . import git_policy, hooks, ruleset
from .config import policy
from .repository import git
from .report import report


def coverage(root):
    cfg = ruleset.load(root)
    specs = policy(root)
    git_rules = git_policy.load(root)
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    hook_state = "NOT_INSTALLED"
    if (common / "harness-hooks/install.json").exists():
        try:
            hooks.manage(root, "audit")
            hook_state = "INSTALLED"
        except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError):
            hook_state = "DRIFT"
    try:
        audited = report(root)
        evidence = audited["run"]
    except (ValueError, OSError, subprocess.SubprocessError):
        evidence = None
    quality = dict.fromkeys(("lint", "typecheck", "test"), "NOT_CONFIGURED")
    for role, name in (cfg or {}).get("quality", {}).items():
        quality[role] = dict(check=name, status="VERIFIED" if evidence else "RERUN")
    scan = ruleset.scan(root, cfg) if cfg else None
    return dict(files=scan, file_rules={k: cfg[k] for k in ("text", "forbid")} if cfg else {},
                scope=cfg["scope"] if cfg else "NOT_CONFIGURED",
                checks=list(specs), quality=quality, verified_run=evidence,
                git=git_rules, subject="CHECK_ON_INPUT", hooks=hook_state,
                task_lifecycle="ENABLED" if cfg and cfg["tasks"] else "NOT_CONFIGURED",
                binding="BRANCH_AND_SUBJECT" if cfg and cfg["tasks"] else "NOT_CONFIGURED",
                review="REVIEW", acceptance="HUMAN", remote_protection="UNKNOWN")
