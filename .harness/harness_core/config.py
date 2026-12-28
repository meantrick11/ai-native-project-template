import json
from pathlib import Path
import re

from .validation import require
from . import environment


def policy(root):
    config = json.loads((root / "harness.json").read_text(encoding="utf8"))
    require(isinstance(config, dict) and set(config) - {"environment"} == {"version", "required", "checks"}
            and config["version"] == 1, "需要 harness.json v1")
    if "environment" in config:
        environment.validate(config["environment"])
    names, checks = config["required"], config["checks"]
    require(isinstance(names, list) and names and isinstance(checks, dict), "必检项为空")
    specs = {}
    for name in names:
        require(isinstance(name, str) and re.fullmatch("[a-z][a-z0-9_-]{0,40}", name)
                and name not in specs, "检查名不合法或重复")
        spec = checks.get(name)
        require(isinstance(spec, dict) and set(spec) <= {"argv", "parser", "timeout", "cwd", "groups"},
                f"{name} 配置缺失或字段未知")
        argv, parser = spec.get("argv"), spec.get("parser")
        timeout, cwd = spec.get("timeout", 120), spec.get("cwd", ".")
        require(isinstance(argv, list) and argv and all(isinstance(x, str) and x for x in argv)
                and parser in ("exit", "unittest", "groups") and type(timeout) is int and timeout > 0
                and isinstance(cwd, str) and not Path(cwd).anchor
                and (root / cwd).resolve().is_relative_to(root) and (root / cwd).is_dir(),
                f"{name} 命令、解析器、超时或目录不合法")
        specs[name] = dict(argv=argv, parser=parser, timeout=timeout, cwd=cwd)
        if parser == "groups":
            names_required = spec.get("groups")
            require(isinstance(names_required, list) and names_required
                    and all(isinstance(x, str) and x.strip() for x in names_required)
                    and len(set(names_required)) == len(names_required), "缺少有效测试组")
            specs[name]["groups"] = names_required
        else:
            require("groups" not in spec, "仅 groups 解析器支持测试组")
    require(set(specs) == set(checks), "存在未列入 required 的检查")
    return specs
