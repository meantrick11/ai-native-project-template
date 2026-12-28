"""启动前只检查变量是否存在及工具能否定位，不读取到报告中。"""
import json
from os import getenv
import re
import shutil

from .validation import require


def validate(spec):
    require(isinstance(spec, dict) and set(spec) == {"variables", "tools", "effects"}
            and type(spec["effects"]) is bool, "环境契约需要 variables、tools 与布尔 effects")
    for key, pattern in (("variables", r"[A-Za-z_][A-Za-z0-9_]*"),
                         ("tools", r"[A-Za-z0-9][A-Za-z0-9_.+-]*")):
        names = spec[key]
        require(isinstance(names, list) and all(isinstance(n, str) and re.fullmatch(pattern, n)
                for n in names) and len(set(names)) == len(names), f"无效环境字段 {key}")


def inspect(root):
    config = json.loads((root / "harness.json").read_text(encoding="utf8"))
    spec = config.get("environment", {"variables": [], "tools": [], "effects": False})
    validate(spec)
    return dict(configured="environment" in config,
                missing_variables=[n for n in spec["variables"] if not getenv(n, "").strip()],
                missing_tools=[n for n in spec["tools"] if not shutil.which(n)],
                effects=spec["effects"])


def ensure(root):
    info = inspect(root)
    require(not info["effects"], "声明了外部副作用，通用执行器拒绝启动，请使用受控执行环境")
    missing = info["missing_variables"] + info["missing_tools"]
    require(not missing, "缺少环境条件 " + ", ".join(missing))
