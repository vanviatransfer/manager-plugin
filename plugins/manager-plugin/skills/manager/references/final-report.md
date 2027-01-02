# Final report

Read by the manager skill when no ready phase is left or the owner ends the run, before the final
report (**Stop conditions**).

Light-checked changes with no full review after them → first the run-end audit
(`references/review-round.md`, **Run-end audit**); a real defect it finds becomes a fix phase, so
the run goes on (review-round.md **Fix phase**). A fix phase the run cannot reach is named to the
owner as an open fix phase; an audit whose validation is `not run` is reported so, never as clean.
An audit that ends **no review** twice is reported so too, never as clean. A light range still
open with no review after it (no audit ran, e.g. the owner ended the run) is named in the final
report: `<base>..<end> (PRs #a, #b)`, not yet reviewed. So is the range of an audit whose
validation stayed `not run`: still open, not reviewed (review-round.md **Unrun audit**).

Plan records still unpersisted (an owner's answer, a status correction) → first
`references/owner-decisions.md`, **Plan records**: the end-of-run bookkeeping PR. An
open plan PR, or a specification file that waits without one, lands now too (`plan-only-pr.md`), and
so does the next one, until nothing waits. A ready row in a landed one → no report: back to
**Phases and scheduling**. Two exceptions: the owner ended the run → start and land nothing more
unless their words ask for it; a plan PR blocks → open no next one. Either way the waiting files
stay, and the report names what waits in them.

After the plan records step, landed or not: a clean shared checkout not at
`origin/<default>` → `git switch --no-overwrite-ignore --detach origin/<default>`, if the project
rules allow switching it. Rules that forbid moving the shared checkout, or git refuses → skip it,
say so in the final report and name the end-of-run steps that skipped with it (the self-training
grep, `due` and `check`, which need `HEAD` at `origin/<default>`).

**Final check.** The plan is complete (every phase `done`, or dropped by a Decided entry), it has
two or more phases, and a phase PR landed in this run → one critic, once per run, after the steps
above. The owner ended the run → start no critic and no fix phase from one, and wait for none (`no
final check: the owner ended the run`). Not when the owner, or a `CLAUDE.md` or `AGENTS.md` in
force, says no (e.g. `- Manager runs: no final check`). Follow steps 1-3 of
`${CLAUDE_SKILL_DIR}/../final-check/SKILL.md`, no trial, with the strategy's reviewer model and
effort and the **Ignored-data guard**. Request file: the owner's messages of this run that state or
change the work, then the plan's Goal, Done means, Scope, Binding decisions, Invariants and Decided,
copied from `origin/<default>`. Result: the repository at that SHA. Reports: research reports only.
Do not open: PR comments, review files, implementer reports.

Save the critic's answer at once to the file the notes line names; add under each item what became
of it, and why. Check each open item yourself with a targeted read. It becomes a fix phase without
asking (review-round.md **Fix phase**) only when all hold: it quotes a line of Done means, Scope's
`In`, a binding decision, an invariant or a Decided answer; your read confirms that the landed
result lacks or contradicts it at a named place; no Decided entry dropped it; and the fix needs no
owner decision (a choice the plan leaves open, anything hard to reverse, spend). The phase is no
wider than that gap; gaps of one kind share one phase. Every other confirmed item (one resting on
the Goal alone included) goes into the report; one that needs the owner also into the decision
batch. An item your read refutes: one line in the report, with the reason.

Stop rule: after those fix phases, start this file again from the top, without a second final check.
What a fix phase changed has its own review only; the report says so. Notes line: `Run <id>: final
check, answer <path beside the brief>: dispatched | done — Open <n>; fix phases <ids | none>;
reported <titles | none> | failed: <reason>`. Any such line → never dispatch again in this run;
`dispatched`, the critic no longer running, and no answer in hand or in that file → `failed: result
lost`. `done` and that file gone (a handover) → report from the line, and say so.

Improvement pass on → read `references/improvement-pass.md` and run the pass before
writing the report, after the run-end audit, any fix phase it creates and the plan records PR.
The owner ended the run → no pass.

Before the final report, read the Risks or Deviations section of a phase's report file only when
its short return's line of that name is not `none` (the working-notes line step 2 keeps).

Retro switch `on` and a run record written: first reconcile it with the review ledger, before
the last `summary:` line: for every phase PR this run landed or blocked (its ledger comments), run
`scripts/record_row.py` as at its outcome (`references/run-record.md`); it skips a phase and
outcome already recorded, leaves out the run-end audit's ledger line, and appends a missing row
(one with CHANGES REQUIRED with `--blockers`: its blockers' classes from the ledger or review
files, else `unclassified`, so it is never refused).
A split record (`establish-state.md`): name both paths in the report; reconcile and check the new
file only for the phases whose ledger comments carry the new id, with only those comments as
`--ledger`. Then, after its last `summary:` line, run `<python>
"${CLAUDE_SKILL_DIR}/scripts/record_check.py" <record> --usage <file> --ledger <file>` (`--usage`:
`usage.py`'s output for this run's agents, `orchestrator --since <the **Run marker** file>` among
them; `--ledger`: this run's PR comment bodies from the
GitHub backend; both files outside every repository; add `--no-marker` only when this run wrote
no **Run marker** file, so no `orchestrator` line is due; `--owner-light <a>,<b>`: the phases an
owner's `Light checks:` line covers). It prints one line per break of
`references/run-record.md`'s format (and ledger comments not in `review-ledger <run-id> round
<k>:` form), nothing when clean. It runs before the final report is written, and a finding
blocks the report until handled: fix each record line it names, through Bash, in this run's
record only (never an earlier run's), and run it once more. `open-light-range` (light-checked
or clean-integration rows at the record's end, and no run-end audit line naming their phases
with its validation run) → the run-end audit first (above); the range stays open
(the owner ended the run, the audit's validation stayed `not run`, or it ended **no review**
twice) → add `--open-range <base>..<end>` and name that range in the report as above.
`light-risk` (a light-checked phase whose risk is not `standard`, not under `--owner-light`)
→ keep the row; name the phase in the report under unresolved risks as a light-gate breach. A
ledger comment it names goes under unresolved risks (the brakes count those lines; post no
second copy), as does what still stays (no run marker: no `orchestrator` line).

Open the final report and the decision batch with four lines, in the owner's language: awaiting
you (the `D<n>` numbers, or none); goal (plan complete / N of M phases landed / blocked, with
**Stop conditions**' reason); how (one line); went wrong (what and why, or none). The went-wrong
line names every case of the paragraph at the top of this file: an open fix phase the run
cannot reach, an audit whose validation is `not run`, an audit that ended **no review** twice, a
light range still open and not yet reviewed; never "none" while any of those holds. Mid-run
messages keep their one short line. The full report follows unchanged.

Final report, compact: phases landed (PR, merged SHA; a batched PR names its merged phases, a
plan-only split its new phases; a landed phase whose Acceptance case is an action a person
performs gives that case as one line to try by hand, action → expected result, left out when no
landed phase has one); the acceptance cases not observed (an implementer's `Acceptance` line
`not observed`, a reviewer's `Not checked` person's action), each with its phase and why, left
out when none; phases blocked and why, and whether **Done means** needs each blocked
or deferred phase; the model strategy used and any model
concerns; the phases researched (`references/research-step.md`), if any; the plugin version (and
its change during the run, if any); in a cloud session (`CLAUDE_CODE_REMOTE_SESSION_ID` set),
that id, whatever the retro switch says; by the retro switch's line (step 0 item 1): `on` → the
run record path, or that no record was written and why; `off` → nothing about a record; a switch
never read in this run → say so;
the vault and code map (set up, set up now, or not and why); the self-training skills' `due` and
`check` lines (`references/self-training-due.md`); session-check
recommendations not already given at the gate; one line on repo-enabled plugins, MCP servers or
skills found in step 0 (names, "disable for this repo if unneeded") and any fallback dispatch
(`manager-plugin:fallback` or `general-purpose`); unresolved risks (including validation the
reviewer could not run, and each `not run (env)` test with its reason; a case already named
among the acceptance cases not observed is not listed again); decisions answered but
not yet persisted, if any; rows taken out of the plan PR without a yes;
the final check: its open items and what became of each, its `Can't tell`, or `no final check:
<reason>` (nothing when no check was due); non-blocking
notes carried forward; the default branch's final head SHA; with the improvement pass on, its
`İyileştirme önerileri` section or its one line; then the numbered batch of unresolved owner
decisions (each searched first: `references/owner-decisions.md`, **Already answered?**) (with any
dispatch held by `references/dispatch.md` **Dispatch fit check**, and every
`Assumed` working-notes line not yet answered, as `references/owner-decisions.md` **Owner
questions batched** says). Unless the owner asked for per-phase lines, the run sent at most one
short line per waiting turn before this report or the decision batch (SKILL.md **Talking to the
owner**), so the report accounts for every phase.

Ending a turn to wait for the owner (decision batch, final report), add one line: answering
after more than about 50 minutes → run `/compact` now, or answer in a new session.
