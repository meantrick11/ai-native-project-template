"""在 index.md 里记录追加式阶段路径，拒绝跳步和改写已提交历史。"""
import json
import re
from pathlib import Path
from .validation import require
from .repository import git, head


def validate(route, history, previous=()):
    require(isinstance(route, list) and route and all(isinstance(x, str) and
            re.fullmatch("[a-z][a-z-]*", x) for x in route) and len(set(route)) == len(route),
            "非法工作流路径")
    require(history and history[0] == route[0] and list(previous) == history[:len(previous)],
            "阶段起点或历史冲突")
    for a, b in zip(history, history[1:]):
        require(a in route and b in route and (route.index(b) == route.index(a) + 1
                or route.index(b) < route.index(a)), "禁止跳步或重复迁移")
    return history[-1]


def parse(text):
    lines = re.findall(r"^<!-- harness (.+) -->$", text, re.M)
    require(len(lines) == 1, "index 需要唯一阶段记录")
    data = json.loads(lines[0])
    require(isinstance(data, list) and data, "无效阶段记录")
    return data


def locate(root, item):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", item), "非法工作项")
    folder = root / "work/active" / item
    path = folder / "index.md"
    require(path.resolve() == path and path.is_file()
            and not (root / "work/archive" / item).exists(), "工作项不存在、重复或链接")
    return path


def recover(root, item, route):
    path = locate(root, item)
    rel = path.relative_to(root).as_posix()
    old = []
    if head(root) and git(root, "ls-tree", "HEAD", "--", rel):
        original = git(root, "show", "HEAD:" + rel).decode()
        if "<!-- harness " in original:
            old = parse(original)
    history = parse(path.read_text(encoding="utf8"))
    current = validate(route, history, old)
    require(len(history) <= len(old) + 1, "每个基线仅允许新增一步")
    return current, history, len(history) > len(old)


def artifacts(folder, files):
    for name in files:
        path = folder / name
        require(not Path(name).anchor and path.resolve().is_relative_to(folder)
                and path.is_file() and path.read_bytes().strip(), f"缺少有效产物 {name}")
