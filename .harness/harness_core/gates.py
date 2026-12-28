"""仅合并已核实的事实。事实来源和可信度由适配器校验。"""
from dataclasses import dataclass
from enum import StrEnum


class Decision(StrEnum):
    DENY = "DENY"
    BLOCKED = "BLOCKED"
    UNKNOWN = "UNKNOWN"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    ALLOW = "ALLOW"


@dataclass(frozen=True)
class Fact:
    name: str
    source: str
    decision: Decision
    reason: str
    next_step: str = ""


def decide(required, facts):
    """按严重程度合并；未知来源、空策略和重复输入不可放行。"""
    issues = []
    seen = set()
    if not required:
        issues.append(Fact("policy", "machine", Decision.UNKNOWN, "没有必要门禁", "检查策略"))
    for f in facts:
        if (f.name in seen or f.source not in ("machine", "review", "human")
                or required.get(f.name) != f.source or not isinstance(f.decision, Decision)
                or not f.reason.strip()):
            issues.append(Fact(f.name, "machine", Decision.BLOCKED, "重复或不可信输入", "核对来源"))
        if isinstance(f.decision, Decision) and f.decision is not Decision.ALLOW:
            issues.append(f)
        seen.add(f.name)
    for name, source in required.items():
        if name not in seen:
            pending = source in ("review", "human")
            issues.append(Fact(name, source, Decision.REQUIRE_APPROVAL if pending else Decision.UNKNOWN,
                               "缺少必要事实", "请求独立决定" if pending else "补充验证"))
    issues.sort(key=lambda f: (list(Decision).index(f.decision), f.name))
    return (issues[0].decision if issues else Decision.ALLOW), issues
