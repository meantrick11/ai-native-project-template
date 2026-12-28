"""集成事实来自本地 Git，回执只是可重建缓存。"""
import json

from . import git_policy, task_store as store
from .repository import git, head, cache
from .task_state import TERMINAL
from .validation import require


def integrated(root, item, base, data):
    last = data["events"][-1]
    require(last["state"] in TERMINAL, "只能归档已验收或已取消的任务")
    path = f"work/active/{item}/task.json"
    rev = git(root, "log", "-1", "--format=%H", "--diff-filter=AM", "HEAD", "--", path).decode().strip()
    require(rev, "缺少已提交的封存记录，需要完整历史")
    require(json.loads(git(root, "show", rev + ":" + path)) == data, "归档与提交的封存记录不符")
    git(root, "merge-base", "--is-ancestor", rev, "refs/heads/" + base)
    git(root, "merge-base", "--is-ancestor", data["base"], rev)
    return rev


def ensure_tracked(root, path):
    name = path.relative_to(root).as_posix()
    require(not git(root, "ls-files", "--others", "-z", "--", name), "工作项有未跟踪或被忽略的文件")


def move(root, item, base, branch):
    src = store.folder(root, item)
    dst = store.folder(root, item, "archive")
    require(not dst.exists(), "目标已存在，禁止覆盖")
    data = store.read(root, item)
    require(not git(root, "status", "--porcelain"), "归档要求干净工作树")
    ensure_tracked(root, src)
    rev = integrated(root, item, base, data)
    tip = git(root, "rev-parse", "--verify", "refs/heads/" + base).decode().strip()
    require(head(root) == tip, "请先检出已集成的本地基线并复验")
    current = git(root, "branch", "--show-current").decode().strip()
    require(branch and not branch.startswith("-") and branch != base and branch != data["branch"], "请指定独立归档分支")
    git_policy.branch(branch, git_policy.load(root), item)
    from .report import report
    from .environment import ensure
    from .control import unchanged_policy
    ensure(root)
    unchanged_policy(root)
    verified = report(root)
    if current != branch:
        require(current == base, "应从基线创建归档分支")
        git(root, "switch", "-c", branch)
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dst)
    return dict(state="MOVED", integrated=rev, run=verified["run"],
                next="移动后复跑验证、核对并提交归档变更，再执行 recover")


def receipt(root, item, base, write=False):
    path = store.folder(root, item, "archive")
    require(not store.folder(root, item).exists(), "活动目录仍然存在")
    data = store.read(root, item, "archive")
    ensure_tracked(root, path)
    rel = path.relative_to(root).as_posix()
    require(not git(root, "diff", "--name-only", "HEAD", "--", rel), "归档内容尚未提交")
    rev = integrated(root, item, base, data)
    archive = git(root, "log", "-1", "--format=%H", "HEAD", "--", rel).decode().strip()
    require(archive and git(root, "ls-tree", "HEAD", "--", rel + "/task.json"), "缺少归档提交")
    git(root, "merge-base", "--is-ancestor", archive, "refs/heads/" + base)
    result = dict(item=item, outcome=data["events"][-1]["state"], integrated=rev,
                  archive=archive, remote_verified=False)
    if write:
        target = cache(root) / "receipts" / (item + ".json")
        require(target.resolve() == target, "回执路径异常")
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            require(target.read_bytes() == store.encode(result), "回执冲突，保留原件")
        else:
            with target.open("xb") as f:
                f.write(store.encode(result))
    return result
