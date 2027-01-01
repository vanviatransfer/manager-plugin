---
name: project-audit
description: "Audit this project's rules, skills and memory (measure, one second opinion, a numbered report)"
argument-hint: "[max-usd]"
disable-model-invocation: true
---

# Audit this project's rules, skills and memory

Talk and report in the owner's language. This audits instructions; code only in harness-audit.
The audit rules are in `${CLAUDE_SKILL_DIR}/../self-training-skills/references/audit.md`
(`audit.md` below), the consult in `${CLAUDE_SKILL_DIR}/../second-opinion/SKILL.md`. Read both first.

The owner typed this command with: `$ARGUMENTS`

At most one question before the report: the cost, in step 0. A tool that fails, is missing or hits
the cap is reported as `not run` or `partial`, with the command to type; it never stops the audit.

## 0. Gate and cost

- `~/.claude/manager-runs/active/${CLAUDE_SESSION_ID}` exists (a manager run) → stop.
- Read the project's rules: `CLAUDE.md`, `AGENTS.md`, `.claude/rules/` and their `@path` imports.
- Fetch. Audited SHA = `origin/<default>`, or HEAD with no remote.
- Paths = the rules files and imports in `audit.md`'s Scope (nested ones too, inside the repository
  only) and `.claude/{rules,skills,agents,commands}`, where they exist here or at the SHA; never
  `.claude/` whole.
- No path left → skip the check below, the `<paths>` run and the consult, and say so in the report;
  the cost question covers the other runs.
- Check them with `git diff --stat <SHA> -- <paths>` (committed differences too) and `git status
  --ignored -- <paths>`: git-ignored files are left out and named in the report as not audited (a
  folder that holds one is listed by its other entries); any other difference, untracked files
  included → stop and say which. Every path ignored → no path left, as above.
- Memory = the auto-memory directory that your own context names for this project. None named, no
  such local folder (memory can be kept in the Claude account) or empty → `memory: none`, no run.
  Never guess it from the repository's path; never another project's, nor `~/.claude/CLAUDE.md`.
- Harness: run `git grep -liE 'claude[^a-z]*[^a-z-]-(p|-print)|agent[-_]sdk|anthropic|openai|"hooks"'
  <SHA> -- ':!*.md'` at the repository's root and open the hits. The project's own hooks (the
  settings and the scripts they run) and code that runs agents are `<those paths>`; one that differs
  from the SHA here is left out and named. Note also whether its code calls the Claude API.
- A number typed with the command is the total cap of step 2 and the yes, never for harness-audit.
  Otherwise ask once: the characters to audit, memory apart; what was measured, no prediction (Opus
  5.6, list price: `<paths>` 4.23 to 6.00 USD for 285,000 to 457,000 characters, `/doctor` 1.15,
  `/skill-doctor` 0); memory, the consult and its resume, unmeasured; a proposed total cap, which a
  run can pass slightly and which leaves out the consult; yes or no.
- Only with `<those paths>` and Claude Code 2.1.335 or later, the same question has one more line:
  optional harness-audit of that code, its own cap outside the total (5.27 USD at list price, one
  measurement, no prediction), its own yes or no. A yes that does not name it is not its yes.
- No to the total → of step 2 only `/skill-doctor` (and harness-audit on its own yes), and no
  consult; the free steps and the report still run.

## 1. Measure, free

- Per file: characters, always loaded or on call, last change.
- The previous audit is the newest report (step 6) with the same `Repo:`. Read the diff of the
  paths since its `Audited SHA:` for weakened rules.
- `<cmd> check <skill dir>` per marked skill and `<cmd> due <repo root>`. `<cmd>` is `<python>
  "${CLAUDE_SKILL_DIR}/../self-training-skills/scripts/skilltrain.py"`, `<python>` the first of
  `python3`, `python` and `py -3` that is 3.8 or later.
- Behind the plugin: run `<map cmd> detect`, `<map cmd> check --quiet` if the map file it names
  exists, `<map cmd> rules-hint --check`, `<map cmd> skills` and `<cmd> rules-hint <repo root>
  --check`. `<map cmd>` is `<python> "${CLAUDE_SKILL_DIR}/../code-map/scripts/codemap.py"`. Old or
  stale → a finding whose fix is the command that updates it, or the hand fix its line names;
  `not checked` → one fixed by hand; a link out of the repository: only named. A rules file linked
  inside it is normal: one item, set up by hand in its target. Not set up → an optional item
  (skill line: only with marked skills).
- A path, flag, default or tool name that a rule or skill states and the repository contradicts is
  a finding, with both places as evidence.
- `audit.md` steps 1-4, without asking the owner to run prompt-audit; buckets and proposals wait
  for step 4 here.

## 2. Measure, paid

In the background with the Bash tool, one after the other, each output to its own file. No
`timeout` → `gtimeout`, or stop the run yourself at that limit.

```
MSYS_NO_PATHCONV=1 timeout 600 claude -p "/skill-doctor" --max-budget-usd 0.50 --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/doctor prompt-audit <paths>" --max-budget-usd <cap> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/doctor prompt-audit <memory>" --add-dir "<memory>" --permission-mode dontAsk --max-budget-usd <left> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 1800 claude -p "/doctor" --permission-mode dontAsk --max-budget-usd <left> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/claude-api harness-audit <those paths>" --permission-mode dontAsk --max-budget-usd <harness cap> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
```

`<memory>` is absolute, on Windows `C:/...`. `<cap>` and `<left>` = the total cap minus every
`total_cost_usd` so far (a run without one: minus its whole budget); `<left>` under 2 USD → `not
run`. The last line only on harness-audit's own yes; its cost counts only against `<harness cap>`.
Cloud session → no plain `/doctor`.

A non-zero exit or `is_error: true`, even with `subtype: success` → `not run` with its message; a
login error ends step 2: the owner runs `claude auth login`.
Each answer is every `earlier_results` entry in order (Claude Code 2.1.353 or later; absent when
there is none), then `result`. A `result` that is only a follow-up, with no earlier answer:
`partial`. Denied calls that cost a check, or an answer that is only a question: `partial` too.
Answer none of their questions. `/skill-doctor` is a hint, never proof that a skill is unused.
HEAD and `git status` must match before and after; so must checksums of the memory files and
`~/.claude/settings.json`. A difference is reported, not reverted.

## 3. Findings file

Outside the repository: numbered, evidence only, no buckets and no proposed fixes.
Memory and computer findings (step 6 says which) go to a separate file, never to the sealed view,
the consult, a PR or a commit. The consult gets this findings file, no raw output; memory quoted in
it is cut first.

## 4. Sealed view

Only after every output is read: buckets, proposed fixes, reasons. Shared-rule and Adopt proposals
(`audit.md` steps 3 and 4) belong here; the findings file lists only the copies and the skills'
facts. A diff that a run proposes is input, never applied as given: check each change against
the repository's current files and decisions first.

## 5. Second opinion

Second-opinion's Procedure 1-4 without an offer: one consult for all findings. Question per
finding: fix now, later or drop; why; the smallest change. Scale the word limit to the count. No
proposed change → skip the consult and say so.

Pass no model or effort: the consult inherits the session's. A model the owner named goes to the
consult (which then runs at that model's own effort, not the session's), and to prompt-audit as
`--model`.

## 6. Report

First line, in the chat and in the saved file: `Second opinion:` and how it came out, by this
report's item numbers (agreed, the consult's view taken, still disputed), or `partial` or `not run`
and why.

1. One line per project skill, all of them: what it does, size, always loaded or on call, last
   change, uses and last use ("no records" where there are none, never "unused"), and its bucket
   (`audit.md` step 4) with the evidence. An unmarked skill gets a bucket only from other evidence
   (a duplicate, stale content), else unknown. Skills in one bucket with nothing to do may share a
   line that names them.
2. The findings as in `audit.md` step 5, in one numbering: proposed fixes; questions only the
   owner can answer; findings to leave alone. Against the previous audit: gone, still there, new.
   Then, in the same numbering, a section each:
   - **Memory**: each finding checked against the repository and the note itself; names the note,
     quotes only what the choice needs. A note that contradicts a project rule is a question: which
     one is right?
   - **This computer** (from `/doctor` and `/skill-doctor`): at most one line each, with the command
     to type. Never applied here. `/doctor`'s proposals for the project's `CLAUDE.md` are ordinary
     findings, checked like prompt-audit's.
   - **Hooks and agent code** (from harness-audit): claims, each checked against the code first;
     consult and PR as for other repository findings.
3. Disagreements left after the consult, both sides; what did not run; the actual cost.
   No remote → applying items needs one, for the PR.
   Commands for the owner to type in the terminal or desktop app, not over Remote Control; never
   run them here:
   - The owner reports a behavior that began with a new model →
     `/claude-api update this project's prompts for <model id>. Only fix behavior that I confirm.`
   - `<those paths>` exist and harness-audit did not run → `/claude-api harness-audit <those paths>`
     (Claude Code 2.1.335 or later): it reports on that code and proposes a diff (cost: step 0). Its
     findings are claims to check.
   - The project's own code calls the Claude API → `/claude-api cost-optimize` (2.1.247 or later) or
     `/claude-api latency-optimize` (2.1.319 or later); cost unmeasured.
4. Last line: the owner can add "merge on PASS" to their choice of items.

Save it as `~/.claude/project-audits/<repo>/<date>-<sha7>.md` (taken → add `-2`): its
first line is followed by `Repo:` (the remote URL without credentials, or the path) and `Audited
SHA:`; raw outputs beside it. Cloud session → attach it. End the turn.

## 7. Apply

Only the chosen items, as in `audit.md` step 6; read the Train steps it names now, their fix-round
limit included. A harness item changes code: its review covers the code and the project's tests too.
After a merge, check that the merged tree equals the reviewed SHA's. Retro switch
on → the outcome line of second-opinion's step 5.

A chosen memory item: no PR. Copy the note and `MEMORY.md` beside the report, edit them in this
session, keep the index line in step, show the diff. Memory text never goes into a commit or PR; a
project rule the owner wants changed because of a note is its own item, worded without the note.

## Never

- Change anything, or train, rename or move a skill, before the owner picks that item.
- Delete a skill, or archive one except as `audit.md`'s **Retire**.
- Touch `~/.claude` settings, any memory the owner did not pick, or plugin-owned text except by
  running the plugin's `rules-hint`, or by hand in the repository where it refuses, for an item the
  owner chose.
- Call something unused without records, or remove a rule or skill only because "a good model would
  do this anyway".
- Run paid on/off comparisons, merge unasked, force-push, or require CI.
- Put the report or another project's name in the repository or a PR.
