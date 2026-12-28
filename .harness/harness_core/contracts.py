"""计划格式适配与纯规则。输入检查名必须来自项目配置。"""
import json
import re

from .validation import require

FIELDS = ("objective", "background", "outcomes", "scope", "approach", "risks",
          "permissions", "decisions")


def _unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "计划含重复字段")
    return obj


def parse(text):
    if not text.lstrip().startswith("{"):
        blocks = re.findall(r"^```harness-plan[ \t]*\n(.*?)^```[ \t]*$", text, re.M | re.S)
        require(len(blocks) == 1 and text.count("```harness-plan") == 1,
                "需要唯一的 harness-plan 代码块或 JSON 对象")
        text = blocks[0]
    return json.loads(text, object_pairs_hook=_unique)


def filled(value):
    return (isinstance(value, str) and value.strip().lower() not in
            ("", "-", "...", "todo", "tbd", "待填写", "待补充") and "待填写" not in value)


def validate(data, checks):
    require(isinstance(data, dict) and type(data.get("version")) is int
            and data["version"] == 1 and type(data.get("revision")) is int
            and data["revision"] > 0, "需要计划 version=1 和正整数 revision")
    require(set(data) <= set(FIELDS) | {"version", "revision", "steps", "acceptance"},
            "计划中有未知字段")
    for field in FIELDS:
        require(filled(data.get(field)), f"计划字段无效 {field}")
    steps = data.get("steps")
    require(isinstance(steps, list) and steps and all(map(filled, steps))
            and len({s.strip() for s in steps}) == len(steps), "步骤必须为非空、有序、不重复的动作")
    rows = data.get("acceptance")
    require(isinstance(rows, list) and rows, "缺少验收判据")
    ids, covered = set(), set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"id", "expect", "checks"}
                and isinstance(row["id"], str) and re.fullmatch(r"[\w.-]+", row["id"])
                and row["id"] not in ids and filled(row["expect"]), "判据编号重复或期望无效")
        ids.add(row["id"])
        names = row["checks"]
        require(isinstance(names, list) and names and all(isinstance(n, str) and n in checks
                for n in names) and len(set(names)) == len(names), f"{row['id']} 检查引用无效")
        covered.update(names)
    require(covered == set(checks), "未覆盖项目检查 " + ", ".join(sorted(set(checks) - covered)))


def revision(previous, current):
    if previous == current:
        return
    require(current["revision"] == previous["revision"] + 1, "计划变化须递增 revision")
    latest = {r["id"]: r["checks"] for r in current["acceptance"]}
    for row in previous["acceptance"]:
        require(set(row["checks"]) <= set(latest.get(row["id"], [])),
                f"不得删除已有判据或检查映射 {row['id']}")


def progress(index, plan):
    """显示人工进度，不将步骤勾选视作技术结果。"""
    rows = re.findall(r"^<!-- harness-progress (.+) -->$", index, re.M)
    if not rows:
        return None
    require(len(rows) == 1, "进度声明重复")
    value = json.loads(rows[0], object_pairs_hook=_unique)
    require(isinstance(value, dict) and set(value) == {"digest", "done", "blocker"}
            and value["digest"] == plan["digest"] and type(value["done"]) is int
            and 0 <= value["done"] <= len(plan["steps"]) and isinstance(value["blocker"], str),
            "进度声明无效或对应旧计划，请重新核对")
    n = value["done"]
    return dict(completed=plan["steps"][:n], remaining=plan["steps"][n:], blocker=value["blocker"])
