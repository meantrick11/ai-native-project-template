"""仅验证模板通用结构和工作项内的本地 Markdown 链接。"""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def check(root):
    for name in ("AGENTS.md", "README.md", ".agents/context-protocol.md",
                 ".agents/workflows/index.md", "work/README.md"):
        if not (root / name).is_file():
            raise ValueError(f"缺少入口 {name}")
    seen = set()
    for area in ("active", "archive"):
        for item in (root / "work" / area).iterdir():
            if not item.is_dir() or item.name.startswith("."):
                continue
            key = item.name.casefold()
            if key in seen:
                raise ValueError(f"工作项重复 {item.name}")
            seen.add(key)
            index = item / "index.md"
            if not index.is_file() or not index.read_text(encoding="utf8").strip():
                raise ValueError(f"工作项缺少有效入口 {index}")
            for doc in item.rglob("*.md"):
                body = re.sub(r"(?ms)^ *\x60{3}.*?^ *\x60{3}.*?$", "", doc.read_text(encoding="utf8"))
                for link in re.findall(r"\]\(([^()\s]+)\)", body):
                    url = urlsplit(link)
                    if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                        continue
                    target = (doc.parent / unquote(url.path)).resolve()
                    if not target.is_relative_to(root) or not target.exists():
                        raise ValueError(f"{doc.relative_to(root)} 引用失效 {link}")
    return len(seen)


if __name__ == "__main__":
    print(f"work items checked: {check(ROOT)}")
