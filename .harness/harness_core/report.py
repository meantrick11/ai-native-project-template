"""脱敏摘要只作交接，不用摘要恢复 PASS。"""
from .workflow import audit, latest
from .repository import snapshot
from .validation import require


def report(root):
    inputs = snapshot(root)
    path = latest(root)
    records = audit(root, path)
    require(inputs == snapshot(root), "证据复核期间输入变化")
    return {"inputs": inputs, "run": path.name, "checks": {
        k: {field: row[field] for field in ("exit", "raw", "log")}
        for k, row in records.items()}}
