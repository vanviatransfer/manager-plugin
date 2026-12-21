---
name: project-audit
description: "Audit this project's rules and skills (measure, one second opinion, a numbered report)"
argument-hint: "[max-usd]"
disable-model-invocation: true
---

# Audit this project's rules and skills

Talk and report in the owner's language. This audits instructions, not code. This file holds only
the order, cost, consult and report location; the audit rules are in
`${CLAUDE_SKILL_DIR}/../self-training-skills/references/audit.md` (`audit.md` below), the consult
in `${CLAUDE_SKILL_DIR}/../second-opinion/SKILL.md`. Read both first.

The owner typed this command with: `$ARGUMENTS`

At most one question before the report: the cost, in step 0. A tool that fails, is missing or hits
the cap is reported as `not run` or `partial`, with the command to type; it never stops the audit.

## 0. Gate and cost

- `~/.claude/manager-runs/active/${CLAUDE_SESSION_ID}` exists (a manager run) → stop.
- Read the project's rules: `CLAUDE.md`, `AGENTS.md`, `.claude/rules/` and their `@path` imports.
- Fetch. Audited SHA = `origin/<default>`, or HEAD with no remote.
- Paths = the `CLAUDE.md`, `AGENTS.md` and `.claude/{rules,skills,agents,commands}` that exist,
  plus the files the rules files import with `@path` (inside the repository only); never
  `.claude/` whole. They differ from the SHA, untracked files included → stop and say which.
- A number typed with the command is the cap and the yes. Otherwise ask once: the characters to
  audit; the reference, one measurement and no prediction ($6.00 at list price for about 370,000
  characters, this plugin's own text on Opus 5.6); one consult and its resume, unmeasured; a
  proposed cap, which covers only the headless run of step 2; yes or no.
- No → skip step 2 and the consult; the free steps and the report still run.

## 1. Measure, free

- Per file: characters, always loaded or on call, last change.
- The previous audit is the newest report (step 6) with the same `Repo:`. Read the diff of the
  paths since its `Audited SHA:` for weakened rules.
- `<cmd> check <skill dir>` per marked skill and `<cmd> due <repo root>`. `<cmd>` is `<python>
  "${CLAUDE_SKILL_DIR}/../self-training-skills/scripts/skilltrain.py"`, `<python>` the first of
  `python3`, `python` and `py -3` that is 3.8 or later.
- `MSYS_NO_PATHCONV=1 claude -p "/skill-doctor"`: a hint, never proof that a skill is unused.
- A path, flag, default or tool name that a rule or skill states and the repository contradicts is
  a finding, with both places as evidence.
- `audit.md` steps 1-4, without asking the owner to run prompt-audit; buckets and proposals wait
  for step 4 here.

## 2. Measure, paid

Run in the background with the Bash tool, output to a file, at most 1 hour (no `timeout`:
`gtimeout`, or stop the run yourself):

`MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/doctor prompt-audit <paths>" --output-format json
--max-budget-usd <cap> --disallowedTools "Edit,Write,NotebookEdit"`

HEAD and `git status` must match before and after; a difference is reported, not reverted.

## 3. Findings file

Outside the repository: numbered, evidence only, no buckets and no proposed fixes.

## 4. Sealed view

Only after every output is read: buckets, proposed fixes, reasons. Shared-rule and Adopt proposals
(`audit.md` steps 3 and 4) belong here; the findings file lists only the copies and the skills'
facts. The diff that prompt-audit proposes is input, never applied as given: check each change
against the repository's current files and decisions first.

## 5. Second opinion

Second-opinion's Procedure 1-4 without an offer: one consult for all findings. Question per
finding: fix now, later or drop; why; the smallest change. Scale the word limit to the count. No
proposed change → skip the consult and say so.

Pass no model or effort: the consult inherits the session's. A model the owner named goes to the
consult, and to step 2 as `--model`.

## 6. Report

1. One line per project skill, all of them: what it does, size, always loaded or on call, last
   change, uses and last use ("no records" where there are none, never "unused"), and its bucket
   (`audit.md` step 4) with the evidence. An unmarked skill gets a bucket only from other evidence
   (a duplicate, stale content), else unknown. Skills in one bucket with nothing to do may share a
   line that names them.
2. The findings as in `audit.md` step 5, in one numbering: proposed fixes; questions only the
   owner can answer; findings to leave alone. Against the previous audit: gone, still there, new.
3. Disagreements left after the consult, both sides; what did not run; the actual cost.
4. Last line: the owner can add "merge on PASS" to their choice of items.

Save it as `~/.claude/project-audits/<repo>/<date>-<sha7>.md` (taken → add `-2`), headed `Repo:`
(the remote URL without credentials, or the path) and `Audited SHA:`, raw outputs beside it. Cloud
session → attach it. End the turn.

## 7. Apply

Only the chosen items, as in `audit.md` step 6; read the Train steps it names now, their fix-round
limit included. After a merge, check that the merged tree equals the reviewed SHA's. Retro switch
on → the outcome line of second-opinion's step 5.

## Never

- Change anything, or train, rename or move a skill, before the owner picks that item.
- Delete a skill, or archive one except as `audit.md`'s **Retire**.
- Touch plugin-owned text or `~/.claude` settings.
- Call something unused without records, or remove a rule or skill only because "a good model would
  do this anyway".
- Run paid on/off comparisons, merge unasked, force-push, or require CI.
- Put the report or another project's name in the repository or a PR.
