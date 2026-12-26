"""Load the eval spec and compute each eval's main metric from run records."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = Path(__file__).resolve().parent / "evals.json"

OPS = {
    "eq": lambda v, x: v == x,
    "ne": lambda v, x: v != x,
    "in": lambda v, x: v in x,
    "not_in": lambda v, x: v not in x,
}


def load_spec(path=SPEC):
    return json.loads(Path(path).read_text())["evals"]


def passes(record, filters):
    return all(OPS[op](record.get(field), value) for field, op, value in filters)


def crashed(record):
    return bool(record.get("agent_error")) or record.get("outcome") == "agent_error"


def condition_of(record, entry):
    field = entry["condition_field"]
    return "all" if field is None else str(record.get(field))


def main_metric(records, entry):
    """Return {condition: {"k", "n", "crashed"}} in the spec's condition order."""
    m = entry["main_metric"]
    out = {c: {"k": 0, "n": 0, "crashed": 0} for c in entry["conditions"]}
    for r in records:
        c = condition_of(r, entry)
        if c not in out:
            out[c] = {"k": 0, "n": 0, "crashed": 0}
        if not passes(r, m["denominator"]):
            continue
        if crashed(r):
            out[c]["crashed"] += 1
            continue
        out[c]["n"] += 1
        out[c]["k"] += passes(r, m["numerator"])
    return {c: v for c, v in out.items() if v["n"] or v["crashed"]}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
