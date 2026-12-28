"""只读工作区身份与本地提交树核对，不执行 fetch 或推送。"""
from pathlib import Path
import re

from .evidence import digest
from .repository import git, head, preflight, snapshot
from .report import report
from .validation import require


def inspect(root):
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    branch = git(root, "branch", "--show-current").decode().strip()
    upstream = ""
    if branch:
        upstream = git(root, "for-each-ref", "--format=%(upstream)",
                       "refs/heads/" + branch).decode().strip()
    tip = git(root, "rev-parse", "--revs-only", upstream).decode().strip() if upstream else ""
    return dict(repository=digest(str(Path(common.decode().strip()).resolve()).encode()),
                worktree=digest(str(root.resolve()).encode()), branch=branch, head=head(root),
                upstream=upstream or None, upstream_tip=tip or None, remote_verified=False,
                items=sorted(p.parent.name for p in (root / "work/active").glob("*/index.md")),
                dirty=bool(git(root, "status", "--porcelain")))


def candidate(root, ref):
    require(isinstance(ref, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", ref),
            "请提供本地完整提交 SHA")
    require(git(root, "cat-file", "-t", ref).strip() == b"commit", "目标不是提交")
    verified = report(root)
    preflight(root, candidate=ref)
    require(verified["inputs"] == snapshot(root), "候选核对期间输入变化")
    return dict(commit=ref, tree=git(root, "rev-parse", ref + "^{tree}").decode().strip(),
                verified_inputs=verified["inputs"], remote_verified=False)
