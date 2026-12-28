"""外部签名校验。调用方在受控环境中保管可信签名者文件和消费记录。"""
import hashlib
import json
import subprocess
import time
from .validation import require


def message(target, expires):
    return json.dumps({"target": target, "expires": expires}, sort_keys=True).encode()


def verify(trust, signature, target, expires, actor, ledger, consume=False):
    require(actor in ("review", "human") and actor == target["role"], "签名角色不匹配")
    require(type(expires) is int and time.time() < expires, "授权已过期")
    data = message(target, expires)
    result = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(trust), "-I", actor,
                             "-n", "project-harness", "-s", str(signature)],
                            input=data, capture_output=True, timeout=10)
    require(result.returncode == 0, "签名无效或未授权")
    marker = ledger / hashlib.sha256(data).hexdigest()
    require(not marker.exists(), "授权已消费")
    if consume:
        ledger.mkdir(parents=True, exist_ok=True)
        marker.touch(exist_ok=False)
