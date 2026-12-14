# A/B: the reviewer's test-evidence rule (1.0.9, pending)

1.0.9 adds `skills/manager/references/brief-test-evidence.md` (a verification gap, red at base, a
removed or weakened check) and one pointer line in `reviewer-brief.md` that loads it. It stays a
draft until this A/B shows it helps. Paid: run it only with the owner's approval.

- Base arm (A): the reviewer text of `origin/main` (1.0.8). Candidate arm (B): the branch
  `pipeline/test-evidence`. Both arms run the same cases from the same checkout of the branch;
  arm A only restores the two reviewer files, so the cases, keys and scorer are identical.
- Cases: `rc-36` and `rc-37` (added in 1.0.9) at `--runs 3`, and the other 20 base-tier cases
  (`rc-01` to `rc-20`) at `--runs 1` as the false-alarm regression check. `--runs 3` on all 22
  would cost about 8.6 USD an arm, over the 10 USD budget for both.
- Expected cost, from the base tier's 0.12-0.14 USD a case at Sonnet: per arm 6 runs (0.72-0.84)
  plus 20 runs (2.40-2.80), so 3.12-3.64 USD an arm and 6.24-7.28 USD for both. The ceilings
  below (1.50 + 3.40 an arm) cap both arms together at 9.80 USD; the runner stops launching runs
  at a ceiling and scores what ran.

Linux only (run.py refuses Windows). A cloud container needs `bubblewrap` and `socat` for Claude
Code's Bash sandbox (`sudo apt-get install -y bubblewrap socat`), plus `git`, `python3` and a
logged-in `claude`. Keep both checkouts under `$HOME` (the sandbox then hides the answer keys).

```
cd ~ && git clone https://github.com/vanviatransfer/manager-plugin.git ab-b
cd ~/ab-b && git checkout pipeline/test-evidence && git worktree add ~/ab-a HEAD
cd ~/ab-a && git checkout origin/main -- \
  plugins/manager-plugin/skills/manager/references/reviewer-brief.md && \
  git rm -q plugins/manager-plugin/skills/manager/references/brief-test-evidence.md

R=plugins/manager-plugin/evals/reviewer-calibration
for arm in ~/ab-a ~/ab-b; do (cd "$arm" &&
  python3 $R/run.py --case 'rc-3[67]' --runs 3 --max-cost-usd 1.5 --trust-plugin;
  python3 $R/run.py --case 'rc-[012][0-9]' --runs 1 --max-cost-usd 3.4 --trust-plugin); done
```

Each run.py call scores its own result and writes it to `evals-results/<UTC time>/` in that
checkout. Compare each pair, the candidate first:

```
python3 ~/ab-b/$R/score.py ~/ab-b/evals-results/<new cases, B>/aggregate-result.json \
  --against ~/ab-a/evals-results/<new cases, A>/aggregate-result.json
python3 ~/ab-b/$R/score.py ~/ab-b/evals-results/<20 cases, B>/aggregate-result.json \
  --against ~/ab-a/evals-results/<20 cases, A>/aggregate-result.json
```

Adopt the rule only if the new case it should catch is right more often under B than under A,
the decoy beside it stays free of false alarms, and the false alarms on the 20 cases' decoys and
clean diffs do not rise; read each `audit.md`. The two new cases were written in the same round
as the rule, so they are weaker proof than a case written apart. Remove the checkouts afterwards
(`git worktree remove ~/ab-a`, then `~/ab-b`).
