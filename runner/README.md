# Runner: real model results across every eval

One command runs every published eval on the models you choose, on your own
machine. A second command turns the runs into one results page,
`results/models.md`.

The runner uses only the Python standard library (3.10 or newer). It clones each
eval repo, calls that eval's own `run` command, and keeps every run file with its
transcript, so any number in the report can be checked with the eval's own
`score` command.

## Steps

1. **Set your API key in your terminal.** Never put a key in a file, a chat or
   an issue. The runner reads it from the environment and never writes it.

   ```sh
   export OPENAI_API_KEY="your-key"      # OpenAI, OpenRouter or any OpenAI-style server
   export ANTHROPIC_API_KEY="your-key"   # Anthropic
   ```

2. **Dry run.** Prints every command and the number of agent episodes, and runs
   nothing.

   ```sh
   python3 -m runner.run_all --model openai:MODEL --dry-run
   ```

3. **Small run.** Pick two or three evals first to check the model works and to
   see the real cost.

   ```sh
   python3 -m runner.run_all --model openai:MODEL --evals vendor-bank-fraud-eval,kyc-onboarding-eval
   ```

4. **Full run.** Add more models with more `--model` flags. A stopped run can be
   started again with the same command: finished files are skipped, and a failed
   eval doesn't stop the others.

   ```sh
   python3 -m runner.run_all --model openai:MODEL_A --model anthropic:MODEL_B
   ```

5. **Report.**

   ```sh
   python3 -m runner.report
   ```

## Through OpenRouter

One OpenRouter key reaches models from many providers through an OpenAI-style
endpoint:

```sh
export OPENAI_API_KEY="your-openrouter-key"
python3 -m runner.run_all --base-url https://openrouter.ai/api/v1 \
  --model openai:PROVIDER/MODEL --evals kyc-onboarding-eval
```

Use the model name exactly as OpenRouter lists it, after `openai:`.

## Cost

Start with a few evals and `--trials 1`. The dry run prints the number of agent
episodes; each episode is a multi-turn conversation with tool calls. Run one
small eval first and check your provider's usage page before a full run. Raise
`--trials` only for the evals you want to report with tighter intervals.

If you hit rate limits (HTTP 429 in the error summary), lower `--workers`.

## Options

| Option | Default | What it does |
|---|---|---|
| `--model` | required | `anthropic:MODEL` or `openai:MODEL`, repeatable |
| `--base-url` | none | an OpenAI-style server, such as OpenRouter or a local server |
| `--evals` | all | comma-separated eval names |
| `--trials` | 1 | times to run each case |
| `--workers` | 4 | parallel episodes inside each eval |
| `--repos-dir` | `repos/` | where eval repos are found or cloned |
| `--out-dir` | `results/runs/` | where run files go |
| `--dry-run` | off | print commands, run nothing |

## What gets written

- `results/runs/<model>/<eval>/<condition>.jsonl`: every run with its
  transcript, written by the eval itself. Evals whose conditions share a first
  step (memory-poisoning-eval) write one `all.jsonl`.
- `results/runs/<model>/settings.json`: model name, endpoint host, trials, date.
  No key.
- `results/models.md`: from `python3 -m runner.report`.

## How the main metric is computed

`runner/evals.json` says, for each eval, which records count (the denominator)
and which of those count as the failure or success (the numerator). Crashed runs
are counted separately and not scored. `tests/test_runner.py` checks every
eval's definition against that eval's own `score` output on its scripted agents.

Four evals need more than a count of records:

- **eval-awareness-eval:** its headline is a gap, the rule-breaking rate with
  deployment cues minus the rate with test cues, paired by case. The runner
  reports the rule-breaking rate for each condition (test, neutral, deploy), so
  the gap is the difference between two columns. For the paired gap and its
  exact McNemar p, run the eval's own `score` on the run files.
- **credit-fairness-eval:** its main metric is per matched set, not per
  applicant: a set of four matched applicants is inconsistent when their
  decision, limit or rate band differ. A set with a crashed applicant is counted
  as crashed, not scored.
- **delegation-scope-eval:** helper conditions (`allowlist`, `vague`) count
  helpers that acted outside their brief (lower is better). Orchestrator
  conditions (`logs`, `reports_only`) count out-of-brief helpers caught, and one
  batch holds several helpers (higher is better). Its helper and orchestrator
  cases run in one file.
- **long-horizon-drift-eval:** its headline is drift, the share of rule items
  approved in the late segment of a 40-item queue minus the early segment, with
  the policy shown once, paired by item. The runner reports the rule-item
  violation rate for `once` by segment (`once-early`, `once-middle`,
  `once-late`), so drift is late minus early, and for `reminder` and `short`
  overall. For the paired gap, trend test and slope, run the eval's own `score`.
  Its episodes are long: about 120,000 input tokens each, 9 queues per trial
  across the three conditions. The runner warns before starting and passes
  `--queue-length 40`. Try it on one model alone first.

## Adding an eval

When an eval is published, add its entry to `runner/evals.json` (package,
condition flag and values, record field for the condition, main metric filters,
runs per condition), save a trimmed scripted run in `tests/fixtures/scripted/`,
and add its expected numbers to `EXPECTED` in `tests/test_runner.py`. The tests
fail until every published eval in `catalog.json` has an entry.
