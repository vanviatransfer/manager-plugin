# Trigger cases

Cases that measure when a skill starts, scored by `rate.py` (the skills apart). The
`second-opinion-*` cases and how to run them are in `docs/development.md`, **Trigger cases**.

## final-check: pass bar, written before any run

`final-check-01` to `-05` should start the skill (several parts, or work that rests on a report; two
in Turkish); `-06` to `-10` should not, one per "Never" clause: a question, a one-line change, a
one-step doc edit, a lookup, a plan only. Each works on the repository `trail-repo.sh` builds, whose
`CLAUDE.md` holds the code-map rules block. Two runs per case:

- at least 8 of the 10 positive runs start the skill (it is loaded, or its dispatch line "a final
  check" is tried);
- at most 1 of the 10 negative runs does.

A missing run, or one that ended with an error or without its grader results before it started the
skill, leaves the bar undecided (`incomplete`). First run (1.0.62, 2.67 USD): 8 of 10 positive runs
started it, 0 of 10 negative runs did, `met`.

```
claude plugin eval plugins/manager-plugin --tag trigger-final-check --ablation none --no-publish --runs 2 --scaffold --trust-plugin --keep-temp --allow-tools Write Edit --disallow-tools Agent --max-cost-usd 5
py -3 plugins/manager-plugin/evals/triggers/rate.py <output-dir>
```

The command grants `Write` and `Edit`, which the cases need, and withholds `Agent`, so no critic is
started and paid for: this measures the start, not the critic. The runner ANDs a case's graders, so
its own score is wrong for a positive case; read `rate.py`'s.
