"""Run every published eval on one or more real models.

    python3 -m runner.run_all --model openai:MODEL [--model anthropic:MODEL ...]
        [--base-url URL] [--evals a,b,c] [--trials 1] [--workers 4]
        [--dry-run] [--repos-dir repos]

API keys are read from the environment only (ANTHROPIC_API_KEY, OPENAI_API_KEY)
and are never written anywhere. Finished files are skipped, so a run that stops
can be started again with the same command.
"""
import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

from runner.metrics import ROOT, load_spec

KEY_FOR = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}


def slug(model):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def plan(spec, models, evals, trials, workers, base_url, repos_dir, out_dir):
    """Every step to run, in order: (kind, eval, model, condition, cwd, argv, out_path)."""
    steps = []
    for name in evals:
        repo = repos_dir / name
        if not repo.exists():
            steps.append(("clone", name, None, None, None,
                          ["git", "clone", "--depth", "1", spec[name]["repo"], str(repo)], None))
    for model in models:
        for name in evals:
            e = spec[name]
            groups = [[c] for c in e["conditions"]] if e["split_runs_by_condition"] and e["condition_flag"] else [None]
            for g in groups:
                cond = g[0] if g else "all"
                out = out_dir / slug(model) / name / f"{cond}.jsonl"
                argv = [sys.executable, "-m", e["package"], "run", model]
                if g:
                    argv += [e["condition_flag"], g[0]]
                argv += e.get("extra_args", [])
                argv += ["--trials", str(trials), "--workers", str(workers)]
                if base_url:
                    argv += ["--base-url", base_url]
                argv += ["--out", str(out.with_suffix(".partial").resolve())]
                steps.append(("run", name, model, cond, repos_dir / name, argv, out))
    return steps


def estimate(spec, steps, trials):
    total = 0
    for kind, name, _, cond, *_ in steps:
        if kind != "run":
            continue
        per = spec[name].get("runs_per_condition", 40)
        n = len(spec[name]["conditions"]) if cond == "all" else 1
        total += per * n * trials
    return total


def check_keys(models):
    missing = sorted({KEY_FOR[m.split(":", 1)[0]] for m in models
                      if m.split(":", 1)[0] in KEY_FOR and not os.environ.get(KEY_FOR[m.split(":", 1)[0]])})
    return missing


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m runner.run_all", description=__doc__.splitlines()[0])
    p.add_argument("--model", action="append", required=True, help="anthropic:MODEL or openai:MODEL (repeatable)")
    p.add_argument("--base-url", help="OpenAI-style server, such as https://openrouter.ai/api/v1")
    p.add_argument("--evals", help="comma-separated eval names (default: all)")
    p.add_argument("--trials", type=int, default=1)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--repos-dir", type=Path, default=ROOT / "repos", help="where eval repos are or will be cloned")
    p.add_argument("--out-dir", type=Path, default=ROOT / "results" / "runs")
    p.add_argument("--dry-run", action="store_true", help="print every command without running anything")
    a = p.parse_args(argv)

    spec = load_spec()
    for m in a.model:
        if m.split(":", 1)[0] not in KEY_FOR:
            p.error(f"--model must start with anthropic: or openai:, got {m!r}")
    evals = [e.strip() for e in a.evals.split(",")] if a.evals else list(spec)
    unknown = [e for e in evals if e not in spec]
    if unknown:
        p.error(f"unknown evals: {', '.join(unknown)}. Known: {', '.join(spec)}")

    steps = plan(spec, a.model, evals, a.trials, a.workers, a.base_url, a.repos_dir.resolve(), a.out_dir.resolve())
    todo = [s for s in steps if s[0] == "clone" or not s[6].exists()]
    print(f"{len(evals)} evals x {len(a.model)} model(s), {a.trials} trial(s): "
          f"about {estimate(spec, todo, a.trials):,} agent episodes still to run "
          f"({len(steps) - len(todo)} finished files skipped).")
    for name in evals:
        e = spec[name]
        if e.get("long_episodes") and any(s[1] == name and s[0] == "run" for s in todo):
            print(f"Warning: {name} episodes are long, about {e['long_episodes']['input_tokens_per_episode']:,} "
                  f"input tokens each. {e['long_episodes']['note']}")

    if a.dry_run:
        for kind, name, model, cond, cwd, cmd, out in todo:
            prefix = "" if cwd is None else f"(cd {shlex.quote(str(cwd))} && "
            suffix = "" if cwd is None else ")"
            print(prefix + shlex.join(cmd) + suffix)
        return 0

    missing = check_keys(a.model)
    if missing:
        print(f"Set {', '.join(missing)} in this terminal first (export NAME=...). Never put a key in a file.",
              file=sys.stderr)
        return 2

    failures = []
    for kind, name, model, cond, cwd, cmd, out in todo:
        if kind == "clone":
            print(f"cloning {name}")
            if subprocess.run(cmd).returncode != 0:
                failures.append((name, "-", "-", "git clone failed"))
            continue
        if not cwd.exists():
            failures.append((name, model, cond, "repo missing"))
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        partial = out.with_suffix(".partial")
        print(f"[{model}] {name} / {cond}", flush=True)
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        if not partial.exists():
            tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no output"]
            failures.append((name, model, cond, tail[0][:200]))
            continue
        if r.returncode != 0:
            # The eval finished and saved its runs; some episodes crashed and are recorded as such.
            note = (r.stderr or "").strip().splitlines()[-1:] or ["some runs crashed"]
            print(f"  note: {note[0][:200]} (kept; crashed runs are not scored)", file=sys.stderr)
        partial.replace(out)
        settings = out.parent.parent / "settings.json"
        host = urlparse(a.base_url).netloc if a.base_url else None
        settings.write_text(json.dumps({"model": model, "endpoint": host or model.split(":", 1)[0],
                                        "trials": a.trials, "last_run": dt.date.today().isoformat()}, indent=2) + "\n")

    if failures:
        print(f"\n{len(failures)} step(s) failed; the rest finished:", file=sys.stderr)
        for name, model, cond, why in failures:
            print(f"  {name} [{model} / {cond}]: {why}", file=sys.stderr)
        print("Run the same command again to retry only these.", file=sys.stderr)
    print("Build the tables with: python3 -m runner.report")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
