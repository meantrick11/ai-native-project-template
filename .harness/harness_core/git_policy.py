"""项目可选的 Git 规则，调用者负责读取实际分支和标题。"""
import json
import re
from .validation import require
from .subject import check_subject

DEFAULT = {"protected": ["main", "master"], "types": []}


def load(root):
    path = root / "git-policy.json"
    rules = json.loads(path.read_text(encoding="utf8")) if path.exists() else DEFAULT
    require(isinstance(rules, dict) and set(rules) - {"branch_pattern"} == set(DEFAULT)
            and all(isinstance(values, list) and all(isinstance(v, str) and v.strip()
                                                     for v in values) for values in (rules["protected"], rules["types"]))
            and rules["protected"], "Git 策略缺失或无效")
    if "branch_pattern" in rules:
        pattern = rules["branch_pattern"]
        require(isinstance(pattern, str) and pattern.strip(), "分支表达式为空")
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ValueError("分支表达式无效") from exc
    return rules


def branch(name, rules, item=None):
    require(name and name not in rules["protected"], "请使用独立工作分支")
    if "branch_pattern" in rules:
        require(re.fullmatch(rules["branch_pattern"], name), "分支命名不符合项目策略")
    if item:
        require(re.search(r"(^|/)" + re.escape(item) + r"($|/)", name), "分支需含独立工作项路径段")


def subject(title, rules, item=None):
    check_subject(title)
    if item:
        require(f"[{item}]" in title, "提交标题缺少工作项编号")
    kind = title.split(":")[0].split("(")[0].rstrip("!")
    require(not rules["types"] or kind in rules["types"], "提交类型未获允许")
