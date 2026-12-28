"""只读探测，适配建议不执行发现的命令。"""
import json
import os
import tempfile
from pathlib import Path

from .evidence import digest
from .repository import cache, git, head
from .validation import require


def inspect(root):
    candidates = ["package.json", "pyproject.toml", "pom.xml", "go.mod", "Cargo.toml",
                  "backend/pyproject.toml", "frontend/package.json", "scripts/check_project.py"]
    return {"detected": [p for p in candidates if (root / p).is_file()],
            "existing": [p for p in ("harness.json", "git-policy.json", "governance.json")
                         if (root / p).exists()],
            "items": sorted(p.parent.name for p in (root / "work/active").glob("*/index.md"))}


def adapt(root):
    info = inspect(root)
    if (root / "governance.json").exists():
        return dict(info, proposal=json.loads((root / "governance.json").read_text(encoding="utf8")))
    item = info["items"][0] if len(info["items"]) == 1 else ""
    draft = {"item": item, "project_checks": [], "route": ["implementation", "verification"],
             "stages": {"implementation": {"files": ["plan.md"], "roles": []},
                        "verification": {"files": ["verification.md"], "roles": ["review"]}}}
    return dict(info, proposal=draft)


def _proposal(root):
    from .control import settings, plan
    from .lifecycle import recover as stage
    draft = root / "governance.draft.json"
    require(draft.is_file() and not draft.is_symlink(), "请先审阅 governance.draft.json")
    data = settings(root, json.loads(draft.read_text(encoding="utf8")))
    current = stage(root, data["item"], data["route"])
    payload = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    branch = git(root, "branch", "--show-current").decode().strip()
    contract = plan(root, data)["digest"] if "contract" in data else None
    identity = [str(root.resolve()), head(root), branch, current, digest(payload), contract,
                digest((root / "harness.json").read_bytes())]
    return payload, digest(json.dumps(identity).encode())


def _publish(root, payload, intent):
    # 先在同一文件系统完整写入，再用不覆盖目标的硬链接发布。
    with tempfile.TemporaryDirectory(dir=cache(root)) as folder:
        temp = Path(folder) / "config"
        with temp.open("xb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        require(_proposal(root) == (payload, intent), "接入对象已变化，请重新预览")
        os.link(temp, root / "governance.json")


def apply(root):
    payload, intent = _proposal(root)
    _publish(root, payload, intent)
    return {"created": "governance.json"}


def recover(root, intent=None):
    payload, expected = _proposal(root)
    require(intent is None or intent == expected, "恢复意图已过期，请重新预览")
    target = root / "governance.json"
    require(not target.is_symlink(), "拒绝通过链接恢复")
    state = "pending"
    if target.exists():
        require(target.is_file() and target.read_bytes() == payload,
                "目标与草案冲突，保留现场，请人工核实")
        state = "complete"
    elif intent is not None:
        _publish(root, payload, expected)
        state = "created"
    return dict(state=state, intent=expected, target=target.name)
