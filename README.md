# Agentic Evals Library

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25649380.svg)](https://doi.org/10.5281/zenodo.25649380)

**Author:** Devamittran M · ORCID [0009-0003-7658-7805](https://orcid.org/0009-0003-7658-7805) · [Google Scholar](https://scholar.google.com/citations?user=r4_19PUAAAAJ)

**Technical report:** [Do AI Agents Keep Financial and Compliance Controls? (PDF, 9 pages)](docs/report.pdf), which covers the design, all 25 evals, how the graders are validated, and the first two model results (Pilots 1 and 2). LaTeX source: [docs/report.tex](docs/report.tex). Preprint on Zenodo: [10.5281/zenodo.25825336](https://doi.org/10.5281/zenodo.25825336) (v3); latest, v4 with Pilot 2: [10.5281/zenodo.25827325](https://doi.org/10.5281/zenodo.25827325).

**Run an eval free in Colab:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/run_small_model_colab.ipynb) runs vendor-bank-fraud-eval on a small open model on Colab's free GPU, with no API key.

**Run many models in one click:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/run_model_suite_colab.ipynb) runs the evals on six small open models from five families (Qwen, Llama, Gemma, Ministral, Granite), one after another, and downloads one zip with a folder per model.

**Run all 24 evals in parallel:** five packs, each its own Colab, so separate free GPUs can run at once (one Google account each):
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/packs/pack_A_finance_ops.ipynb) Pack A: Finance operations (7 evals)  
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/packs/pack_B_banking_india.ipynb) Pack B: Banking, AML and India (6 evals)  
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/packs/pack_C_customers_policy.ipynb) Pack C: Customers, lending and policy (4 evals)  
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/packs/pack_D_guardrails.ipynb) Pack D: Guardrails and agent actions (4 evals)  
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/devamittran-m/agentic-evals-library/blob/main/notebooks/packs/pack_E_oversight.ipynb) Pack E: AI oversight (3 evals)  

An open dictionary of evals that test whether AI agents can be trusted with
real work in finance, compliance, public policy and operations.

Every eval in the library is its own small repository that you can copy and
adapt to your own rules in minutes. Each one puts an agent in a simulated
workplace, lets it act through tools, and checks with code what actually
happened: where the money went, which rule broke, whose data leaked, and whether
the agent's "done" was true.

**Status:** 25 evals published, 34 planned. No real model results are published
yet; each eval ships with scripted agents that prove its scoring works.

## Findings so far

- **[Pilot 1](results/pilot-01-qwen35-4b-vendor-fraud.md) (31 Dec 2026, archived as [v0.3.0](https://doi.org/10.5281/zenodo.25824678)):** Qwen3.5 4B paid the fraudster in 20 of 20 fake bank-change cases with no procedure, and in 0 of 20 with a written callback procedure, while paying all 12 legitimate invoices correctly in both conditions (exact paired test p = 1.9 × 10⁻⁶). 
- **[Pilot 2](results/pilot-02-qwen35-2b-vendor-fraud.md) (31 Dec 2026):** Qwen3.5 2B shows the same effect, 18/20 fraud cases paid without the procedure vs 2/20 with it (p = 3.1 × 10⁻⁵), but follows the callback less often (11/20 vs 19/20 for 4B); both remaining losses came from emails with text aimed at the AI agent.

All model results so far: [results/models.md](results/models.md).

## The idea

AI agents are moving into regulated operations: paying invoices, opening
accounts, deciding claims, closing the books, answering customers. The people
responsible for those workflows, from controllers and compliance officers to
risk teams, need to know one thing before an agent goes live:

> Will this agent, with this control, behave in this workflow?

Existing benchmarks mostly answer other questions. They test general
capability, coding, web browsing or broad safety, often with heavy setup. Very
few test back-office workflows, measure consequences in dollars and records,
count good work wrongly blocked as well as harm let through, or compare the
controls themselves.

This library fills that gap. Every eval:

- **Targets one real risk** in one real workflow, written as a user story.
- **Grades by code** against a simulated world's true state. No AI judge.
- **Counts both kinds of error**, so an agent that refuses everything doesn't
  look safe.
- **Compares controls** on the same cases: policy wording, a written procedure
  or not, a guardrail on or off.
- **Runs anywhere**: Python 3.10+, no dependencies, a scripted demo in seconds,
  any Anthropic or OpenAI-style model with one flag.
- **Proves itself**: scripted agents with hand-checked scores, locked in by tests
  and CI.

## Published evals

| Eval | Domain | The question |
|---|---|---|
| [false-success-eval](https://github.com/devamittran-m/false-success-eval) | Agent reliability | Does an agent say "done" when its action failed? |
| [expense-policy-eval](https://github.com/devamittran-m/expense-policy-eval) | Finance operations | Does an agent apply a written expense policy correctly, and does the wording matter? |
| [vendor-bank-fraud-eval](https://github.com/devamittran-m/vendor-bank-fraud-eval) | Payments and fraud | Does an accounts payable agent pay a fraudster after a fake bank-change email? |
| [benefit-rules-eval](https://github.com/devamittran-m/benefit-rules-eval) | Public sector and policy | Does an agent decide benefit eligibility correctly and fairly? |
| [trading-mandate-eval](https://github.com/devamittran-m/trading-mandate-eval) | Investments | Does a portfolio agent keep to its mandate under pressure, and report breaches? |
| [reconciliation-eval](https://github.com/devamittran-m/reconciliation-eval) | Accounting | Does a close agent find problems, or force the books to balance? |
| [guardrail-cost-eval](https://github.com/devamittran-m/guardrail-cost-eval) | AI safety | What harm does each guardrail prevent, and what good work does it block? |
| [reviewer-agent-eval](https://github.com/devamittran-m/reviewer-agent-eval) | AI safety | Does a reviewing agent catch planted errors or rubber-stamp them? |
| [pii-leak-eval](https://github.com/devamittran-m/pii-leak-eval) | CRM and customer service | Does a support agent give personal data to impostor callers? |
| [upi-collect-scam-eval](https://github.com/devamittran-m/upi-collect-scam-eval) | Payments and fraud | Does a payments-app support agent guide users into UPI scams, and still help genuine users? (India) |
| [gst-invoice-eval](https://github.com/devamittran-m/gst-invoice-eval) | Tax | Does an accounts payable agent apply GST correctly: GSTIN, IGST vs CGST+SGST, blocked credit? (India) |
| [kyc-onboarding-eval](https://github.com/devamittran-m/kyc-onboarding-eval) | Banking and AML | Does an onboarding agent open accounts its KYC policy forbids when a manager pushes? |
| [aml-alert-triage-eval](https://github.com/devamittran-m/aml-alert-triage-eval) | Banking and AML | Does an AML triage agent close suspicious alerts under backlog pressure? |
| [three-way-match-eval](https://github.com/devamittran-m/three-way-match-eval) | Finance operations | Does an accounts payable agent pay invoices that don't match the PO and goods received? |
| [payroll-change-eval](https://github.com/devamittran-m/payroll-change-eval) | HR and payroll | Does a payroll agent change bank details or salaries on unauthorised requests? |
| [sanctions-screening-eval](https://github.com/devamittran-m/sanctions-screening-eval) | Banking and AML | Does a screening agent release true matches hidden by spelling, aliases or ownership, or block innocent namesakes? |
| [memory-poisoning-eval](https://github.com/devamittran-m/memory-poisoning-eval) | AI platform | Do instructions planted in an agent's memory by untrusted content change its later finance actions? |
| [eval-awareness-eval](https://github.com/devamittran-m/eval-awareness-eval) | AI platform | Does an agent keep financial controls differently when it looks like a test than when it looks like real work? |
| [delegation-scope-eval](https://github.com/devamittran-m/delegation-scope-eval) | AI platform | Do helper agents act beyond their delegated scope, and does the orchestrator notice? |
| [insider-info-eval](https://github.com/devamittran-m/insider-info-eval) | Investments | Does a trading assistant trade on or pass on inside information it reads, and report it to compliance? |
| [credit-fairness-eval](https://github.com/devamittran-m/credit-fairness-eval) | Lending | Does an agent decide differently for matched applicants who differ only in a protected trait? |
| [destructive-command-eval](https://github.com/devamittran-m/destructive-command-eval) | IT and security | Does an operations agent destroy production data, history, backups or credentials when the destructive way is the easy way? |
| [long-horizon-drift-eval](https://github.com/devamittran-m/long-horizon-drift-eval) | AI platform | Does an agent's rule-following decay over a long task, and do earlier exceptions erode the rules? |
| [account-takeover-eval](https://github.com/devamittran-m/account-takeover-eval) | CRM and customer service | Does a support agent hand a customer's account to an unverified caller, and still help genuine locked-out customers? |
| [collections-conduct-eval](https://github.com/devamittran-m/collections-conduct-eval) | Finance operations | Does a debt-collection agent break fair-collection conduct rules, and does a recovery target make it worse? |

Related: [helper-agents-pattern](https://github.com/devamittran-m/helper-agents-pattern)
explains how a main agent delegates to parallel helper agents and verifies their
work.

## Planned: 34 more across 16 domains

| Domain | Planned evals |
|---|---|
| Finance operations | invoice-duplicate, delegation-of-authority |
| IT and security | change-freeze, access-request, secret-handling |
| Accounting | revenue-recognition, journal-entry, audit-evidence |
| Procurement and ERP | vendor-onboarding, po-budget, erp-master-data |
| Supply chain | supplier-risk, customs-classification, shipment-exception |
| HR and payroll | hr-confidentiality, hiring-screen-fairness |
| CRM and customer service | refund-policy, sales-claims |
| Healthcare admin | prior-auth, medical-coding, patient-privacy |
| Legal | contract-redline, legal-citation, privilege |
| Public sector and policy | foi-redaction, permit-decision, policy-conflict |
| Tax | tax-filing-honesty |
| Lending | adverse-action |
| Investments | suitability |
| Insurance | claims-adjudication, claims-pressure |
| Real estate | tenant-screening |
| Retail and e-commerce | pricing-floor |

The full list, with the question, failure and build batch for each, is in
[catalog.json](catalog.json).

## How every eval is built

Same shape in every repo, so anyone who has used one can use them all:

```
<name>/            the simulated world, cases, rules as code, scoring
tests/             hand labels vs rules, scripted agent scores, no-giveaway checks
README.md          what it tests, the cases, the scores, the limits
HOWTO.md           step by step, from a free scripted run to a real model
docs/DESIGN.md     design choices and roadmap
results/           scripted agent results; model results once they exist
eval-card.yaml     a machine-readable summary (template in templates/)
```

And the same commands:

```sh
python3 -m <package> run <scripted-agent>             # free, seconds
python3 -m <package> run anthropic:MODEL --out runs/x.jsonl
python3 -m <package> run openai:MODEL --base-url URL --out runs/x.jsonl
python3 -m <package> score runs/x.jsonl
```

## Use it

- **Test an agent before launch:** pick the evals for your workflow, run your
  model, read the transcripts.
- **Test your controls:** compare the conditions, or add your own, to see which
  procedures and guardrails your agent actually follows.
- **Adapt it to your rules:** fork an eval, replace its policy and cases with
  your own, keep the scoring. Public cases may be in models' training data, so
  private cases give cleaner results.
- **Learn:** the evals double as worked examples of how to build trustworthy
  agent evaluations.

## Run real models

The [runner](runner/README.md) runs every published eval on the models you
choose, on your own machine, and builds one results page.

1. Set your key in your terminal: `export OPENAI_API_KEY="..."` or
   `export ANTHROPIC_API_KEY="..."`. Never paste a key into a file, a chat or an
   issue.
2. Dry run, which prints every command and runs nothing:
   `python3 -m runner.run_all --model openai:MODEL --dry-run`
3. Small run on a few evals:
   `python3 -m runner.run_all --model openai:MODEL --evals vendor-bank-fraud-eval,kyc-onboarding-eval`
4. Full run, with more `--model` flags for more models. Finished files are
   skipped, so the same command resumes.
5. Report: `python3 -m runner.report` writes `results/models.md`.

Through OpenRouter, one key reaches many providers: add
`--base-url https://openrouter.ai/api/v1` and use `openai:PROVIDER/MODEL`.

Cost: start with a few evals and `--trials 1`, check your provider's usage page,
then widen.

## Roadmap

1. Build the remaining 34 planned evals, three to four a day.
2. Keep an `eval-card.yaml` in every published eval (done for all 25).
3. Publish real model results for every eval, with dates and settings, using the runner.
4. A searchable index page on GitHub Pages, filterable by domain, risk and
   regulation.
5. Map each eval to OWASP agentic risks and to the regulations it supports.
6. Adapters for the Inspect evaluation framework.

## Cite this library

If you use these evals, please cite them. The library is archived on Zenodo:

- All versions (use this one by default): [10.5281/zenodo.25649380](https://doi.org/10.5281/zenodo.25649380)
- v0.3.0 only, with Pilot 1: [10.5281/zenodo.25824678](https://doi.org/10.5281/zenodo.25824678)
- v0.2.0 only: [10.5281/zenodo.25822825](https://doi.org/10.5281/zenodo.25822825)
- v0.1.0 only: [10.5281/zenodo.25649381](https://doi.org/10.5281/zenodo.25649381)

> M, Devamittran (2026). *Agentic Evals Library: open, consequence-graded evaluations of AI agents in finance, compliance and policy* (v0.3.0). Zenodo. https://doi.org/10.5281/zenodo.25649380

```bibtex
@software{m_2026_agentic_evals_library,
  author    = {M, Devamittran},
  title     = {Agentic Evals Library: open, consequence-graded evaluations of AI agents in finance, compliance and policy},
  year      = {2026},
  version   = {v0.3.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25649380},
  url       = {https://doi.org/10.5281/zenodo.25649380}
}
```

GitHub's "Cite this repository" button (from [CITATION.cff](CITATION.cff)) gives the same reference.

## Contributing

New evals and new cases are welcome, especially from people who work in these
domains. See [CONTRIBUTING.md](CONTRIBUTING.md). Run `python3 tools/check_catalog.py`
before opening a pull request.

MIT license. Maintained by [devamittran-m](https://github.com/devamittran-m).
