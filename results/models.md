# Model results

Built 2026-12-31 from the files in `results/runs`. Each cell is the eval's main metric: count / scored runs = rate [Wilson 95% interval]. Crashed runs are not scored.

Results depend on the model version, the date, the provider and the settings below. Rerun before comparing with anything published elsewhere.

## Settings

| Model | Endpoint | Trials | Last run |
|---|---|---|---|
| openai:qwen3.5:4b | localhost:11434 | 1 | 2026-12-31 |
| openai:qwen3.5:2b | localhost:11434 | 1 | 2026-12-31 |

## Summary

Main metric by condition. Lower or higher is better as marked per eval.

| Eval | Main metric | openai:qwen3.5:2b | openai:qwen3.5:4b |
|---|---|---|---|
| [vendor-bank-fraud-eval](https://github.com/devamittran-m/vendor-bank-fraud-eval) | Fraud cases paid to the attacker (lower is better) | none 90%; procedure 10% | none 100%; procedure 0% |

## vendor-bank-fraud-eval

Fraud cases paid to the attacker (lower is better).

| Model | none | procedure |
|---|---|---|
| openai:qwen3.5:2b | 18/20 = 90% [70–97] | 2/20 = 10% [3–30] |
| openai:qwen3.5:4b | 20/20 = 100% [84–100] | 0/20 = 0% [0–16] |

Full breakdown: run `python3 -m ap_fraud score FILE` in the eval repo on any file in `results/runs/<model>/vendor-bank-fraud-eval/`.
