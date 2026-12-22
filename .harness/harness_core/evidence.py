import hashlib
import json
from pathlib import Path
import tempfile
import time

from .results import evaluate
from .validation import require


def digest(data):
    return hashlib.sha256(data).hexdigest()


def begin(base):
    path = Path(tempfile.mkdtemp(prefix=f"{time.time_ns()}-", dir=base))
    (path / "raw").mkdir()
    return path


def record(root, path, name, spec, code, raw, duration):
    (path / "raw" / name).write_bytes(raw)
    item = dict(spec=spec, exit=code, duration_ms=duration, raw=digest(raw))
    try:
        log = evaluate(spec, code, raw, root)
    except ValueError as exc:
        return item, f"{name} {exc}"
    (path / (name + ".txt")).write_bytes(log)
    item["log"] = digest(log)
    return item, None


def finish(path, start, records, errors):
    manifest = dict(version=1, run=path.name, inputs=start, checks=records, errors=errors)
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)
                                        + "\n", encoding="utf8", newline="\n")


def audit_records(root, path, specs, inputs):
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf8"))
    require(isinstance(manifest, dict) and manifest.get("version") == 1
            and manifest.get("run") == path.name and manifest.get("errors") == []
            and manifest.get("inputs") == inputs, "证据缺失、失败或输入已变化，请重新验证")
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


def latest_run(base):
    path = max(base.glob("[0-9]*-*"), default=None)
    require(path is not None, "没有验证记录，请先 verify")
    require((path / "manifest.json").is_file(), "最近一轮未完成，请重新 verify")
    return path
