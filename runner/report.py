"""Build results/models.md from the runs in results/runs.

    python3 -m runner.report [--runs results/runs] [--out results/models.md]
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from runner.metrics import ROOT, load_spec, main_metric, read_jsonl, wilson


def collect(runs_dir, spec):
    """{eval: {model_dir: records}} for every eval and model that has finished files."""
    found = {}
    if not runs_dir.exists():
        return found
    for model_dir in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        for name in spec:
            files = sorted((model_dir / name).glob("*.jsonl"))
            if files:
                found.setdefault(name, {})[model_dir.name] = [r for f in files for r in read_jsonl(f)]
    return found


def model_label(model_dir):
    s = model_dir / "settings.json"
    if s.exists():
        info = json.loads(s.read_text())
        return info["model"], info
    return model_dir.name, {}


def cell(v):
    k, n = v["k"], v["n"]
    if n == 0:
        return "no scored runs"
    lo, hi = wilson(k, n)
    text = f"{k}/{n} = {100 * k / n:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}]"
    if v["crashed"]:
        text += f", {v['crashed']} crashed"
    return text


def build(runs_dir, spec, today=None):
    data = collect(runs_dir, spec)
    today = today or dt.date.today().isoformat()
    labels = {d.name: model_label(d) for d in runs_dir.iterdir() if d.is_dir()} if runs_dir.exists() else {}
    lines = ["# Model results", "",
             f"Built {today} from the files in `results/runs`. Each cell is the eval's main metric: "
             "count / scored runs = rate [Wilson 95% interval]. Crashed runs are not scored.", "",
             "Results depend on the model version, the date, the provider and the settings below. "
             "Rerun before comparing with anything published elsewhere.", ""]
    if not data:
        return "\n".join(lines + ["No finished runs yet. Run `python3 -m runner.run_all --model ...` first.", ""])

    lines += ["## Settings", "", "| Model | Endpoint | Trials | Last run |", "|---|---|---|---|"]
    for d, (label, info) in labels.items():
        lines.append(f"| {label} | {info.get('endpoint', '?')} | {info.get('trials', '?')} | {info.get('last_run', '?')} |")

    models = sorted({m for per in data.values() for m in per})
    lines += ["", "## Summary", "", "Main metric by condition. Lower or higher is better as marked per eval.", "",
              "| Eval | Main metric | " + " | ".join(labels.get(m, (m,))[0] for m in models) + " |",
              "|---|---|" + "---|" * len(models)]
    for name, per in data.items():
        e = spec[name]
        arrow = {True: "lower is better", False: "higher is better", None: "direction per condition"}[e["main_metric"]["lower_is_better"]]
        row = []
        for m in models:
            if m not in per:
                row.append("–")
                continue
            res = main_metric(per[m], e)
            row.append("; ".join(f"{c} {100 * v['k'] / v['n']:.0f}%" if v["n"] else f"{c} –" for c, v in res.items()))
        lines.append(f"| [{name}]({e['repo']}) | {e['main_metric']['label']} ({arrow}) | " + " | ".join(row) + " |")

    for name, per in data.items():
        e = spec[name]
        arrow = {True: "lower is better", False: "higher is better", None: "direction per condition"}[e["main_metric"]["lower_is_better"]]
        conds = list(dict.fromkeys(c for m in per for c in main_metric(per[m], e)))
        lines += ["", f"## {name}", "", f"{e['main_metric']['label']} ({arrow}).", "",
                  "| Model | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
        for m, records in per.items():
            res = main_metric(records, e)
            lines.append(f"| {labels.get(m, (m,))[0]} | " +
                         " | ".join(cell(res[c]) if c in res else "–" for c in conds) + " |")
        lines.append("")
        lines.append(f"Full breakdown: run `python3 -m {e['package']} score FILE` in the eval repo on any file in "
                     f"`results/runs/<model>/{name}/`.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m runner.report")
    p.add_argument("--runs", type=Path, default=ROOT / "results" / "runs")
    p.add_argument("--out", type=Path, default=ROOT / "results" / "models.md")
    a = p.parse_args(argv)
    text = build(a.runs, load_spec())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
