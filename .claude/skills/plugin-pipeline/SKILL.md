---
name: plugin-pipeline
description: Runs this repository's change loop (consult -> worker -> exact-SHA review -> merge ->
  audits) after a manager change idea, a retro or a research report. Use when the owner says
  "pipeline" or "pipeline'ı çalıştır". Not for use inside a manager run.
---

# Plugin pipeline

The recurring development loop of this repository. It refers to plugin files by path; read them
there instead of copying their text here.

## When, and when not

- Use it after a manager change idea from the owner, a `/manager-retro` output or a research
  report, when the owner asks for the pipeline.
- A `/manager-retro` proposal that had its second opinion and reconcile (manager-retro step 3) and
  that the owner chose skips Stages 1 and 2, a disputed one included; everything else goes through
  both. The `docs/TODO.md` entries that wait for a retro go through both after every retro, also
  when no proposal does; with none waiting, there is no consult for them.
- This is not a manager run. The "no extra advisors" rule of
  `plugins/manager-plugin/skills/manager/SKILL.md` (**Subagents**) applies to manager runs, not
  here: consults and audits are part of this loop.
- Talk to the owner in Turkish; write every file (briefs, notes, PR text, code) in English.

## Roles

- `manager-plugin:worker`: edits, commits, pushes and opens the PR.
- `manager-plugin:reviewer`: read-only; reviews at an exact SHA and runs the prompt-audit.
- `manager-plugin:researcher`: read-only research; answers every consult, checking external
  facts (Claude Code behaviour, docs, APIs) on the web.

Briefs are files outside the repo, passed by path. The orchestrator stays thin: agents return
verdict lines, the details stay in their files.

## Authority

- Owner decisions come only from the owner in this conversation (see **Ground rules**,
  **Authority** in `plugins/manager-plugin/skills/manager/SKILL.md`).
- A pre-authorised loop covers only the items (plus the items consults place under the batch rule
  below), version(s) and caps the owner named. Record the authorisation verbatim in private notes
  outside the repo (for example `~/.claude/manager-runs/notes/pipeline-<session id>.md`, never
  `<session id>.md`, a manager run's notes file), never in the repo. If the notes are lost, ask
  again.
- Always owner-gated: starting a pipeline and its scope (unless pre-authorised; `CLAUDE.md`
  pre-authorises Stages 1 and 2 of a new version); design changes a consult raises beyond the
  authorised scope; every paid eval and its cap; anything the owner reserved.
- Items a consult (after its reconcile) places in a release are built without a further owner gate
  within the authorised scope (the gates above still apply), in sequential releases of at most 3 new
  items each, highest value per cost first; each release goes through Stage 3 and Stage 5 on its
  own. Small repo-only documentation edits (README, `docs/`, `docs/TODO.md`, this skill except text
  that sets a rule (for example its Authority, Stage 3 to 5 and brake text)) ride along without
  counting toward the 3. A finding Stage 4 confirms counts toward the 3; if its release already
  holds 3 new items, it goes into the next release of the batch list (none left: stop and ask the
  owner before adding a release; an added release needs its own landing authorisation). Record the
  batch list (releases and their items) verbatim in the private notes and show it to the owner (a
  statement, no question) before the first build, and do both again whenever it changes. The
  releases in the recorded batch list the owner saw count as authorised versions within the owner's
  scope; a release the owner never saw does not. A landing authorisation the owner gave for the
  batch covers every release in the list it was given for, never one added later; without one, ask
  per release.

## Stage 1: Consult (independence first)

1. Save the original inputs outside the repo: retro or research outputs as produced, the owner's
   idea as stated. With a retro output, also the `docs/TODO.md` entries that wait for a retro.
   Never substitute the orchestrator's summary.
2. Before dispatch, write the orchestrator's own view to the private notes (the "sealed view"). It
   goes in a folder of its own, never one that holds the inputs, brief or answer; Stage 2 gives its
   path first.
3. Dispatch a fresh researcher with `consult-template.md` (next to this file): question, input
   paths, origin/main SHA, rules files. The template has no slot for the orchestrator's view.
4. Every consult ends with a mandatory `Strongest objection:` line ("none found" plus why, if
   none).

## Stage 2: Reconcile

- After the verdict, send the sealed view to the same researcher: compare, and change the verdict
  only with evidence. The orchestrator's view is weighed, not dropped.
- If that researcher cannot be resumed, give a fresh researcher the consult's output and the sealed
  view, under the same rule: change the verdict only with evidence.
- The reconcile's output goes to disk like the answer: a `Reconcile` section appended to the answer
  file, or its own file next to it.
- Material disagreement left: park it for the owner, or run one tie-break consult that gets only
  the disputed question and neither earlier opinion.

## Stage 3: Build

- One worker PR at a time, on the session's work branch. The brief states the hard rules:
  privacy, word ceilings, stdlib only, tests, validators.
- A plugin change bumps the plugin version once per PR (one PR open at a time, so versions do not
  conflict).
- A fresh reviewer per round, at the exact head SHA, never shown the worker's report, the PR
  description's claims or earlier reviews (as in step **3. Independent review** of
  `plugins/manager-plugin/skills/manager/SKILL.md`).
- Fix rounds go back to the same worker. Brakes: at most 3 fix rounds. After the 2nd failed fix
  round, or once two review rounds report blockers of one class, run
  `plugins/manager-plugin/skills/manager/references/approach-check.md` before the next fix round;
  the fix-round message asks the worker to fix the class, as `implementer-brief.md`'s **Fix round**
  does. The 3rd round is the last: blockers left after it, stop and report. The manager's
  same-blockers brake (**Brakes** in the manager SKILL.md) also applies as written there, but a
  brake that stops the release goes to **Stop and report**, with no **A braked phase** consult.

## Stage 4: New items

- A finding outside the consulted scope gets one fresh consult (Stage 1 rules). If the fresh consult
  confirms it, it joins the SAME release (or the next batch release if this one already holds 3
  new items), not the TODO list.
- Depth 1: findings of that consult are listed for the owner, not consulted again.

## Stage 5: Land

Only if authorised.

0. Confirm the PR head equals the reviewed `<head>`, then run `gh pr checks <n> --watch` (CI,
   `.github/workflows/tests.yml`; under `timeout 1800`, macOS: `gtimeout` from coreutils): a
   failing check, a check that never finishes, or no checks run for `<head>` blocks the merge
   like a failed test.
1. Squash merge pinned to the reviewed SHA:
   `gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f merge_method=squash -f sha=<head>`.
2. Verify `git diff --quiet <head> <merge-commit>`, where `<merge-commit>` is the `sha` the
   merge call returns (fetch it first).
3. Reset the work branch to origin/main and push it with `--force-with-lease`.

## Stage 6: Paid eval (optional)

- Only with the owner's cap, asked per run.
- Reviewer calibration: `plugins/manager-plugin/evals/reviewer-calibration/run.py`, before and
  after on the same cases, with `--max-cost-usd`, from a worktree under `$HOME`. In a cloud
  container it needs `bubblewrap` and `socat`.
- A paid eval that decides whether a skill earns its place also runs the plain request with the
  plugin off (`--ablation with-without`, never `none`), has its pass bar written before the run,
  and counts only with-plugin runs where the skill was invoked (report how many were not). A skill
  that does not win is a removal candidate for the owner; never apply this to safety rules, owner
  authority or the exact-SHA gate.
- Results go to a Stage 1 consult before any follow-up release.

## Stage 7: Audits

Triggers:
- a change to the manager SKILL.md, the agents, the hooks or a reviewer or implementer brief;
- about 300 or more changed prose lines since the last prompt-audit;
- before a series of releases is declared done.

Audits:
- `claude plugin details`, `/skill-doctor`, and `/doctor` (in Git Bash with `MSYS_NO_PATHCONV=1`,
  so `claude -p "/doctor"` is not rewritten into a path) on a `git archive` copy of the plugin
  loaded with `--plugin-dir`;
- beside `/doctor`, `/doctor prompt-audit <path>` on that copy's `skills/` and `agents/`:
  report-only; its findings go to Stage 1, never applied directly;
- a prompt-audit: a reviewer text audit of the plugin prose changed since the last-audit SHA
  (`git diff <sha>..`).
- The copy also holds this repository's `.claude/skills/`; the same prompt-audit command names it as
  one more path.
- The `claude -p` runs take the flags, time limits and result rules of step 2 in
  `plugins/manager-plugin/skills/project-audit/SKILL.md` (no edit tools, JSON output, `partial` or
  `not run`), without its cost question: at most 0.50 USD for `/skill-doctor`, 2 for `/doctor`, 10
  for prompt-audit. HEAD and `git status` of this checkout match before and after. Report the cost.
  Plain `/doctor`: 3600 seconds.
- The reviewer's text audit also looks for a rule the diff weakened, and for a path, command, flag,
  default or tool name that the text states and the repository contradicts.
- Before a series is declared done: that step 2's memory run on this project's auto memory (none →
  skip), at most 3 USD, with checksums of its files before and after. Its findings go to the owner
  only, in a file of their own: never to a consult, a PR or a commit. A note changes only when the
  owner picks it.
- Optional, before a series is declared done, when hooks or code that runs agents changed: ask the
  owner once about `/claude-api harness-audit <those paths>`, with its own cap and its own yes. Its
  findings are claims: check each against the code first.

Compare the findings with the previous audit's (gone, still there, new) and with the "Not taken"
lists and **Rejected** in `docs/TODO.md`: one already turned down needs new evidence. The rest,
memory apart, go to Stage 1. An audit that is `partial` or `not run` is reported as such, never as
clean.

## Records

- PR body: the consult verdict lines, the reviewed SHA, the last-audit SHA.
- Private notes (outside the repo): run state, sealed views, owner quotes, each audit's findings.
- Nothing private in the repo.

## Stop and report

Stop and report to the owner when:
- a cap or a brake trips;
- consults stay in material disagreement;
- the environment is still broken after one repair;
- owner approval is needed and was not pre-authorised.
