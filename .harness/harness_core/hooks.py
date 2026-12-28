"""显式启用的仓库级 Hooks。原入口保留参数、输入和退出状态。"""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from .repository import git
from .validation import require


def config(root, *scope):
    r = subprocess.run(["git", "config", *scope, "--get-all" if scope else "--get", "core.hooksPath"],
                       cwd=root, capture_output=True)
    require(r.returncode in (0, 1), "无法读取 hooksPath")
    paths = r.stdout.decode().splitlines()
    require(len(paths) <= 1, "存在多条 hooksPath，请手工核对")
    return paths[0] if paths else None


def scripts(original, python):
    names = {"pre-commit", "commit-msg"}
    if original.is_dir():
        names.update(p.name for p in original.iterdir() if p.is_file()
                     and not p.name.endswith(".sample") and os.access(p, os.X_OK))
    result = {}
    for name in names:
        old = shlex.quote((original / name).as_posix())
        body = f'#!/bin/sh\nif test -x {old}; then {old} "$@" || exit $?; fi\n'
        if name in ("pre-commit", "commit-msg"):
            extra = ' --subject "$(head -n 1 "$1")"' if name == "commit-msg" else ""
            body += f'exec {shlex.quote(python)} -B .harness/harness.py gate --staged{extra}\n'
        result[name] = body
    return result


def manage(root, mode):
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    folder = common / "harness-hooks"
    record = folder / "install.json"
    current = config(root)
    if mode in ("audit", "uninstall"):
        data = json.loads(record.read_text(encoding="utf8"))
        require(current == folder.as_posix() == config(root, "--local"), "安装路径已变化")
        expected = scripts(Path(data["original"]), data["python"])
        if mode == "audit":
            require(set(p.name for p in folder.iterdir()) == set(expected) | {"install.json"}
                    and all((folder / n).read_bytes() == b.encode()
                            and os.access(folder / n, os.X_OK) for n, b in expected.items()),
                    "Hooks 内容或原目录已变化")
        else:
            if data["local"] is None:
                git(root, "config", "--local", "--unset", "core.hooksPath")
            else:
                git(root, "config", "--local", "core.hooksPath", data["local"])
            # 保留备份以供复查，避免删除用户新增文件。
            folder.rename(common / ("harness-hooks-backup-" + os.urandom(6).hex()))
        return data
    require(mode in ("preview", "install"), "未知操作")
    if current == folder.as_posix():
        return manage(root, "audit")
    original = Path(current) if current else common / "hooks"
    require(original.is_absolute() and not folder.exists() and original.resolve() != folder,
            "相对路径或已有安装残留，请人工核对")
    data = dict(original=original.as_posix(), local=config(root, "--local"),
                python=Path(sys.executable).as_posix(), target=folder.as_posix())
    if mode == "install":
        require((root / "governance.json").is_file(), "请先适配项目治理策略")
        require(len(git(root, "worktree", "list", "--porcelain").split(b"worktree ")) == 2,
                "存在其他工作树，请先评估共享配置影响")
        content = scripts(original, data["python"])
        folder.mkdir()
        record.write_text(json.dumps(data), encoding="utf8")
        for name, body in content.items():
            path = folder / name
            path.write_bytes(body.encode())
            path.chmod(0o755)
        git(root, "config", "--local", "core.hooksPath", folder.as_posix())
        return manage(root, "audit")
    return data
