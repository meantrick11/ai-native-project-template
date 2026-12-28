"""把已核实的本地事实送入决策器，不接受外部传入的 PASS。"""
import json
from pathlib import Path
import subprocess

from . import tasks, ruleset, environment, contracts, authorization, git_policy, lifecycle
from .gates import Decision as D, Fact, decide
from .repository import git, head, preflight, snapshot
from .report import report
from .evidence import digest
from .config import policy
from .validation import require

ERRORS = (ValueError, OSError, subprocess.SubprocessError)


_READ = object()


def settings(root, config=_READ):
    path = root / "governance.json"
    if config is _READ:
        if not path.exists():
            return None
        config = json.loads(path.read_text(encoding="utf8"))
    require(isinstance(config, dict) and set(config) - {"contract"} == {"item", "route", "stages", "project_checks"},
            "治理配置不完整")
    route, stages = config["route"], config["stages"]
    require(isinstance(route, list) and route and isinstance(stages, dict)
            and isinstance(config["item"], str) and config["item"].strip(), "缺少工作项或阶段")
    lifecycle.validate(route, route)
    require(set(route) == set(stages), "阶段配置不匹配")
    for rule in stages.values():
        require(isinstance(rule, dict) and set(rule) == {"files", "roles"}
                and isinstance(rule["files"], list) and rule["files"]
                and all(isinstance(x, str) and x for x in rule["files"])
                and isinstance(rule["roles"], list)
                and all(x in ("human", "review") for x in rule["roles"]), "阶段门禁无效")
    checks = config["project_checks"]
    specs = policy(root)
    require(isinstance(checks, list) and checks and all(isinstance(x, str) and
            x in specs for x in checks) and len(set(checks)) == len(checks)
            and any(x not in ("context", "harness") for x in checks),
            "请接入项目自己的必检命令")
    if "contract" in config:
        spec = config["contract"]
        require(isinstance(spec, dict) and set(spec) == {"path", "approval"}
                and isinstance(spec["path"], str) and spec["path"].strip()
                and type(spec["approval"]) is bool, "计划配置需要 path 和布尔 approval")
    return config


def plan(root, cfg=None):
    if cfg is None:
        cfg = settings(root)
        auto = (ruleset.load(root) or {}).get("tasks")
        if auto:
            item = tasks.active(root)
            require(item, "没有活动任务")
            return tasks.plan(root, item, auto["checks"])
    require(cfg and "contract" in cfg, "尚未配置 contract，沿用旧版产物规则")
    folder = lifecycle.locate(root, cfg["item"]).parent
    name = cfg["contract"]["path"]
    lifecycle.artifacts(folder, [name])
    path = folder / name
    require(path.resolve() == path and ".." not in Path(name).parts, "计划不能通过链接或上级路径读取")
    rel = path.relative_to(root).as_posix()
    listed = git(root, "--literal-pathspecs", "ls-files", "--cached", "--others",
                 "--exclude-standard", "-z", "--", rel)
    require(rel.encode() in listed.split(b"\0"), "计划必须纳入验证快照")
    text = path.read_text(encoding="utf8")
    data = contracts.parse(text)
    contracts.validate(data, cfg["project_checks"])
    if head(root) and git(root, "--literal-pathspecs", "ls-tree", "HEAD", "--", rel):
        old = contracts.parse(git(root, "show", "HEAD:" + rel).decode())
        contracts.validate(old, cfg["project_checks"])
        contracts.revision(old, data)
    return dict(data, digest=digest(text.encode()), item=cfg["item"],
                approval_required=cfg["contract"]["approval"])


def brief(root):
    state = status(root, with_evidence=False)
    data = plan(root)
    index = lifecycle.locate(root, state["item"]).read_text(encoding="utf8")
    progress = contracts.progress(index, data)
    trace = {}
    details = {}
    if state["stage"] in ("implementation", "implementation-plan", "DRAFT", "PLAN_REVIEW", "RUNNING"):
        details.update(background=data["background"], approach=data["approach"],
                       planned_steps=data["steps"])
    else:
        details.update(approval_required=data.get("approval_required", True), history=state["history"])
    try:
        verified = report(root)
        state["evidence"] = "verified"
        results = verified["checks"]
        details["run"] = verified["run"]
        trace = {r["id"]: {n: results[n] for n in r["checks"]} for r in data["acceptance"]}
    except ERRORS as exc:
        state["evidence"] = "rerun"
        details["warning"] = str(exc)
    require(state["inputs"] == snapshot(root), "摘要生成期间工作树变化")
    return dict(objective=data["objective"], stage=state["stage"], item=data["item"],
                details=details, revision=data["revision"], declared_progress=progress,
                expected=data["outcomes"], scope=data["scope"], risks=data["risks"],
                permissions=data["permissions"], decisions=data["decisions"],
                steps=len(data["steps"]), acceptance=data["acceptance"],
                evidence=state["evidence"], trace=trace, following=state["following"],
                review="仅显示技术依据，业务判据需另行复核")


def status(root, with_evidence=True):
    cfg = settings(root)
    state = {"inputs": snapshot(root), "item": None}
    if cfg:
        item, route = cfg["item"], cfg["route"]
        stage, history, proposed = lifecycle.recover(root, item, route)
        state.update(item=item, stage=stage, history=history, proposed=proposed,
                     following=route[route.index(stage)+1:][:1])
    auto = (ruleset.load(root) or {}).get("tasks")
    if auto:
        item = tasks.active(root)
        if item:
            events = tasks.store.read(root, item)["events"]
            state.update(item=item, stage=events[-1]["state"], history=[e["state"] for e in events],
                         following=[], proposed=False)
    if not with_evidence:
        return state
    try:
        report(root)
        state["evidence"] = "verified"
    except ERRORS:
        state["evidence"] = "rerun"
    return state


def unchanged_policy(root):
    # 已提交策略发生变化时，交由仓库外审查，不能用新配置自行批准。
    if not head(root):
        return
    files = ("harness.json", "git-policy.json", "governance.json", "rules.json")
    for name in files:
        if git(root, "ls-tree", "HEAD", "--", name):
            old = git(root, "show", "HEAD:" + name).replace(b"\r\n", b"\n")
            if name == "harness.json":
                prior = json.loads(old)
                current = json.loads((root / name).read_text(encoding="utf8"))
                policy(root)
                require(prior.get("environment") == current.get("environment"),
                        "环境策略变化，需独立审查")
                require(all(current["checks"].get(k) == prior["checks"][k]
                            for k in prior["required"]), "既有必检命令变化，需独立审查")
                continue
            require((root / name).read_bytes().replace(b"\r\n", b"\n") == old,
                    f"策略变更需独立审查 {name}")


def gate(root, action, staged=False, title=None):
    required = {"policy": "machine", "tests": "machine", "git": "machine"}
    facts, requests = [], {}
    start = snapshot(root)

    def check(name, fn, failure=D.BLOCKED):
        try:
            fn()
            facts.append(Fact(name, "machine", D.ALLOW, "已核实"))
        except ERRORS as exc:
            facts.append(Fact(name, "machine", failure, str(exc), "修复并重新验证"))

    check("policy", lambda: unchanged_policy(root), D.DENY)
    check("environment", lambda: environment.ensure(root))
    required["environment"] = "machine"
    required["files"] = "machine"
    check("files", lambda: ruleset.enforce(root), D.DENY)
    check("tests", lambda: report(root))

    def inspect_git():
        if title is not None:
            git_policy.subject(title, git_policy.load(root))
        preflight(root, delivery=True, staged=staged)

    check("git", inspect_git, D.DENY)
    cfg = settings(root)
    auto = (ruleset.load(root) or {}).get("tasks")
    if auto:
        required["task"] = "machine"
        check("task", lambda: tasks.delivery(root, auto, title))
    if action == "ready":
        require(cfg or auto, "尚未接入项目工作流与检查")
    if cfg:
        item, route = cfg["item"], cfg["route"]
        stage, history, proposed = lifecycle.recover(root, item, route)
        rule = cfg["stages"][stage]
        folder = lifecycle.locate(root, item).parent
        required["artifacts"] = "machine"
        check("artifacts", lambda: lifecycle.artifacts(folder, [
            name for s in route[:route.index(stage)+1] for name in cfg["stages"][s]["files"]]))
        common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
                      .decode().strip()) / "harness-approval"
        roles = set(rule["roles"])
        contract = {}
        if "contract" in cfg:
            required["contract"] = "machine"
            check("contract", lambda: contract.update(plan(root)), D.DENY)
            if cfg["contract"]["approval"]:
                roles.add("human")
        for role in sorted(roles):
            required[role] = role
            target = dict(start, action=action, item=item, stage=stage, history=history, role=role,
                          repository=str(common.parent))
            if contract:
                target["contract"] = contract["digest"]
            requests[role] = target
            signature = common / (role + ".sig")
            if not signature.exists():
                continue
            try:
                expires = int((common / (role + ".expires")).read_text())
                authorization.verify(common / "allowed_signers", signature, target, expires,
                                     role, common / "used")
                facts.append(Fact(role, role, D.ALLOW, "签名已核实"))
            except ERRORS as exc:
                facts.append(Fact(role, role, D.DENY, str(exc), "重新申请签名"))
    require(start == snapshot(root), "决策期间输入变化")
    decision, issues = decide(required, facts)
    return dict(decision=decision, issues=[vars(f) for f in issues], requests=requests)
