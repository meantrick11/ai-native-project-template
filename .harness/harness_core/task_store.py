"""工作项存储。事件是唯一状态来源，归档身份由目录和历史核对。"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from . import task_state as state
from .contracts import _unique
from .evidence import digest
from .repository import git, head
from .validation import require


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def event(action, new, reason, **facts):
    require(isinstance(reason, str) and reason.strip(), "需提供具体原因或用户决定原话")
    return dict(action=action, state=new, reason=reason, time=datetime.now(timezone.utc).isoformat(), **facts)


def folder(root, item, area="active"):
    path = root / "work" / area / state.identifier(item)
    require(path.resolve() == path and not path.is_symlink(), "工作项路径不可为链接")
    return path


def inventory(root):
    found = {}
    seen = set()
    for area in ("active", "archive"):
        base = root / "work" / area
        require(base.resolve() == base, "工作区不可通过链接访问")
        for p in base.glob("*/task.json"):
            key = p.parent.name
            require(key.casefold() not in seen, "工作项编号冲突 " + key)
            seen.add(key.casefold())
            found[key] = area
    return found


def read(root, item, area="active"):
    path = folder(root, item, area) / "task.json"
    require(path.resolve() == path and path.is_file(), "任务记录不存在或路径异常")
    data = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    require(isinstance(data, dict) and data.get("item") == item and data.get("version") == 1
            and isinstance(data.get("depends"), list) and isinstance(data.get("branch"), str)
            and isinstance(data.get("base"), str), "无效任务记录")
    state.replay(data.get("events"))
    rel = path.relative_to(root).as_posix()
    if head(root) and git(root, "ls-tree", "HEAD", "--", rel):
        old = json.loads(git(root, "show", "HEAD:" + rel))
        require(old["events"] == data["events"][:len(old["events"])]
                and all(old[k] == data.get(k) for k in ("item", "branch", "base", "depends")),
                "已提交任务历史被修改")
    if data["events"][-1]["state"] in state.TERMINAL:
        seal = data.pop("seal", None)
        require(seal == digest(encode(data)), "任务封存记录已变化")
        data["seal"] = seal
        require(data["events"][-1].get("files") == manifest(path.parent), "封存材料已变化")
    return data


def manifest(path):
    entries = {}
    for child in path.rglob("*"):
        require(child.resolve() == child and not child.is_symlink(), "材料中含链接")
        if child.is_file() and child != path / "task.json":
            entries[child.relative_to(path).as_posix()] = digest(child.read_bytes().replace(b"\r\n", b"\n")
                if child.suffix in (".md", ".json") else child.read_bytes())
    return entries


def save(path, data):
    # 在原目录写完并刷新，再原子替换单个事件文件。
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(encode(data))
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
