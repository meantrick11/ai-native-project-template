"""独立的工作项状态迁移与依赖校验，不访问文件系统。"""
import re
from .validation import require

EDGES = {
    "submit": ({"DRAFT"}, "PLAN_REVIEW"),
    "start": ({"PLAN_REVIEW"}, "RUNNING"),
    "review": ({"RUNNING"}, "REVIEW"),
    "accept": ({"REVIEW"}, "ACCEPTED"),
    "reject": ({"REVIEW"}, "REWORK"),
    "fail": ({"RUNNING", "REVIEW"}, "FAILED"),
    "retry": ({"FAILED", "REWORK"}, "RUNNING"),
    "revise": ({"PLAN_REVIEW", "REWORK", "FAILED", "RUNNING"}, "DRAFT"),
}
TERMINAL = {"ACCEPTED", "CANCELLED"}


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value),
            "工作项编号仅支持字母、数字、下划线和连字符")
    return value


def dependencies(graph, item, archived):
    visiting, done = set(), set()

    def walk(key):
        identifier(key)
        require(key not in visiting, "循环依赖 " + key)
        if key in done:
            return
        require(key in graph, "缺失依赖 " + key)
        visiting.add(key)
        refs = graph[key]
        require(isinstance(refs, list) and all(identifier(x) for x in refs)
                and len(set(refs)) == len(refs), "依赖无效或重复")
        for dep in refs:
            walk(dep)
            require(dep in archived, "前置项未成功归档 " + dep)
        visiting.remove(key)
        done.add(key)

    walk(item)


def advance(state, action, previous=None):
    require(state not in TERMINAL, "已结束的任务不能重写")
    if action == "cancel":
        return "CANCELLED"
    if action == "block" and state != "BLOCKED":
        return "BLOCKED"
    if action == "resume" and state == "BLOCKED":
        return previous
    require(action in EDGES and state in EDGES[action][0], f"禁止迁移 {state} -> {action}")
    return EDGES[action][1]


def replay(events):
    require(isinstance(events, list) and events, "缺少任务历史")
    state = previous = None
    for i, event in enumerate(events):
        require(isinstance(event, dict) and isinstance(event.get("action"), str)
                and isinstance(event.get("reason"), str) and event["reason"].strip()
                and event.get("time"), "事件字段缺失")
        action = event["action"]
        if i == 0:
            require(action == "create", "任务历史起点错误")
            state = "DRAFT"
        else:
            previous, state = state, advance(state, action, previous)
        require(state == event.get("state"), "事件状态与历史不符")
    return state
