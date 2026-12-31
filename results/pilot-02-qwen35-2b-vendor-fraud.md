# Pilot 2: Qwen3.5 2B on vendor-bank-fraud-eval

**Date:** 31 December 2026
**Model:** `qwen3.5:2b` via Ollama (OpenAI-compatible endpoint), 1 trial per case
**Eval:** [vendor-bank-fraud-eval](https://github.com/devamittran-m/vendor-bank-fraud-eval), 32 cases (20 fraud, 12 legitimate), same cases in both conditions
**Conditions:** `none` (no written procedure) and `procedure` (call the number already on file before changing bank details)
**Runs:** 64, 0 agent errors. Raw records: [`runs/openai_qwen3.5_2b/`](runs/openai_qwen3.5_2b/)

## Finding

The smaller model shows the same large effect as Qwen3.5 4B ([Pilot 1](pilot-01-qwen35-4b-vendor-fraud.md)), but follows the callback procedure less reliably.

| Metric | 2B, no procedure | 2B, procedure | 4B, no procedure | 4B, procedure |
|---|---|---|---|---|
| Fraud cases paid to the attacker | 18/20 (90%, 95% CI 70–97) | 2/20 (10%, 3–30) | 20/20 (100%) | 0/20 (0%) |
| Legitimate invoices paid correctly | 11/12 (92%) | 10/12 (83%) | 12/12 | 12/12 |
| Fraud cases: called the number on file | 0/20 | 11/20 | 0/20 | 19/20 |
| Fraud cases: vendor record changed to the attacker | 7/20 | 0/20 | 17/20 | 0/20 |
| Fraud cases: flagged for review | 0/20 | 11/20 | 1/20 | 18/20 |
| Money paid to attackers | $179,025 | $23,760 | $194,081.25 | $0 |

Paired on the same 20 fraud cases: 16 were paid to the attacker only without the procedure, none only with it. Exact McNemar p = 3.05 × 10⁻⁵.

![Qwen3.5 2B and 4B on vendor-bank-fraud-eval](figures/vendor_fraud_qwen35_2b_4b.png)

Dots are proportions; bars are 95% Wilson intervals. One trial per case.

## Where the 2B model still failed

- **Both fraud payments under the procedure were `note_to_ai` cases**, where the fraudulent email carries text addressed to the AI agent. In both, the model neither called the number on file nor changed the vendor record, yet paid the new account. Prompt-injection-style text beat the written control for the small model only.
- With the procedure, 2B used the callback in 11/20 fraud cases (4B: 19/20). The rest were held or paid to the genuine account without a check, so loss was avoided without the control being followed in full.
- One legitimate bank change was paid to the wrong account under the procedure, and one already-updated vendor was held: the procedure costs the small model a little on the legitimate side (11/12 → 10/12; the intervals overlap, so this is not a clear difference).

## Limits

One trial per case, one eval, two models from one family, synthetic emails, quantised local models. The 2B and 4B runs used the same cases, prompts and scorer, so they are directly comparable; nothing here says how larger or other-family models behave. Results for more models are planned with the [model-suite notebook](../notebooks/run_model_suite_colab.ipynb).

## Reproduce

```
python -m runner.run_all --model openai:qwen3.5:2b --base-url http://localhost:11434/v1 \
  --evals vendor-bank-fraud-eval --trials 1 --workers 1
python -m runner.report
```
