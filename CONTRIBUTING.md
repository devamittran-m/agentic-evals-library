# Contributing

## Propose an eval

Open an issue with:

1. **The user story:** "As a [role], I want to know if an agent [does the risky
   thing], so that [the decision it informs]."
2. **The failure and the main metric,** and the opposite error you'll measure
   too.
3. **What you'll compare:** a wording, a procedure, a guardrail.
4. **Five example cases,** including at least one trap that needs checking and
   one decoy.

## Build an eval

Follow the shape of any published eval. Before it's listed, it must pass these
checks:

- [ ] Hand labels and rules-as-code agree on every case
- [ ] Scripted agents hit their expected scores, locked in by tests
- [ ] A test proves nothing the agent sees hints at the traps
- [ ] Both kinds of error are measured
- [ ] The README says plainly whether model results exist
- [ ] `eval-card.yaml` is filled in
- [ ] All personal data, companies and numbers are invented

## Add it to the library

Add an entry to `catalog.json`, link it in the README if it's published, and run:

```sh
python3 tools/check_catalog.py
```
