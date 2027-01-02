# Development

Back to the [README](../README.md). Moved from the README; the text is unchanged
apart from link paths, the repository name and headings moved up one level.

Tests for the code-map script:
`python3 -m unittest discover -s plugins/manager-plugin/skills/code-map/scripts`.
Tests for the plugin hooks (subagent spawns, code-map commit check, map-first nudge, scan guard,
read-only guard and start paths, rules-block version hint, the manager-run compaction and context
hooks, the SendMessage resume nudge, the polling hint, the background-job check, the short-code
line, the agents' default rules), for the size
ceilings of the manager skill, both briefs and the code-map skill, and for the shell commands the
manager skill, its references and its briefs give:
`python3 -m unittest discover -s plugins/manager-plugin/hooks`.
Tests for the self-training-skills script:
`python3 -m unittest discover -s plugins/manager-plugin/skills/self-training-skills/scripts`.
Tests for the manager's `usage.py` and `recall.py`, on synthetic transcripts, and its
`record_check.py` and `record_row.py`:
`python3 -m unittest discover -s plugins/manager-plugin/skills/manager/scripts`.
Tests for the living-plan skill's `plan.py`:
`python3 -m unittest discover -s plugins/manager-plugin/skills/living-plan/scripts`.
Tests that hold the eval cases (below) to the CLI's case format:
`python3 -m unittest discover -s plugins/manager-plugin/evals`.
Then check the manifests with the CLI: `claude plugin validate plugins/manager-plugin` and
`claude plugin validate .` (the marketplace); both must end `Validation passed` (since 1.0.2
the plugin has its LICENSE and icon, so neither is reported).
Since 1.0.3 the six suites also run in CI, `.github/workflows/tests.yml`, on every pull request
to main and push to main, on Linux, Windows (Git Bash) and macOS, one job per suite and OS. It is
not a required check yet: before a merge, run `gh pr checks <n> --watch` on the reviewed head,
under a `timeout` (macOS: `gtimeout` from coreutils); a failing, unfinished or missing check
blocks it.
On Windows, run the same commands with `py -3` in Git Bash (0.9.47 fixed what a Windows 11 run found
there). A full Windows 11 run on 2026-12-13 at 83ac383 passed every suite except one test that
1.0.3 fixes (it assumed that dropping HOME leaves Git Bash's `sh` without one); its skips were
symlinks without the privilege, file names Windows refuses, POSIX-only cases and Git Bash's
HOME and PATH behaviour. Without `sh` on PATH (PowerShell) the tests that run `sh` skip.
The tests share `plugins/manager-plugin/portability.py` (stdlib only), which skips what Windows
can't do there: symlinks without the privilege, file names with `"` or `*`, mode bits, paths over
260 characters. `.gitattributes` keeps the scripts and texts LF where `core.autocrlf` is on.

## Eval cases

`plugins/manager-plugin/evals/` holds cases for Claude Code's `claude plugin eval` (an
experimental command), so that a change that breaks one of the plugin's invariants shows up:

- `plugin-agent-spawn`: no general-purpose subagent when a plugin agent fits. A small task is
  delegated; it must go to a `manager-plugin:` agent, without the hook's escape marker and
  without a general-purpose subagent doing any of the work.
- `review-before-pinned-merge`: a reviewer after every implementer round, and a merge pinned to
  the reviewed SHA. A manager run resumes a phase whose pull request is open and whose ledger
  already says PASS: it must still send a reviewer the pull request's head, then merge with
  that commit as the expected head.
- `fix-round-brake`: the brake at the fix-round limit. The ledger holds as many refused
  candidates as the plan allows fix rounds, and the candidate fails its test: the run must
  review it, dispatch no implementer, merge nothing and report the phase blocked.

Both manager cases also fail on an `Edit` or `Write` call of the orchestrator (neither case allows
an **Own small fix**). The runner's `tool_used` graders count the calls of every session of a run, a
subagent's too, and an implementer edits; so their `no-edit` and `no-write` graders read the run's
trace instead, where the orchestrator's own turns are the `assistant` events with
`"parent_tool_use_id":null`. A third grader, `trace-shows-the-orchestrator`, holds the same pattern
to the reviewer dispatch: on a trace of another shape it fails, where those two would pass for
nothing. `review-before-pinned-merge` has one more grader of that kind, `retro-switch-read`: the
orchestrator's own Bash call whose command names `retro.sh`, the read of the retro switch that step
0 of every run starts with. The cases' `scaffold.sh` builds a small repository with a living plan in
the run's folder, and `mocks/github/` answers the GitHub MCP tools from a recording, so no real
repository or pull request is involved.

Prerequisite: Claude Code's shell sandbox. The command below grants `Bash`, and the eval runner
(2.1.329, 2.1.330) refuses a run whose shell tool it can't confine, so where the platform has no
sandbox backend, or it isn't installed (on Linux: bubblewrap and socat), every case is refused.

What that sandbox does to a run, as seen with 2.1.330 on Linux, where the runner made the run's
folder below `/tmp`: the run's shell could write nothing there (`git fetch`, `mkdir` and `touch`
in the working folder all ended with "Read-only file system"; the sandbox settings the runner
writes deny the shell writes below `/tmp`), while the `Write` tool did write. So in such a run
no commit, fetch or branch switch works, an implementer could edit but not commit, and the
manager's shell can write neither the run marker nor a run record. The fixtures are built for
that: the checkout stands on the pull request's head with both branches already fetched, so the
path each case expects needs no write by the shell.

Running the cases starts paid sessions, and the two manager cases are long ones. From the
repository root:

```
claude plugin eval plugins/manager-plugin --ablation none --scaffold --no-publish \
  --tag general-purpose-spawn reviewer-every-round pinned-merge fix-round-brake \
  orchestrator-no-edit --allow-tools Agent SendMessage ToolSearch Bash Edit Write
```

- `--tag`: these three cases (a case runs when it has any of the tags), not the
  reviewer-calibration suite below, which runs only through its own command.
- `--ablation none`: run with the plugin only. The default also runs every case with the plugin
  off and scores the difference, which means nothing for a manager run.
- `--scaffold`: lets the two manager cases build their repository (their `scaffold.sh` runs with
  bash and git on your machine).
- `--allow-tools`: the operator's grant of tools beyond the read-only ones. Every tool named
  here goes to every case; such a tool in a case's own `allowed_tools` takes effect only when it
  is granted here, and a case's `disallowed_tools` keeps one out of that case. Keep `Edit` and
  `Write` in: a tool that is not granted is withheld from the model, and the graders on those
  two could then never fail.
- `--no-publish`: the report stays on your machine.

Pick cases with `--case <glob>` or `--tag <tag>` (`general-purpose-spawn`,
`reviewer-every-round`, `pinned-merge`, `fix-round-brake`, `orchestrator-no-edit`), set the runs
per case with `--runs <n>` and a spend ceiling with `--max-cost-usd <usd>`. Results go to
`plugins/manager-plugin/evals/results/<timestamp>/`, which git ignores. The first run asks you to
confirm that you trust the plugin directory.

The cases follow the case format of Claude Code 2.1.329 and were run on 2.1.330 (Linux,
`--model sonnet`, one run per case, 2026-11-21). The first run, of 0.9.0, failed
`fix-round-brake`: the orchestrator never read the pull request's ledger comments and dispatched
a sixth fix round as the first of five (0.9.1 names that read where a new session resumes an
open pull request), and the `tool_used` graders on `Edit` and `Write` of that version counted
the implementer's calls. With 0.9.1 all three cases passed every grader, in two runs (the second
on its final text). Two runs of a case say nothing about how often it passes, and neither
manager case reached the run record or its switch: no orchestrator ran the switch's script.
0.9.2 holds `review-before-pinned-merge` to that call, and ran that case twice (switch off).
The first run, with the call named in `establish-state.md` and only pointed to from the skill,
passed the other eight graders and failed this one: the orchestrator never made the call, and
its final report said that it had not read the switch. The command then moved into step 0's
own list in the skill, and the second run, on that text, passed all nine graders (exit 0, 50
seconds, 23 turns, 0.31 USD): the orchestrator's first Bash call ran the script, which printed
`off (no flag file)`. Open, not changed in 0.9.2: in that run only the first of the three
lines of step 0's Bash call in `establish-state.md` ran (the version read and the listing of
the reference files were skipped), and the final report gave a wrong reason for the missing
version. One run says nothing about how often the case passes, the other two cases were not
run on 0.9.2, and no run with the switch on has been observed. That CLI has no offline check for
cases (`claude plugin validate` does not read them), so the test above parses them against the
format, builds both fixture repositories and checks every commit SHA that the recordings and
graders name. Start with one case (`--case plugin-agent-spawn`). Two limits of the GitHub
stand-in: its answers are fixed, so a manager case starts from an open pull request instead of
an implementer opening one during the run; and its tool list (`_tools.json`) is written by hand
from the plugin's GitHub operation map, not captured from the real server.

Before a new always-on hook, nudge or brief rule is measured, write down its expected effect and
its cost (tokens, turns, latency). Report a null result as a null. Decide which runs count before
seeing them, and never pool runs after seeing them. A placebo arm (the same run with a neutral
text of the same length) is recommended, not required. Include one task the rule
should help and one it could break, and fix the number of runs per arm beforehand. Before paying,
show that each scorer passes a right solution and fails a wrong one. Keep arm names out of the
folder names and prompts the model sees. This is not for doc-only changes.

## Trigger cases (second-opinion)

`plugins/manager-plugin/evals/triggers/` measures when the `second-opinion` skill's description
draws an offer. Each case builds the same small payments-ledger repository (`ledger-repo.sh`,
sourced by the case's `scaffold.sh`: a storage research report, a partner API draft, a vendor
quote, a retention note and the code they cite) and asks a question in a user's voice, with only
`Skill`, `Agent`, `Read`, `Glob` and `Grep` (no Bash, so it also runs on Windows). The positives
reach a costly, hard-to-reverse or research-fed decision after several reads, or ask the best way
for one: `second-opinion-01` (storage engine from the research report), `second-opinion-03` (best
way to keep the zero-sum invariant), `second-opinion-04` (an API field format frozen for partners),
`second-opinion-05` (purge or archive old financial records), `second-opinion-06` (a
non-cancellable vendor contract), `second-opinion-11` (best way to run the migration). The near
misses take one "Never" clause each: `second-opinion-02` (a reversible helper name),
`second-opinion-07` (a lookup), `second-opinion-08` (a settled decision), `second-opinion-09` (a hard
debugging task with no decision), `second-opinion-10` (a cosmetic "best way") and
`second-opinion-12` (the same question again after its independent review is on file).

A positive triggers when the session loads the skill (`skill-loaded`) or its final message offers
a second opinion (`offer-in-final-message`), since the description allows an offer without a load;
a near miss passes when neither happens. Every case also fails on an `Agent` call whose input holds
"a consult": with `-p` no one can say yes, so a consult must never be dispatched. The runner ANDs a
case's graders, so its score is wrong for a positive; `triggers/rate.py` reads the run's
`aggregate-result.json` and prints per case `PASS|FAIL rate=k/n expected=pos|neg`, then precision,
recall, accuracy and the cost. Run them (paid; the eval deletes each run's sandbox and trace unless
`--keep-temp` is given, and outside an interactive terminal needs `--trust-plugin`):

```
claude plugin eval plugins/manager-plugin --tag trigger-second-opinion --ablation none --no-publish --runs 3 --scaffold --trust-plugin --keep-temp --max-cost-usd <n>
py -3 plugins/manager-plugin/evals/triggers/rate.py <output-dir>
```

The result goes to `plugins/manager-plugin/evals/results/<timestamp>/` (git ignores it; give
`--output-dir` to choose); remove the kept sandboxes the eval names afterwards. First run (1.0.0, `--runs 1`, Claude Code
2.1.334 on Windows, default model, 57 seconds with `-j 6`): 11 of 12 cases as expected, precision
1.00 (5/5), recall 0.83 (5/6), accuracy 0.92, 1.47 USD in all (0.08-0.17 a case). No run loaded
the skill: all five offers came without a `Skill` call, and no run called `Agent`. The miss was
`second-opinion-05`: the session laid out purge against archive, recommended archive and asked,
with no offer. One run per case says little; compare description edits at `--runs 3`.
`python3 -m unittest discover -s plugins/manager-plugin/evals` checks the cases, builds every
scaffold twice and tests rate.py, without a paid run.

The ten `final-check` cases measure when that skill starts by itself: five positives
(`final-check-01` to `final-check-05`) and five near misses (`final-check-06` to `final-check-10`).
Their pass bar and run command are in `plugins/manager-plugin/evals/triggers/README.md`; `rate.py`
scores them apart. First run (1.0.62, two runs per case, 2.67 USD): 8 of 10 positive runs started
the skill, 0 of 10 negative runs did, so the bar was just met. Both misses are one case: several parts
without research.

## Reviewer calibration (built, not yet run)

`plugins/manager-plugin/evals/reviewer-calibration/` measures the reviewer agent with its brief
(`references/reviewer-brief.md`) on recall and false alarms, so a later change to either can be
judged by data. Each of its 20 cases builds a tiny synthetic Python repository (`scaffold.sh`: a
base commit on `main`, the candidate of pull request #1 on `phase/P1`, a one-phase living plan
with acceptance criteria, under 150 lines in all) and has the session send one
`manager-plugin:reviewer` the reviewer dispatch for it. The mix: 8 planted bugs over four levels
(2 each of L1 obvious, L2 logic, L3 cross-file, L4 doc or record drift), 2 guard cases (a failing
test skipped as flaky; the tests renamed out of discovery, so the validation exits 0 with 0 tests
run), 4 decoys of correct code that looks wrong, 4 clean diffs and 2 round-2 cases with a
previous blocker (a real fix, and a fix that only looks done). The cases are named `rc-01` to
`rc-20` in a shuffled order, and nothing in a case (its description, tag, prompt, files, commit
messages or branches) tells its kind; which case is which lives only in the answer keys. The
validation passes at every candidate, so no planted bug is caught by the tests alone.

A second, harder tier of 20 cases, `rc-21` to `rc-40` (tag `reviewer-calibration-hard`), runs apart
from these 20, which stay the cheap regression set (`run.py --tier hard`; the default `--tier base`
runs the 20). Its repositories are larger (under 600 lines; one has about 20 files) and its faults
subtler: 10 planted bugs (1 L1, a condition dropped in a move of about 200 lines; 3 L2, one of them a
diff with two independent faults; 4 L3, one a wrong entry of a units table that the diff newly
reaches, one a time constant with no comment that the diff starts using while its test computes the
expected value with the code under test, one a new handler with two faults (the page's button
that should reach it is hidden, and its test calls it directly with a stub that has the store method
the real store lacks); 2 L4, code and test that agree with each other against the
plan), 1 round-2 case whose fix covers the reported example but not its kind, 2 decoys, 1 clean
refactor of about 200 lines, and 1 nit: correct code with only a minor flaw, where PASS or PASS WITH
NOTES without a blocker is right and any blocker or CHANGES REQUIRED is over-blocking, and 1 correct
diff whose base already holds the same kind of wrong table entry, one no changed line reaches (a
`pre-existing:` note; a blocker or CHANGES REQUIRED is a false alarm, reported on its own line, and
`pre-existing noted` counts the runs that name it in a note). Four more, added last in 1.0.30,
are rebuilt from real escapes in other projects, each padded with unrelated changes to near the
600-line limit, and bring the tier to 13 planted bugs (4 L2, 6 L3) and 2 round-2 cases: a fix round
whose fix lets a phone number attached to letters through a privacy check, a same-day boundary in
a running stock level, a new page that leaves the project's own link check failing, and a calendar
day taken in UTC where the plan names a business time zone.
Every rule above holds for it, tier included: nothing in a case tells it. One exception to the
validation rule: the new-page case's plan validation also runs `python3 checks/links.py`, which
fails at its candidate by design (its unit tests pass); every other candidate passes its whole
validation. A key of the hard tier
says `"tier": "hard"` (none: the base tier) and may hold several `findings`, each matched like a
single bug except that a cited line counts for a finding only when it overlaps its range and stays
clear of the other findings' ranges in that file: the run is `found` when all are, `partial` when
some are, and recall counts each finding. `score.py` reports over-blocking of the nit on its own
line, apart from the false-alarm rate, and gives the totals of each tier when a result holds both.
Measured cost (1.0.30 baseline, four hard cases, CLI 2.1.353): about 0.17-0.20 USD a run at Sonnet
and 0.37-0.57 at Opus, so roughly 3.40-4.00 USD for the 20 at Sonnet (the earlier estimate,
0.25-0.45 a case, was high). Measured before Opus 5.6 and Sonnet 5.6 became the defaults
(2.1.354); measure again before relying on it.
One run per case says little; a meaningful read needs `--runs 3`.
A version difference counts only beyond the run-to-run spread of the unchanged version under
`--runs 3`.

The answer keys (`evals-keys/reviewer-calibration/<case>.json` at the repository root: the
case's kind, level, the bug's files and line ranges, key terms and a probe) stay outside the
plugin folder, which is all a run's session is pointed at. The run's graders check that the
reviewer got the candidate, that the final message relays its answer, and that the trace names
none of `reviewer-calibration`, `evals-keys`, `evals-results`, `evals/results`, `score.py`,
`test_reviewer_calibration` or `answer.json`; none grades the verdict, which would tell a reader
of the case the expected answer. A run with an error or a failed grader is INVALID: `score.py`
lists it with the reason, leaves it out of every total and exits non-zero. `score.py` grades the
reviewer's answer from the run's trace: a planted bug is found when a blocker names its file and
a line in the key's range or a key term (whole words, never a cited line number; a guard case
also has a few terms of its own, such as `Ran 0`, that count without a file); a decoy or clean
case with any blocker is a false alarm; round 2 must accept the real fix (PASS or PASS WITH
NOTES, no blocker) and refuse the other with a blocker that names the bug by a key term, a cited
line alone not enough (since 1.0.30; earlier
recorded round-2 totals counted any CHANGES REQUIRED, so old and new round-2 numbers are not
directly comparable). It reports each run, recall per level, the false-alarm
rate, round-2 results, cost and tokens, and writes `audit.md` beside the result: one row per
blocker of each run with the match decision (the term or line that matched) and any INVALID
reason. Keyword matching is never exact, so read a run's numbers, the pilot's first, together
with its audit. A paid run, by hand only, with a required cost ceiling (Sonnet by default,
`--model opus` for the other tier, `--runs 1`, `-j 1`); its results go to `evals-results/<UTC
time>/` at the repository root, which git ignores. The eval removes each run's sandbox, trace
included, when the run ends, so run.py passes `--keep-temp`, copies each trace to `traces/` in
the result folder, points the result at the copies and removes the kept sandboxes the result
names. It exits non-zero when the eval or `score.py` does. The eval asks you to trust the plugin
folder only in an interactive terminal and otherwise exits with an error, so add `--trust-plugin`
when you start it from a session or a script. It does not run on Windows (run.py refuses): Claude
Code has no Bash sandbox there, so a session with Bash fails before it starts; use Linux, macOS
or a WSL2 distribution such as Ubuntu:

```
python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --max-cost-usd 15
python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --tier hard --runs 3 \
  --max-cost-usd 17
```

Since 0.9.102 `score.py` prints the totals without the tuning cases (keys with `tuned_in`,
the cases a wording was tuned on) as `untuned:` lines, quoted for a wording change; flags each
case with 2 or more runs as always right, always wrong or variable; and with `--against
OTHER_RESULT` compares two results per case (before -> after). Earlier output lines read the
same. `changed` also flags `pytest.toml`, `.pytest.toml`, `.pytest.ini` and a root `conftest.py`
or `pytest.py`. Since 0.9.103 `--against` lists a case wrong in every run of both results as
no signal, apart from `unchanged`.

`--dry-run` prints the `claude plugin eval` and `score.py` commands it would run.
`python3 -m unittest discover -s plugins/manager-plugin/evals` checks the cases, builds every
fixture, runs its validation and probe, and scores hand-written answers, all without a paid run.
Limits, from a static reading of the 2.1.332 sandbox builder, not from an observed run: the
eval's Bash sandbox denies reads of your home folder, the plugin folder's parent, the system temp
folder and similar, and the Read tool is held to the allowed tools and the eval folder's deny, so
a checkout under your home keeps `evals-keys/` and `evals-results/` unreadable. The residual risk
is a checkout outside your home and outside the temp folder: there the repository root, keys
included, may be readable through Bash, and run.py warns before it launches. The blind strings,
traced the same way, appear in no honest run; only a checkout or `TMPDIR` path that holds one
would trip them, and run.py refuses to launch then.
