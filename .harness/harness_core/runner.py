import subprocess
import sys
import time


def execute(root, spec):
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
    return code, raw, duration
