import re

from .validation import require


def check_subject(subject):
    require(re.fullmatch(r"[a-z][a-z0-9-]*(?:\([^()\r\n]+\))?!?: \S[^\r\n]*", subject),
            "提交标题应为 type(scope): 描述，scope 可选")
