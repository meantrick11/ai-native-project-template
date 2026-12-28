"""本模板的工作流契约。接入其他项目可替换此检查。"""
from pathlib import Path
from harness_core.validation import require

OUTPUTS = {
    "discovery": "discovery.md", "product-definition": "product-definition.md",
    "requirement": "requirement.md", "domain-design": "domain-design.md",
    "architecture-design": "architecture.md", "technical-design": "spec.md",
    "implementation-plan": "plan.md", "implementation": "plan.md",
    "verification": "verification.md", "delivery": "delivery.md",
    "consolidation": "index.md",
}


def check(root):
    for stage in OUTPUTS:
        path = root / ".agents/workflows" / stage / "WORKFLOW.md"
        text = path.read_text(encoding="utf8")
        gate = text.split("## 5. Quality Gate", 1)
        require(len(gate) == 2 and gate[1].split("## 6.", 1)[0].strip()
                and "## 6. Completion & Transition" in gate[1], f"{stage} 缺少门禁或移交说明")


if __name__ == "__main__":
    check(Path(__file__).resolve().parents[1])
    print(f"workflow contracts: {len(OUTPUTS)}")
