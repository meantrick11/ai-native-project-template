import re
import json

from .validation import require


def normalize(raw, root):
    text = re.sub(r"\x1b\[[0-9;]*m", "", raw.decode("utf8", errors="replace"))
    text = text.replace(str(root), "<repo>").replace(root.as_posix(), "<repo>")
    require(not re.search(r"(?im)authorization\s*:|-----BEGIN [^\n]*PRIVATE KEY|"
                          r"(?:password|secret|token)\s*[:=]\s*\S+", text), "日志疑似含敏感信息")
    return ("\n".join(line.rstrip() for line in text.splitlines()).rstrip() + "\n").encode()


def evaluate(spec, code, raw, root):
    log = normalize(raw, root)
    require(type(code) is int and code == 0, f"退出码 {code}")
    if spec["parser"] == "groups":
        groups = json.loads(log)
        expected = spec["groups"]
        require(isinstance(groups, dict) and set(groups) == set(expected)
                and all(name.strip() and isinstance(row, dict)
                        and set(row) == {"passed", "failed", "skipped"}
                        and all(type(n) is int and n >= 0 for n in row.values())
                        and row["passed"] and not row["failed"]
                        for name, row in groups.items()), "测试组缺失、失败或无有效用例")
    if spec["parser"] == "unittest":
        runs = re.findall(rb"(?m)^Ran (\d+) tests? in ", log)
        require(len(runs) == 1 and int(runs[0]) > 0 and
                re.search(rb"\nOK(?: \([^)]+\))?\n\Z", log), "缺少有效的 unittest 成功摘要")
        skipped = re.search(rb"\nOK \(skipped=(\d+)", log)
        require(not skipped or int(skipped[1]) < int(runs[0]), "所有测试均被跳过")
    return log
