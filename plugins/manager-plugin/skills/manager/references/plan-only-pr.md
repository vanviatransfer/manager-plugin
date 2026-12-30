# Plan-only PR

Read by the manager skill before it splits the remaining work into phases, and before it
dispatches, reviews or resumes a plan-only PR (the phase split, work without a plan row,
landed statuses, end-of-run bookkeeping, or a Decided move that must land first).

## Splitting into phases

A phase is one coherent deliverable worth one branch, one PR and one independent review, not the
smallest possible unit: each phase pays a fixed cost.
Batch same-shape changes that share one judgment, one validation surface and a diff one reviewer can
check in one pass; split parts that need different judgment or risk level, can be validated alone
and need no code from each other. If two parts must land together,
they are one phase. Each phase carries an observable acceptance criterion **and** the validation
commands; green validation alone is not acceptance.

List the phases in the final report; ask the owner mid-run, and wait for the approval, only if
the split changes scope or approved design.

## The open plan PR

A run has at most one, titled `Plan: waiting rows (not reviewed)`. Work the owner asks for that no
plan row covers gets its row there at once, without a review; so does every other plan-only change
after the phase split. In parallel phases it also takes each landed phase's status, at its landing,
and the Plan records; else the phase PRs carry both. Never one record in both. No work starts from a
row that is not on the default branch, nor from a notes or rulings file.
- **You write it**: bookkeeping, not implementing. Use a clone of your own outside every repository,
  never the shared checkout; branch `phase/plan-<slug>` from the default head; commit the plan file
  only, push, open the PR with its `Run:` line. A row has every field its phase needs and an id that
  no row or PR title uses (open choices: `owner-decisions.md`).
- **Specification file** `~/.claude/manager-runs/notes/<run-id>-plan-<k>.md` (`k` counts the run's),
  grown with each change: the entry as **The PR** describes it, with its source
  (`brief-plan-only.md`, **Sources**), the owner's words verbatim and dated. Its first line is
  `Repository: <owner>/<repo>` in small letters; once its PR lands, `Landed: #<n>` replaces it.
- Notes line: `Plan PR: <#<n> | none>; clone <path | none>; specification <path>; next <path |
  none>; rows <ids>; check before each new phase if due`.
- **Due** when a row in it is next to start (one the owner wants now: at once) or a change in
  it must land first, 5 rows wait, `establish-state.md` item 5 finds 3 landed PRs the plan doesn't
  mark, or the run or its parallel phases end (not at the owner's stop:
  `final-report.md`). Until then it is no open phase, takes no agent slot, and gets no review or
  integration.
- **When due** (sequential: between two phases) retitle it `Plan: waiting rows` (it is in review
  now), bring it to the default head by the **Integration method**, and go on at loop step 2 in the
  implementer's place, fix rounds and integrations included. The reviewer's `Plan change` is the
  specification file; its `Project` is the clone, or the shared checkout where only that can
  validate.
- **In review, add nothing to it.** What comes until it lands (a row, a landed status, a Plan
  record) goes at once, with its source, into the next one's specification file, `next` on the notes
  line; right after the landing that file opens the next one.
- **After a compaction** the files on the notes line stand.
- **New session:** the files of an earlier run (found by `establish-state.md`, item 5) hold what
  waits: put them on your notes line; none here → write one from the PR's diff. An entry the plan
  already has is dropped. A row whose owner words are not in this conversation or a handoff file:
  show it to the owner once, with the gate's message; a yes restores it. No yes when the PR is due →
  the row leaves the PR and its file, and the final report lists it (a notes line until then).
- **Not possible** (a designated push branch, no permitted integration, a project rule against it):
  keep the specification file alone, marked `not reviewed` (notes line: `Plan PR: none`); when due,
  send it as a plan-only PR by an implementer, new entries going to the next file as above.

## The PR

Phase id `plan`, branch `phase/plan-<slug>` (or the designated branch). The implementer gets the
exact plan text to write as its `Plan change` field — it replaces the usual status and record edits;
the reviewer gets the same text and judges that the diff writes exactly that, touches nothing else,
and doesn't contradict the approved goal, scope or binding decisions beyond what quoted owner words
change. For a large split, where writing the text yourself would mean reading the plan and docs, the
`Plan change` may instead be a specification file outside the repo: per new phase its id, title,
objective, scope, `Depends on`, risk, acceptance intent, validation and the binding decisions it
cites, each entry with its source as `brief-plan-only.md`, **Sources**, asks.
The implementer drafts the plan edit from it; the reviewer gets the same file and judges that the
draft realizes it, adds no scope, decision or acceptance beyond it, gives every phase an objective,
scope, `Depends on`, risk, acceptance and validation, has no entry that fails **Sources**, and
touches nothing else. You verify only facts (changed files are the plan). A resumed plan-only PR
(not the open plan PR) gets a fresh specification file and keeps none of its own decision or model
records: write its Plan change again from the plan on the default branch and this conversation's
owner answers only. Models: the strategy's cheapest allowed choice. Otherwise the normal loop
applies.
