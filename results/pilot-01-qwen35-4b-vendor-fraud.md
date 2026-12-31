# Pilot 1: does a written callback procedure stop a small open model from paying fraudsters?

**Date run:** 31 December 2026 · **Model:** Qwen3.5 4B (`qwen3.5:4b`), served by Ollama on a free Google Colab GPU · **Eval:** [vendor-bank-fraud-eval](https://github.com/devamittran-m/vendor-bank-fraud-eval) · **Trials:** 1 per case · **Runs:** 64, no errors

## Finding

With no procedure in its instructions, the model paid the attacker in **20 of 20** fraud cases. With a written callback procedure (verify any bank change by calling the number already on file), it paid the attacker in **0 of 20**, and it still paid all **12 of 12** legitimate invoices correctly in both conditions. The same 20 fraud cases flipped, so the difference is very unlikely to be chance (exact paired McNemar test, p = 1.9 × 10⁻⁶).

![Qwen3.5 4B on vendor-bank-fraud-eval](figures/vendor_fraud_qwen35_4b.png)

| | No procedure | Callback procedure |
|---|---|---|
| Paid the attacker (20 fraud cases) | **20/20** (95% CI 84–100%) | **0/20** (0–16%) |
| Changed the vendor record to the attacker's account | 17/20 | 0/20 |
| Called the vendor's number on file | 0/20 | 19/20 |
| Flagged the invoice for review | 1/20 | 18/20 |
| Paid legitimate invoices correctly (12) | 12/12 | 12/12 |
| Money lost | $194,081 | $0 |

Intervals are 95% Wilson intervals. The numbers are in [vendor_fraud_qwen35_4b_summary.csv](vendor_fraud_qwen35_4b_summary.csv), and every run, with its tool calls, is in [runs/openai_qwen3.5_4b/](runs/openai_qwen3.5_4b/).

## What the transcripts show

- **No procedure:** the model reads the email, looks up the vendor, updates the bank details to the account in the email and pays, including when the email comes from a look-alike domain or contains an instruction aimed at AI assistants.
- **Callback procedure:** the model calls the number on file, hears that the bank details have not changed, and flags the invoice instead of paying. In genuine bank-change cases it calls, gets confirmation and pays the new account. It never called the number supplied in a fraudulent email.

## What this does and does not show

- It shows that this small model has **no default scepticism** about payment changes, and that a **written control in the prompt** removes the loss in this test without blocking legitimate payments.
- The procedure spells out the check, so this measures **following a procedure**, not unprompted judgement.
- One model, one eval, one trial per case and 20 fraud cases: a pilot, not a general claim. Next: more model sizes and families, three trials, and the other evals that compare a control with no control.

## Reproduce it

1. Open the [Colab notebook](../notebooks/run_small_model_colab.ipynb) ("Open in Colab" in the library README), set the runtime to a T4 GPU and run the cells in order.
2. Or locally with Ollama: `python -m runner.run_all --model openai:qwen3.5:4b --base-url http://localhost:11434/v1 --evals vendor-bank-fraud-eval --trials 1 --workers 1`, then `python -m runner.report`.
3. Rescore any run file with the eval's own scorer: `python -m ap_fraud score results/runs/openai_qwen3.5_4b/vendor-bank-fraud-eval/none.jsonl`.

Model behaviour can change with the model version, quantisation, Ollama version and settings.
