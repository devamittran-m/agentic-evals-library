"""Check catalog.json: required fields, unique names, valid status, and that
every published eval is listed in the README."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = {"name", "domain", "question", "failure", "status"}
PUBLISHED_REQUIRED = REQUIRED | {"main_metric", "conditions", "cases", "grading", "repo"}
STATUSES = {"planned", "building", "built", "published"}


def problems(catalog, readme):
    out, seen = [], set()
    for e in catalog["evals"]:
        need = PUBLISHED_REQUIRED if e.get("status") == "published" else REQUIRED
        missing = sorted(need - e.keys())
        if missing:
            out.append(f"{e.get('name', '?')}: missing {', '.join(missing)}")
        if e.get("status") not in STATUSES:
            out.append(f"{e.get('name')}: unknown status {e.get('status')!r}")
        if e.get("name") in seen:
            out.append(f"{e.get('name')}: listed twice")
        seen.add(e.get("name"))
        if not str(e.get("name", "")).endswith("-eval") and e.get("name") != "helper-agents-pattern":
            out.append(f"{e.get('name')}: names end in -eval")
        if e.get("status") == "published" and str(e.get("repo")) not in readme:
            out.append(f"{e.get('name')}: published but not linked in README.md")
    return out


def main():
    catalog = json.loads((ROOT / "catalog.json").read_text())
    found = problems(catalog, (ROOT / "README.md").read_text())
    counts = {}
    for e in catalog["evals"]:
        counts[e["status"]] = counts.get(e["status"], 0) + 1
    print(", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    for p in found:
        print("PROBLEM:", p)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
