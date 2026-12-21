"""项目级机器检查。只记录技术事实，保留 Workflow 原有状态归属。"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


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


def policy(root):
    config = json.loads((root / "harness.json").read_text(encoding="utf8"))
    require(isinstance(config, dict) and set(config) == {"version", "required", "checks"}
            and config["version"] == 1, "需要 harness.json v1")
    names, checks = config["required"], config["checks"]
    require(isinstance(names, list) and names and isinstance(checks, dict), "必检项为空")
    specs = {}
    for name in names:
        require(isinstance(name, str) and re.fullmatch("[a-z][a-z0-9_-]{0,40}", name)
                and name not in specs, "检查名不合法或重复")
        spec = checks.get(name)
        require(isinstance(spec, dict) and set(spec) <= {"argv", "parser", "timeout", "cwd"},
                f"{name} 配置缺失或字段未知")
        argv, parser = spec.get("argv"), spec.get("parser")
        timeout, cwd = spec.get("timeout", 120), spec.get("cwd", ".")
        require(isinstance(argv, list) and argv and all(isinstance(x, str) and x for x in argv)
                and parser in ("exit", "unittest") and type(timeout) is int and timeout > 0
                and isinstance(cwd, str) and not Path(cwd).anchor
                and (root / cwd).resolve().is_relative_to(root) and (root / cwd).is_dir(),
                f"{name} 命令、解析器、超时或目录不合法")
        specs[name] = dict(argv=argv, parser=parser, timeout=timeout, cwd=cwd)
    require(set(specs) == set(checks), "存在未列入 required 的检查")
    return specs


def cache(root):
    path = root / ".cache/harness"
    require(path.resolve() == path and not git(root, "ls-files", "--", ".cache")
            and git(root, "check-ignore", ".cache/harness/probe"), "请忽略 .cache/ 并禁止跟踪缓存")
    path.mkdir(parents=True, exist_ok=True)
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def head(root):
    refs = git(root, "rev-parse", "--revs-only", "HEAD").decode().strip()
    return refs or None


def snapshot(root):
    # 记录实际工作树内容，暂存与否不改变验证对象。
    names = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    sha = hashlib.sha256()
    for name in sorted(set(names.split(b"\0")) - {b""}):
        path = root / name.decode()
        require(not path.is_symlink() and path.resolve().is_relative_to(root)
                and not path.is_dir(), f"不支持链接或子模块 {path}")
        if path.exists():
            with path.open("rb") as f:
                sha.update(name + b"\0" + hashlib.file_digest(f, "sha256").digest())
    return dict(source=sha.hexdigest(), head=head(root),
                branch=git(root, "branch", "--show-current").decode().strip())


def normalize(raw, root):
    text = re.sub(r"\x1b\[[0-9;]*m", "", raw.decode("utf8", errors="replace"))
    text = text.replace(str(root), "<repo>").replace(root.as_posix(), "<repo>")
    require(not re.search(r"(?im)authorization\s*:|-----BEGIN [^\n]*PRIVATE KEY|"
                          r"(?:password|secret|token)\s*[:=]\s*\S+", text), "日志疑似含敏感信息")
    return ("\n".join(line.rstrip() for line in text.splitlines()).rstrip() + "\n").encode()


def evaluate(spec, code, raw, root):
    log = normalize(raw, root)
    require(type(code) is int and code == 0, f"退出码 {code}")
    if spec["parser"] == "unittest":
        runs = re.findall(rb"(?m)^Ran (\d+) tests? in ", log)
        require(len(runs) == 1 and int(runs[0]) > 0 and
                re.search(rb"\nOK(?: \([^)]+\))?\n\Z", log), "缺少有效的 unittest 成功摘要")
        skipped = re.search(rb"\nOK \(skipped=(\d+)", log)
        require(not skipped or int(skipped[1]) < int(runs[0]), "所有测试均被跳过")
    return log


def verify(root):
    specs = policy(root)
    base = cache(root)
    start = snapshot(root)
    path = Path(tempfile.mkdtemp(prefix=f"{time.time_ns()}-", dir=base))
    (path / "raw").mkdir()
    records = {}
    errors = []
    for name, spec in specs.items():
        argv = [sys.executable if arg == "{python}" else arg for arg in spec["argv"]]
        before = time.monotonic()
        try:
            result = subprocess.run(argv, cwd=root / spec["cwd"], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=spec["timeout"])
            code, raw = result.returncode, result.stdout
        except subprocess.TimeoutExpired as exc:
            code, raw = "timeout", exc.stdout or b""
        except OSError as exc:
            code, raw = "startup", str(exc).encode()
        duration = round((time.monotonic() - before) * 1000)
        (path / "raw" / name).write_bytes(raw)
        records[name] = dict(spec=spec, exit=code, duration_ms=duration, raw=digest(raw))
        try:
            log = evaluate(spec, code, raw, root)
            (path / (name + ".txt")).write_bytes(log)
            records[name]["log"] = digest(log)
        except ValueError as exc:
            errors.append(f"{name} {exc}")
    if snapshot(root) != start:
        errors.append("执行期间工作树发生变化")
    manifest = dict(version=1, run=path.name, inputs=start, checks=records, errors=errors)
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)
                                        + "\n", encoding="utf8", newline="\n")
    require(not errors, f"{' / '.join(errors)}，详见 {path.relative_to(root)}")
    audit(root, path)
    return path


def audit(root, path):
    specs = policy(root)
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf8"))
    require(isinstance(manifest, dict) and manifest.get("version") == 1
            and manifest.get("run") == path.name and manifest.get("errors") == []
            and manifest.get("inputs") == snapshot(root), "证据缺失、失败或输入已变化，请重新验证")
    records = manifest.get("checks")
    require(isinstance(records, dict) and set(records) == set(specs), "必检项不一致")
    for name, spec in specs.items():
        item = records[name]
        raw = (path / "raw" / name).read_bytes()
        require(isinstance(item, dict) and item.get("spec") == spec
                and item.get("raw") == digest(raw), f"{name} 配置或原始输出变化")
        log = evaluate(spec, item.get("exit"), raw, root)
        require(item.get("log") == digest(log) and (path / (name + ".txt")).read_bytes() == log,
                f"{name} 证据不一致")
    return records


def check_subject(subject):
    require(re.fullmatch(r"[a-z][a-z0-9-]*(?:\([^()\r\n]+\))?!?: \S[^\r\n]*", subject),
            "提交标题应为 type(scope): 描述，scope 可选")


def preflight(root, delivery=False, staged=False):
    branch = git(root, "branch", "--show-current").decode().strip()
    if delivery:
        require(branch and branch not in ("main", "master"), "请使用独立工作分支")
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
        if staged:
            args = ("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z")
            actual = git(root, *args)
            require(actual and actual == git(root, *args, env=env),
                    "暂存区为空或与验证范围不一致，请人工核对，勿批量暂存无关文件")


def latest(root):
    path = max(cache(root).glob("[0-9]*-*"), default=None)
    require(path is not None, "没有验证记录，请先 verify")
    require((path / "manifest.json").is_file(), "最近一轮未完成，请重新 verify")
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["doctor", "verify", "audit", "preflight", "summary"])
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--subject")
    args = parser.parse_args()
    cmd = args.command
    if cmd != "preflight" and (args.staged or args.subject is not None):
        parser.error("提交选项仅用于 preflight")
    try:
        require(not git(ROOT, "rev-parse", "--show-prefix").strip(), "请在仓库根安装 Harness")
        specs = policy(ROOT)
        cache(ROOT)
        if cmd == "doctor":
            snapshot(ROOT)
            print("配置可用 | 必检 " + ", ".join(specs))
            return
        if cmd == "verify":
            path = verify(ROOT)
        else:
            path = latest(ROOT)
        results = audit(ROOT, path)
        if cmd == "preflight":
            if args.subject is not None:
                check_subject(args.subject)
            preflight(ROOT, delivery=True, staged=args.staged)
            audit(ROOT, path)
        if cmd == "summary":
            for name, record in results.items():
                print(f"{name} | exit={record['exit']} | {record['duration_ms']} ms")
        print(f"{cmd} 通过 | {len(results)} 项 | {path.relative_to(ROOT)} | 人工决策另记")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"未通过 | {exc}")


if __name__ == "__main__":
    main()
