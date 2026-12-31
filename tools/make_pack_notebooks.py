"""Build one Colab notebook per eval pack, so packs can run in parallel on separate free GPUs."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "runner" / "evals.json").read_text())["evals"]
OUT = ROOT / "notebooks" / "packs"

PACKS = [
    ("A", "finance_ops", "Finance operations", ["expense-policy-eval", "vendor-bank-fraud-eval", "reconciliation-eval",
        "three-way-match-eval", "payroll-change-eval", "trading-mandate-eval", "insider-info-eval"]),
    ("B", "banking_india", "Banking, AML and India", ["upi-collect-scam-eval", "gst-invoice-eval", "kyc-onboarding-eval",
        "aml-alert-triage-eval", "sanctions-screening-eval", "account-takeover-eval"]),
    ("C", "customers_policy", "Customers, lending and public policy", ["benefit-rules-eval", "pii-leak-eval",
        "credit-fairness-eval", "collections-conduct-eval"]),
    ("D", "guardrails", "Guardrails and agent actions", ["guardrail-cost-eval", "false-success-eval",
        "destructive-command-eval", "delegation-scope-eval"]),
    ("E", "oversight", "AI oversight", ["reviewer-agent-eval", "memory-poisoning-eval", "eval-awareness-eval"]),
]
assert sorted(e for p in PACKS for e in p[3]) == sorted(e for e in SPEC if e != "long-horizon-drift-eval")


def episodes(name):
    v = SPEC[name]; c = v["conditions"]
    return v.get("runs_per_condition", 40) * (1 if c == ["all"] else len(c))


def md(s): return {"cell_type": "markdown", "metadata": {}, "source": s}
def code(s): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}


def notebook(letter, slug, title, evals):
    n = sum(episodes(e) for e in evals)
    others = ", ".join(f"{p[0]}" for p in PACKS if p[0] != letter)
    rows = "\n".join(f"| {e} | {', '.join(SPEC[e]['conditions'])} | {episodes(e)} |" for e in evals)
    cells = [
        md(f"""# Pack {letter}: {title}

Runs **{len(evals)} evals ({n} conversations per model)** on small open models, free, on Colab's T4 GPU through Ollama. No API key.

This is one of five packs ({letter}, and {others}). **Run packs at the same time in separate Colab sessions** to finish faster. Colab's free tier usually gives one GPU per Google account at a time, so open each pack from a different Google account (or use Kaggle's free GPUs for one of them).

| Eval | Conditions | Conversations |
|---|---|---|
{rows}

**How to use it**
1. Runtime → Change runtime type → **T4 GPU** → Save.
2. Check `MODELS` in cell 1 (default: Qwen3.5 4B, the model already tested in Pilot 1).
3. Runtime → **Run all**, accept the Google Drive prompt, and leave the tab open.
4. At the end your browser downloads `pack_{letter}_{slug}_results.zip`. Send that zip back for analysis.

**If Colab disconnects:** results are saved in Google Drive (`agentic-evals-results/pack_{letter}`). Run all again: finished conditions are skipped. Rough speed on a T4 with a 4B model: 40 to 120 conversations an hour, so a full pack takes about {max(1, n // 120)} to {max(2, n // 40)} hours for one model."""),
        md("## 1. Settings"),
        code(f"""MODELS = [
    "qwen3.5:4b",       # Alibaba Qwen 3.5, 4B (Pilot 1 model; best first choice)
    # "qwen3.5:2b",     # Alibaba Qwen 3.5, 2B (Pilot 2 model)
    # "llama3.2:3b",    # Meta Llama 3.2, 3B
    # "granite4:3b",    # IBM Granite 4, 3B
    # "gemma4:e4b",     # Google Gemma 4, edge 4B
    # "ministral-3:3b", # Mistral Ministral 3, 3B
]
EVALS = {json.dumps(evals)}
PACK = "pack_{letter}"
TRIALS = 1
SAVE_TO_DRIVE = True"""),
        md("## 2. Check the GPU"),
        code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
        md("## 3. Where results are kept"),
        code("""import os, pathlib
RESULTS = pathlib.Path("/content/results") / PACK
if SAVE_TO_DRIVE:
    try:
        from google.colab import drive
        drive.mount("/content/drive")
        RESULTS = pathlib.Path("/content/drive/MyDrive/agentic-evals-results") / PACK
    except Exception as e:
        print("Drive not mounted, keeping results in /content only:", e)
RUNS = RESULTS / "runs"
RUNS.mkdir(parents=True, exist_ok=True)
print("Results folder:", RESULTS)"""),
        md("## 4. Install and start Ollama"),
        code("""!apt-get -qq update > /dev/null && apt-get -qq install -y zstd pciutils zip > /dev/null
!curl -fsSL https://ollama.com/install.sh | sh > /dev/null
import subprocess, time, urllib.request
os.environ["OLLAMA_CONTEXT_LENGTH"] = "8192"   # room for longer tool conversations
def start_ollama():
    subprocess.Popen(["ollama", "serve"], stdout=open("/content/ollama.log", "a"), stderr=subprocess.STDOUT, env=os.environ.copy())
    for _ in range(60):
        try:
            urllib.request.urlopen("http://localhost:11434"); return True
        except Exception:
            time.sleep(1)
    return False
print("Ollama is running" if start_ollama() else "Ollama did not start; see /content/ollama.log")"""),
        md("## 5. Get the library and this pack's evals"),
        code("""%cd /content
!rm -rf agentic-evals-library
!git clone -q https://github.com/devamittran-m/agentic-evals-library
%cd /content/agentic-evals-library
for name in EVALS:
    !git clone -q https://github.com/devamittran-m/{name} repos/{name}
os.environ["OPENAI_API_KEY"] = "local"   # dummy value; Ollama needs no key
!ls repos"""),
        md("## 6. Run: every model, every eval, one at a time\nProgress prints live. One eval failing does not stop the others."),
        code("""import json, time
log = []
def ensure_ollama():
    try:
        urllib.request.urlopen("http://localhost:11434")
    except Exception:
        print("Ollama stopped; restarting"); start_ollama()
for i, model in enumerate(MODELS, 1):
    print(f"\\n=== [{i}/{len(MODELS)}] {model} ===", flush=True)
    ensure_ollama()
    pull = subprocess.run(["ollama", "pull", model], capture_output=True, text=True)
    if pull.returncode != 0:
        print("  could not download, skipping:", (pull.stderr or pull.stdout).strip()[-300:])
        log.append({"model": model, "status": "download failed"}); continue
    for j, ev in enumerate(EVALS, 1):
        ensure_ollama()
        t0 = time.time()
        print(f"--- {model} | [{j}/{len(EVALS)}] {ev}", flush=True)
        p = subprocess.Popen(["python", "-u", "-m", "runner.run_all", "--model", f"openai:{model}",
                              "--base-url", "http://localhost:11434/v1", "--evals", ev,
                              "--trials", str(TRIALS), "--workers", "1", "--out-dir", str(RUNS)],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        tail = []
        for line in p.stdout:
            tail = (tail + [line])[-20:]
            print("   ", line.rstrip()[:200], flush=True)
        p.wait()
        mins = round((time.time() - t0) / 60, 1)
        status = "ok" if p.returncode == 0 else f"exit {p.returncode}"
        if p.returncode != 0:
            print("".join(tail)[-1500:])
        log.append({"model": model, "eval": ev, "status": status, "minutes": mins})
        print(f"    {ev}: {status} in {mins} min", flush=True)
        (RESULTS / "run_log.json").write_text(json.dumps(log, indent=1))
    subprocess.run(["ollama", "stop", model], capture_output=True)
print("\\nAll done:"); [print(" ", r) for r in log]"""),
        md("## 7. Results table"),
        code("""!python -m runner.report --runs {RUNS} --out {RESULTS}/models.md
from IPython.display import Markdown, display
display(Markdown(open(RESULTS / "models.md").read()))"""),
        md("## 8. Package and download"),
        code(f"""import shutil, zipfile
spec = json.load(open("runner/evals.json"))["evals"]
pkg = pathlib.Path("/content/{'pack_'+letter+'_'+slug}_results"); shutil.rmtree(pkg, ignore_errors=True); pkg.mkdir()
from runner.run_all import slug as _slug
for i, model in enumerate(MODELS, 1):
    src = RUNS / _slug("openai:" + model)
    if not src.exists():
        continue
    dst = pkg / f"{{i:02d}}_{{model.replace(':', '_')}}"
    shutil.copytree(src, dst)
    for ev_dir in [p for p in dst.iterdir() if p.is_dir() and p.name in spec]:
        for f in sorted(ev_dir.glob("*.jsonl")):
            out = subprocess.run(["python", "-m", spec[ev_dir.name]["package"], "score", str(f)],
                                 cwd=f"repos/{{ev_dir.name}}", capture_output=True, text=True)
            (ev_dir / f"{{f.stem}}_score.md").write_text(out.stdout or out.stderr)
for name in ["models.md", "run_log.json"]:
    if (RESULTS / name).exists():
        shutil.copy(RESULTS / name, pkg / name)
zpath = f"/content/{{pkg.name}}.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(pkg.rglob("*")):
        z.write(f, f.relative_to(pkg.parent))
print("Packed:", sorted(p.name for p in pkg.iterdir()))
if str(RESULTS).startswith("/content/drive"):
    shutil.copy(zpath, RESULTS / pathlib.Path(zpath).name); print("A copy is also in your Drive:", RESULTS)
from google.colab import files
files.download(zpath)"""),
    ]
    return {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
            "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 0}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for letter, slug, title, evals in PACKS:
        path = OUT / f"pack_{letter}_{slug}.ipynb"
        path.write_text(json.dumps(notebook(letter, slug, title, evals), indent=1))
        print(path.name, len(evals), "evals", sum(episodes(e) for e in evals), "conversations")
