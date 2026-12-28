"""配置只选择已有检查，不执行来自规则文件的任意命令。"""
import fnmatch
import json
import re
from pathlib import PurePosixPath

from .config import policy
from .contracts import _unique
from .repository import git
from .validation import require

DEFAULT = {
    "scope": "changed",
    "text": ["*.py", "*.js", "*.ts", "*.md", "*.json", "*.yaml", "*.yml", "*.sql", "*.sh"],
    "forbid": [".env", "*.pem", "*.key", "*.pfx", "node_modules", ".venv", "__pycache__", "*.pyc"],
    "quality": {},
    "tasks": None,
}


def load(root):
    path = root / "rules.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=_unique)
    require(isinstance(data, dict) and type(data.get("version")) is int and data["version"] == 1
            and set(data) <= set(DEFAULT) | {"version"}, "需要 rules.json v1，拒绝未知字段")
    cfg = {**DEFAULT, **data}
    require(cfg["scope"] in ("changed", "all"), "规则检查范围无效")
    for key in ("text", "forbid"):
        values = cfg[key]
        require(isinstance(values, list) and values and all(
            isinstance(v, str) and v.strip() for v in values)
            and len(set(values)) == len(values), f"{key} 需要唯一的非空模式")
    specs = policy(root)
    groups = cfg["quality"]
    require(isinstance(groups, dict) and all(re.fullmatch("[a-z][a-z0-9_-]*", k)
            and isinstance(v, str) and v in specs for k, v in groups.items()),
            "质量规则需引用已注册的必检命令")
    tasks = cfg["tasks"]
    if tasks is not None:
        require(isinstance(tasks, dict) and set(tasks) == {"base", "checks"}
                and isinstance(tasks["base"], str) and tasks["base"].strip()
                and not tasks["base"].startswith("-"), "任务配置需要 base 与 checks")
        git(root, "check-ref-format", "refs/heads/" + tasks["base"])
        names = tasks["checks"]
        require(isinstance(names, list) and names and all(isinstance(n, str) and n in specs
                for n in names) and len(names) == len(set(names)), "任务检查配置无效")
        require(not (root / "governance.json").exists(), "自动任务与固定工作项治理不能同时启用")
    return cfg


def inspect_file(name, data, cfg):
    path = PurePosixPath(name)
    if any(fnmatch.fnmatchcase(part.lower(), pat.lower())
           for part in (*path.parts, name) for pat in cfg["forbid"]):
        return "禁止提交的路径"
    if not any(path.match(pat) for pat in cfg["text"]):
        return None
    try:
        body = data.decode("utf8")
    except UnicodeDecodeError:
        return "编码必须为 UTF-8"
    if body.startswith("\ufeff") or "\r" in body or "\0" in body:
        return "文本需要无 BOM、LF、无空字符"
    if re.search(r"(?m)^(?:<{7}|>{7}|\|{7})(?: |$)", body):
        return "未解决的冲突标记"
    if re.search(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----", body):
        return "疑似私钥"
    return None


def scan(root, cfg):
    names = git(root, "ls-files", "-z", "--others", "--exclude-standard")
    if cfg["scope"] == "all" or not git(root, "rev-parse", "--revs-only", "HEAD").strip():
        names += git(root, "ls-files", "-z", "--cached")
    else:
        names += git(root, "diff", "--name-only", "--no-renames", "-z", "HEAD", "--")
        names += git(root, "diff", "--cached", "--name-only", "--no-renames", "-z", "--")
    problems = []
    count = 0
    for name in sorted(set(names.decode().split("\0")) - {""}):
        file = root / name
        require(not file.is_symlink() and file.resolve().is_relative_to(root), "不允许链接 " + name)
        if file.is_file():
            count += 1
            problem = inspect_file(name, file.read_bytes(), cfg)
            if problem:
                problems.append(f"{name} · {problem}")
    return dict(files=count, violations=problems)


def enforce(root):
    cfg = load(root)
    if cfg:
        problems = scan(root, cfg)["violations"]
        require(not problems, " / ".join(problems[:10]))
