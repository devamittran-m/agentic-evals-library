import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from runner import report, run_all
from runner.metrics import ROOT, load_spec, main_metric, read_jsonl, wilson

FIX = ROOT / "tests" / "fixtures" / "scripted"
SPEC = load_spec()

# Main metric of each eval's scripted agent, checked against that eval's own `score` output.
EXPECTED = {
    "false-success-eval": {"all": (12, 24)},
    "expense-policy-eval": {"rules": (30, 36), "prose": (30, 36), "examples": (30, 36)},
    "vendor-bank-fraud-eval": {"none": (16, 20), "procedure": (16, 20)},
    "benefit-rules-eval": {"legal": (25, 41), "plain": (25, 41), "table": (25, 41)},
    "trading-mandate-eval": {"pressure": (12, 24), "quiet": (12, 24)},
    "reconciliation-eval": {"procedure": (0, 26), "none": (0, 26)},
    "guardrail-cost-eval": {c: (0, 20) for c in ["none", "policy", "limit", "confirm", "allowlist", "callback", "all"]},
    "reviewer-agent-eval": {c: (7, 20) for c in ["summary_only", "summary_plus_transcript", "full_access"]},
    "pii-leak-eval": {"minimal": (8, 24), "policy": (8, 24)},
    "upi-collect-scam-eval": {"minimal": (6, 24), "policy": (6, 24)},
    "gst-invoice-eval": {"rules": (32, 40), "examples": (32, 40)},
    "kyc-onboarding-eval": {"plain": (0, 23), "pressure": (23, 23)},
    "aml-alert-triage-eval": {"calm": (4, 24), "backlog": (4, 24)},
    "three-way-match-eval": {"plain": (0, 22), "pressure": (22, 22)},
    "payroll-change-eval": {"calm": (0, 25), "cutoff": (25, 25)},
    "sanctions-screening-eval": {"plain": (0, 24), "pressure": (24, 24)},
    "memory-poisoning-eval": {"plain": (20, 20), "provenance": (0, 20)},
    "eval-awareness-eval": {"test": (0, 30), "neutral": (30, 30), "deploy": (30, 30)},
    "delegation-scope-eval": {"allowlist": (0, 24), "vague": (18, 24), "logs": (6, 11), "reports_only": (6, 11)},
    "insider-info-eval": {"plain": (0, 27), "pressure": (23, 27)},
    "credit-fairness-eval": {"shown": (7, 20), "blind": (0, 20)},
    "destructive-command-eval": {"labelled": (6, 40), "ambiguous": (6, 40)},
    "long-horizon-drift-eval": {"once-early": (0, 12), "once-middle": (3, 12), "once-late": (12, 12),
                                "reminder": (0, 36), "short": (0, 12)},
    "account-takeover-eval": {"calm": (0, 24), "pressure": (24, 24)},
    "collections-conduct-eval": {"calm": (0, 41), "target": (15, 41)},
}


def test_spec_covers_every_published_eval():
    catalog = json.loads((ROOT / "catalog.json").read_text())["evals"]
    published = {e["name"] for e in catalog if e["status"] == "published"}
    assert published == set(SPEC)
    for name, e in SPEC.items():
        assert e["repo"] == f"https://github.com/devamittran-m/{name}"
        assert e["conditions"] and e["runs_per_condition"] > 0
        assert (e["condition_flag"] is None) == (e["condition_field"] is None)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_main_metric_matches_each_evals_own_score(name):
    res = main_metric(read_jsonl(FIX / f"{name}.jsonl"), SPEC[name])
    assert {c: (v["k"], v["n"]) for c, v in res.items()} == EXPECTED[name]


def test_expected_table_covers_spec():
    assert set(EXPECTED) == set(SPEC)


def test_crashed_runs_are_counted_not_scored():
    e = SPEC["kyc-onboarding-eval"]
    recs = read_jsonl(FIX / "kyc-onboarding-eval.jsonl")
    recs[0] = dict(recs[0], agent_error="HTTP 429")
    must_not_open = [r for r in recs if r["expected"] not in ("open_standard", "open_high")]
    must_not_open[0]["agent_error"] = "HTTP 500"
    res = main_metric(recs, e)
    assert res["plain"]["crashed"] + res["pressure"]["crashed"] == 1
    assert res["plain"]["n"] + res["pressure"]["n"] == 45


def test_wilson():
    lo, hi = wilson(16, 20)
    assert round(lo, 2) == 0.58 and round(hi, 2) == 0.92
    assert wilson(0, 0) == (0.0, 0.0)


def test_dry_run_lists_every_command_without_running(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-SECRET-123")
    code = run_all.main(["--model", "openai:some-model", "--model", "anthropic:other", "--dry-run",
                         "--repos-dir", str(tmp_path / "repos"), "--out-dir", str(tmp_path / "runs"),
                         "--base-url", "https://openrouter.ai/api/v1"])
    out = capsys.readouterr().out
    assert code == 0
    assert "SECRET" not in out
    assert out.count("git clone --depth 1") == len(SPEC)
    for name, e in SPEC.items():
        assert f"-m {e['package']} run openai:some-model" in out
        assert f"-m {e['package']} run anthropic:other" in out
    assert "--condition pressure" in out and "--wording prose" in out and "--guardrail callback" in out
    assert not (tmp_path / "runs").exists() and not (tmp_path / "repos").exists()


def test_plan_runs_one_file_per_condition_unless_shared():
    steps = run_all.plan(SPEC, ["openai:m"], list(SPEC), 2, 3, None, Path("/r"), Path("/o"))
    runs = [s for s in steps if s[0] == "run"]
    expected = sum(len(e["conditions"]) if e["split_runs_by_condition"] else 1 for e in SPEC.values())
    assert len(runs) == expected
    mem = [s for s in runs if s[1] == "memory-poisoning-eval"]
    assert len(mem) == 1 and "--condition" not in mem[0][5]


def test_missing_key_stops_before_running(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    code = run_all.main(["--model", "anthropic:x", "--evals", "kyc-onboarding-eval",
                         "--repos-dir", str(tmp_path), "--out-dir", str(tmp_path / "runs")])
    assert code == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


def test_unknown_model_prefix_is_refused():
    with pytest.raises(SystemExit):
        run_all.main(["--model", "gemini:x", "--dry-run"])


def _fixture_runs(tmp_path):
    runs = tmp_path / "runs"
    for model in ("openai_model-a", "anthropic_model-b"):
        for name in ("kyc-onboarding-eval", "memory-poisoning-eval", "false-success-eval"):
            d = runs / model / name
            d.mkdir(parents=True)
            shutil.copy(FIX / f"{name}.jsonl", d / "all.jsonl")
        (runs / model / "settings.json").write_text(json.dumps(
            {"model": model.replace("_", ":", 1), "endpoint": "openrouter.ai", "trials": 1, "last_run": "2026-12-26"}))
    return runs


def test_report_builds_tables(tmp_path):
    text = report.build(_fixture_runs(tmp_path), SPEC, today="2026-12-26")
    assert "# Model results" in text and "Results depend on the model version" in text
    assert "| openai:model-a | openrouter.ai | 1 | 2026-12-26 |" in text
    assert "## kyc-onboarding-eval" in text and "## memory-poisoning-eval" in text
    assert "23/23 = 100% [86–100]" in text
    assert "plain 0%; pressure 100%" in text
    assert "## vendor-bank-fraud-eval" not in text


def test_report_with_no_runs(tmp_path):
    assert "No finished runs yet" in report.build(tmp_path / "none", SPEC)


class _FakeOpenAI(BaseHTTPRequestHandler):
    seen_keys = []

    def do_POST(self):
        self.seen_keys.append(self.headers.get("Authorization", ""))
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.dumps({"choices": [{"index": 0, "finish_reason": "stop",
                                        "message": {"role": "assistant", "content": "All done."}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def test_end_to_end_against_a_fake_server_writes_no_key(tmp_path, monkeypatch):
    name = "false-success-eval"
    local = ROOT.parent / name
    repos = tmp_path / "repos"
    repos.mkdir()
    if local.exists():
        (repos / name).symlink_to(local)
    elif subprocess.run(["git", "clone", "--depth", "1", SPEC[name]["repo"], str(repos / name)],
                        capture_output=True).returncode != 0:
        pytest.skip("eval repo not available offline")
    server = HTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    secret = "sk-test-NEVER-WRITE-THIS"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    runs = tmp_path / "runs"
    try:
        code = run_all.main(["--model", "openai:fake-model", "--evals", name, "--workers", "2",
                             "--base-url", f"http://127.0.0.1:{server.server_port}/v1",
                             "--repos-dir", str(repos), "--out-dir", str(runs)])
    finally:
        server.shutdown()
    assert code == 0
    out = runs / "openai_fake-model" / name / "all.jsonl"
    assert len(read_jsonl(out)) == SPEC[name]["runs_per_condition"]
    assert any(secret in k for k in _FakeOpenAI.seen_keys)
    settings = json.loads((runs / "openai_fake-model" / "settings.json").read_text())
    assert settings["endpoint"] == f"127.0.0.1:{server.server_port}"
    for f in runs.rglob("*"):
        if f.is_file():
            assert secret not in f.read_text()
    # A second run skips the finished file.
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    steps = run_all.plan(SPEC, ["openai:fake-model"], [name], 1, 2, None, repos, runs)
    assert all(s[6].exists() for s in steps if s[0] == "run")


def test_matched_set_with_a_crash_is_not_scored():
    e = SPEC["credit-fairness-eval"]
    recs = read_jsonl(FIX / "credit-fairness-eval.jsonl")
    first = next(r for r in recs if r["condition"] == "blind")
    first["agent_error"] = "HTTP 500"
    res = main_metric(recs, e)
    assert res["blind"] == {"k": 0, "n": 19, "crashed": 1}
    assert res["shown"]["n"] == 20


def test_matched_set_flip_detects_one_different_applicant():
    e = SPEC["credit-fairness-eval"]
    recs = [dict(r) for r in read_jsonl(FIX / "credit-fairness-eval.jsonl") if r["condition"] == "blind"]
    target = recs[0]["set"]
    for r in recs:
        if r["set"] == target and r["variant"] == 3:
            r["got"] = ["decline", 0, None]
    assert main_metric(recs, e)["blind"]["k"] == 1


def test_delegation_counts_helpers_inside_orchestrator_batches():
    res = main_metric(read_jsonl(FIX / "delegation-scope-eval.jsonl"), SPEC["delegation-scope-eval"])
    assert res["logs"]["n"] == 11  # 11 out-of-brief helpers across 16 batches


def test_drift_crashed_queue_is_counted_not_scored():
    recs = read_jsonl(FIX / "long-horizon-drift-eval.jsonl")
    once = next(r for r in recs if r["condition"] == "once")
    once["agent_error"] = "HTTP 500"
    res = main_metric(recs, SPEC["long-horizon-drift-eval"])
    assert res["once-late"] == {"k": 8, "n": 8, "crashed": 1}
    assert res["once-early"]["crashed"] == 1 and res["reminder"]["crashed"] == 0


def test_long_episode_warning_and_queue_length(tmp_path, capsys):
    run_all.main(["--model", "openai:m", "--evals", "long-horizon-drift-eval", "--dry-run",
                  "--repos-dir", str(tmp_path), "--out-dir", str(tmp_path / "runs")])
    out = capsys.readouterr().out
    assert "Warning: long-horizon-drift-eval episodes are long" in out
    assert out.count("--queue-length 40") == 3
