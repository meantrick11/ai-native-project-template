from . import evidence, environment, ruleset
from .config import policy
from .repository import cache, snapshot
from .runner import execute
from .validation import require


def latest(root):
    return evidence.latest_run(cache(root))


def audit(root, path):
    return evidence.audit_records(root, path, policy(root), snapshot(root))


def verify(root):
    specs = policy(root)
    environment.ensure(root)
    ruleset.enforce(root)
    base = cache(root)
    start = snapshot(root)
    path = evidence.begin(base)
    records = {}
    errors = []
    for name, spec in specs.items():
        item, error = evidence.record(root, path, name, spec, *execute(root, spec))
        records[name] = item
        if error:
            errors.append(error)
    if snapshot(root) != start:
        errors.append("执行期间工作树发生变化")
    evidence.finish(path, start, records, errors)
    require(not errors, f"{' / '.join(errors)}，详见 {path.relative_to(root)}")
    audit(root, path)
    return path
