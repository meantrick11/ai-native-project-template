import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from .validation import require
from . import git_policy


def git(root, *args, data=None, env=None):
    result = subprocess.run(["git", *args], cwd=root, input=data, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        output = result.stderr or result.stdout
        if "--check" in args and result.stdout:
            output = b"\n".join(line for line in result.stdout.splitlines()
                                if not line.startswith(b"+"))
        raise ValueError(output.decode(errors="replace").strip() or "Git 检查失败 " + " ".join(args))
    return result.stdout


def cache(root):
    path = root / ".cache/harness"
    require(path.resolve() == path and not git(root, "ls-files", "--", ".cache")
            and git(root, "check-ignore", ".cache/harness/probe"), "请忽略 .cache/ 并禁止跟踪缓存")
    path.mkdir(parents=True, exist_ok=True)
    return path


def head(root):
    refs = git(root, "rev-parse", "--revs-only", "HEAD").decode().strip()
    return refs or None


def snapshot(root, *, exclude=None):
    # 记录实际工作树内容，暂存与否不改变验证对象。
    names = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    sha = hashlib.sha256()
    for name in sorted(set(names.split(b"\0")) - {b""}):
        if name.decode() == exclude:
            continue
        path = root / name.decode()
        require(not path.is_symlink() and path.resolve().is_relative_to(root)
                and not path.is_dir(), f"不支持链接或子模块 {path}")
        if path.exists():
            with path.open("rb") as f:
                sha.update(name + b"\0" + hashlib.file_digest(f, "sha256").digest())
    return dict(source=sha.hexdigest(), head=head(root),
                branch=git(root, "branch", "--show-current").decode().strip())


def preflight(root, delivery=False, staged=False, candidate=None):
    branch = git(root, "branch", "--show-current").decode().strip()
    if delivery:
        git_policy.branch(branch, git_policy.load(root))
    require(not git(root, "ls-files", "-u"), "存在未解决的合并冲突")
    objects = git(root, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    # 在独立索引和对象目录中模拟提交，连未跟踪文件一起检查。
    with tempfile.TemporaryDirectory(dir=cache(root)) as tmp:
        store = Path(tmp) / "objects"
        store.mkdir()
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"),
                   GIT_OBJECT_DIRECTORY=str(store),
                   GIT_ALTERNATE_OBJECT_DIRECTORIES=objects.decode().strip())
        git(root, "read-tree", head(root) or "--empty", env=env)
        git(root, "add", "-A", "--", ".", env=env)
        git(root, "diff", "--cached", "--check", env=env)
        if candidate:
            require(not git(root, "diff", "--cached", "--name-only", "-z", candidate, "--", env=env),
                    "候选提交树与已验证文件不一致")
        if staged:
            args = ("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z")
            actual = git(root, *args)
            require(actual and actual == git(root, *args, env=env),
                    "暂存区为空或与验证范围不一致，请人工核对，勿批量暂存无关文件")
