"""自动工作项编排，复用验证、Git 与契约引擎，绝不自行提交。"""
import re
import tempfile
from pathlib import Path

from . import contracts, git_policy, ruleset, task_archive, task_state as state, task_store as store
from .evidence import digest
from .report import report
from .repository import cache, git, head, preflight, snapshot
from .validation import require


def active(root):
    items = [k for k, v in store.inventory(root).items() if v == "active"]
    require(len(items) <= 1, "存在多个自动活动工作项")
    return items[0] if items else None


def dependency_check(root, item, refs, base):
    graph = {item: refs}
    completed = set()
    items = store.inventory(root)
    todo = list(refs)
    while todo:
        key = state.identifier(todo.pop())
        if key in graph or key not in items:
            continue
        data = store.read(root, key, items[key])
        graph[key] = data["depends"]
        todo.extend(data["depends"])
        if items[key] == "archive" and data["events"][-1]["state"] == "ACCEPTED":
            task_archive.receipt(root, key, base)
            completed.add(key)
    state.dependencies(graph, item, completed)


def create(root, cfg, item, goal, branch, depends):
    folder = store.folder(root, item)
    require(not active(root), "已有未关闭任务")
    for area in ("active", "archive"):
        require(not any(p.name.casefold() == item.casefold() for p in (root / "work" / area).glob("*")),
                "工作项已存在")
    require(contracts.filled(goal) and "\n" not in goal and "\r" not in goal, "需提供单行目标")
    require(branch and not branch.startswith("-"), "请指定任务分支")
    git_policy.branch(branch, git_policy.load(root), item)
    require(head(root) and not git(root, "status", "--porcelain"), "创建前需要干净且已提交的基线")
    current = git(root, "branch", "--show-current").decode().strip()
    require(current == cfg["base"] and branch != current, "必须从指定基线创建")
    dependency_check(root, item, depends, cfg["base"])
    data = dict(version=1, item=item, branch=branch, base=head(root), depends=depends,
                events=[store.event("create", "DRAFT", goal)])
    draft = dict.fromkeys(contracts.FIELDS, "待填写")
    draft.update(version=1, revision=1, objective=goal, steps=["待填写"],
                 acceptance=[dict(id=f"AC{i}", expect="待填写", checks=[name])
                             for i, name in enumerate(cfg["checks"], 1)])
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache(root)) as tmp:
        stage = Path(tmp) / item
        stage.mkdir()
        (stage / "index.md").write_bytes(
            f"# {item}\n\n初始目标为 {goal}\n\n[计划](plan.json) · [状态与执行记录](task.json)\n".encode())
        (stage / "plan.json").write_bytes(store.encode(draft))
        (stage / "task.json").write_bytes(store.encode(data))
        git(root, "switch", "-c", branch)
        require(not folder.exists(), "工作项目录已存在")
        stage.rename(folder)
    return dict(item=item, state="DRAFT", branch=branch)


def plan(root, item, checks):
    folder = store.folder(root, item)
    path = folder / "plan.json"
    require(path.is_file() and path.resolve() == path, "缺少有效计划文件")
    text = path.read_text(encoding="utf8")
    doc = contracts.parse(text)
    contracts.validate(doc, checks)
    return dict(doc, digest=digest(text.encode()), item=item)


def validate(root, data, cfg):
    item = data["item"]
    folder = store.folder(root, item)
    require((folder / "index.md").is_file(), "缺少工作项入口")
    for name in ("task.json", "plan.json", "index.md"):
        rel = (folder / name).relative_to(root).as_posix()
        require(git(root, "ls-files", "--cached", "--others", "--exclude-standard", "--", rel),
                "工作项文件未纳入快照 " + name)
    branch = git(root, "branch", "--show-current").decode().strip()
    require(branch == data["branch"], "当前分支与工作项不符")
    git_policy.branch(branch, git_policy.load(root), item)
    dependency_check(root, item, data["depends"], cfg["base"])


def frozen(root, item):
    return snapshot(root, exclude=f"work/active/{item}/task.json")["source"]


def transition(root, cfg, item, action, reason):
    data = store.read(root, item)
    events = data["events"]
    old = events[-1]["state"]
    new = state.advance(old, action, events[-2]["state"] if len(events) > 1 else None)
    validate(root, data, cfg)
    facts = {}
    if action in ("start", "reject", "accept", "cancel"):
        require(reason and re.search(r"(?<![A-Za-z0-9_-])" + re.escape(item) + r"(?![A-Za-z0-9_-])", reason), "请提供含工作项编号的用户决定原话")
    if action in ("submit", "start", "review", "accept", "retry"):
        doc = plan(root, item, cfg["checks"])
        previous = next((e["plan"] for e in reversed(events) if e["action"] == "submit"), None)
        if action == "submit":
            if previous:
                contracts.revision(previous, doc)
            facts["plan"] = doc
        else:
            require(previous == doc, "已提交计划发生变化，请先修订再批准")
    if action in ("review", "accept"):
        ruleset.enforce(root)
        preflight(root, delivery=True)
        facts["source"] = frozen(root, item)
    if action == "accept":
        from .environment import ensure
        from .control import unchanged_policy
        ensure(root)
        unchanged_policy(root)
        review = next(e for e in reversed(events) if e["action"] == "review")
        require(review["source"] == facts["source"], "送审内容变化，请返工")
        facts["evidence"] = report(root)
    folder = store.folder(root, item)
    if new in state.TERMINAL:
        facts["files"] = store.manifest(folder)
    events.append(store.event(action, new, reason, **facts))
    state.replay(events)
    if new in state.TERMINAL:
        data["seal"] = digest(store.encode(data))
    store.save(folder / "task.json", data)
    return dict(item=item, state=new)


def run(root, action, item, *, goal=None, branch=None, depends=(), reason=None):
    cfg = (ruleset.load(root) or {}).get("tasks")
    require(cfg, "请先在 rules.json 启用自动工作项")
    state.identifier(item)
    if action == "show":
        area = store.inventory(root).get(item)
        require(area, "未知工作项")
        data = store.read(root, item, area)
        return dict(item=item, area=area, state=data["events"][-1]["state"], branch=data["branch"])
    if action == "recover":
        return task_archive.receipt(root, item, cfg["base"], write=True)
    if action == "archive":
        return task_archive.move(root, item, cfg["base"], branch)
    if action == "create":
        return create(root, cfg, item, goal, branch, list(depends))
    return transition(root, cfg, item, action, reason)


def delivery(root, cfg, title):
    item = active(root)
    if item:
        data = store.read(root, item)
        validate(root, data, cfg)
        last = data["events"][-1]
        require(last["state"] in state.TERMINAL, "尚未验收或取消")
        if last["state"] == "ACCEPTED":
            require(last.get("evidence") and last.get("source") == frozen(root, item),
                    "验收版本与实际交付不一致")
            plan(root, item, cfg["checks"])
        else:
            require(not git(root, "diff", "--name-only", data["base"], "--", ".",
                            f":(exclude)work/active/{item}/**")
                    and not git(root, "ls-files", "--others", "--exclude-standard", "--", ".",
                                f":(exclude)work/active/{item}/**"), "取消时只能交付任务记录")
    else:
        moved = [key for key, area in store.inventory(root).items() if area == "archive"
                 and git(root, "ls-tree", "HEAD", "--", f"work/active/{key}/task.json")]
        require(len(moved) == 1, "没有唯一待交付工作项或归档移动")
        item = moved[0]
        data = store.read(root, item, "archive")
        task_archive.integrated(root, item, cfg["base"], data)
        git_policy.branch(git(root, "branch", "--show-current").decode().strip(),
                          git_policy.load(root), item)
        exclude = [f":(exclude)work/{area}/{item}/**" for area in ("active", "archive")]
        require(not store.folder(root, item).exists()
                and not git(root, "diff", "--name-only", "HEAD", "--", ".", *exclude)
                and not git(root, "ls-files", "--others", "--exclude-standard", "--", ".", *exclude),
                "归档不能夹带其他变更")
    if title is not None:
        git_policy.subject(title, git_policy.load(root), item)
