import json
from pathlib import Path

from tools.check_catalog import ROOT, problems


def load():
    return json.loads((ROOT / "catalog.json").read_text())


def test_catalog_is_clean():
    assert problems(load(), (ROOT / "README.md").read_text()) == []


def test_counts():
    evals = load()["evals"]
    assert sum(e["status"] == "published" for e in evals) == 17
    planned = [e for e in evals if e["status"] == "planned"]
    assert len(planned) == 42
    assert len({e["domain"] for e in planned}) == 17


def test_checker_catches_problems():
    bad = {"evals": [{"name": "x-eval", "status": "published", "domain": "d", "question": "q", "failure": "f"},
                     {"name": "x-eval", "status": "maybe", "domain": "d", "question": "q", "failure": "f"}]}
    found = problems(bad, "")
    assert any("missing" in p for p in found)
    assert any("listed twice" in p for p in found)
    assert any("unknown status" in p for p in found)


def test_every_planned_eval_is_in_the_readme_domain_table():
    readme = (ROOT / "README.md").read_text()
    for e in load()["evals"]:
        if e["status"] == "planned":
            assert e["name"].removesuffix("-eval") in readme, e["name"]
