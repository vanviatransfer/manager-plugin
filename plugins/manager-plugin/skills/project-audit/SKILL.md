---
name: project-audit
description: "Audit this project's rules, skills and memory, then fix what a second opinion agrees on (a reviewed PR; memory after a copy)"
argument-hint: "[max-usd] [report only] [merge on PASS]"
disable-model-invocation: true
---

# Audit this project's rules, skills and memory

Talk and report in the owner's language. This audits instructions; code only in harness-audit.
The audit rules are in `${CLAUDE_SKILL_DIR}/../self-training-skills/references/audit.md`
(`audit.md` below), the consult in `${CLAUDE_SKILL_DIR}/../second-opinion/SKILL.md`. Read both first.

The owner typed this command with: `$ARGUMENTS`

At most one question before the report, in step 0: the cost, or with a typed number harness-audit. A
tool that fails, is missing or hits the cap is reported as `not run` or `partial`, with the command
to type; it never stops the audit.

## 0. Gate and cost

- `~/.claude/manager-runs/active/${CLAUDE_SESSION_ID}` exists (a manager run) → stop.
- Read the project's rules: `CLAUDE.md`, `AGENTS.md`, `.claude/rules/` and their `@path` imports.
- Fetch. Audited SHA = `origin/<default>`, or HEAD with no remote.
- Paths = the rules files and imports in `audit.md`'s Scope (nested ones too, inside the repository
  only) and `.claude/{rules,skills,agents,commands}`, where they exist here or at the SHA; never
  `.claude/` whole.
- No path left → skip the check below and the `<paths>` run, and the consult unless harness-audit
  has findings.
- Check them with `git diff --stat <SHA> -- <paths>` (committed differences too) and `git status
  --ignored -- <paths>`: git-ignored files are left out and named in the report as not audited (a
  folder that holds one is listed by its other entries); any other difference, untracked files
  included → stop and say which. Every path ignored → no path left.
- Memory = the auto-memory directory that your own context names for this project. None named, no
  such local folder (memory can be in the Claude account) or empty → `memory: none`, no run.
  Never guess it from the repository's path; never another project's, nor `~/.claude/CLAUDE.md`.
- Harness: `git grep -liE
  'claude(\.exe|\.cmd)?( ?[!-(][^;&|]*[!-(])?[^a-z0-9;&|/-]+(-[^;&|]*[^a-z0-9;&|/-])?-(p|-print)|agent[-_]sdk|anthropic|openai|"hooks"'
  <SHA> -- ':!*.md'` at the repository's root; open the hits. It finds only common one-line
  calls; it misses, for example, one split over lines, a binary in a variable, or an unquoted
  variable, `;`, `&` or `|` in the prompt before the flag. So always add what you know from the
  project's rules and its scripts. The project's own hooks (the settings and the scripts they run)
  and code that runs agents are `<those paths>`; one that differs from the SHA here is left out and
  named. Note whether its code calls the Claude API.
- `claude auth status` (free) says `"loggedIn": false` → the cost question, or without one a chat
  line before step 1, says that the paid runs need `claude auth login` in a terminal first; no stop.
- No path, no memory and no harness-audit to offer → no cost question; go on as after a no (below).
  The report names `/skill-doctor`'s limit, 0.50 USD.
- Say first, in the cost question or else a chat line: what the second opinion agrees on is then
  fixed without asking (repository text in a reviewed PR, stale memory notes after a copy), unless
  `report only`: typed, said here, or a line in a `CLAUDE.md` or `AGENTS.md` in force, in any
  language.
- A number typed with the command is the total cap of step 2 and the yes, never for harness-audit:
  then ask only the harness-audit line, if due, as a chat line (no question tool), and go on without
  waiting; repeat it whenever the turn ends to wait for a run. No answer when the other runs are
  done → `not run`. No number → ask once: the characters to audit, memory apart; measured 2026-12 to
  2027-01, no prediction (Opus 5.6, list price: `<paths>` 4.23 to 6.00 USD for 285,000 to 457,000
  characters, memory 1.43 for 12,000); up to two consults, each resumed once, and the PR's reviews,
  unmeasured; a proposed total cap, these not in it, which a run can pass slightly; that a no still
  runs `/skill-doctor` (0 USD in every run measured, limit 0.50 USD); yes or no.
- The harness-audit line, due with `<those paths>` and Claude Code 2.1.335 or later, a typed number
  or not (none → in that one question): harness-audit of that code, its own cap outside the total
  (5.27 USD, once, 2026-12), its own yes or no. A yes that does not name it is not its yes.
- No to the total → of step 2 only `/skill-doctor` (and harness-audit on its own yes), no consult;
  the free steps and the report still run.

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
- So is a step or reference that leads to something since replaced: search the skills and their
  references for the scripts, settings files, tools and recipes they name (scripts only that far).
  Where the project holds another for the same job, the newest record the owner approved decides;
  without one, a single question in the report lists them.
- `audit.md` steps 1-4, without asking the owner to run prompt-audit; buckets and proposals wait
  for step 4 here.

## 2. Measure, paid

In the background with the Bash tool, one after the other, each output to its own file. No
`timeout` → `gtimeout`, or stop the run yourself at that limit.

```
MSYS_NO_PATHCONV=1 timeout 600 claude -p "/skill-doctor" --max-budget-usd 0.50 --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/doctor prompt-audit <paths>" --max-budget-usd <cap> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/doctor prompt-audit <memory>" --add-dir "<memory>" --permission-mode dontAsk --max-budget-usd <cap> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
MSYS_NO_PATHCONV=1 timeout 3600 claude -p "/claude-api harness-audit <those paths>" --permission-mode dontAsk --max-budget-usd <harness cap> --disallowedTools "Edit,Write,NotebookEdit" --output-format json
```

`<memory>` is absolute, on Windows `C:/...`. `<cap>` = the total cap minus every `total_cost_usd`
so far (a run without one: minus its whole budget); under 2 USD → memory is `not run`. The last line
only on harness-audit's own yes.

A non-zero exit or `is_error: true`, even with `subtype: success` → `not run` with its message; a
login error ends step 2: the owner runs `claude auth login`.
Each answer is every `earlier_results` entry in order (Claude Code 2.1.353 or later; absent when
there is none), then `result`. A `result` that is only a follow-up, with no earlier answer:
`partial`. Denied calls that cost a check, or an answer that is only a question: `partial` too;
never answer it. `/skill-doctor` is a hint, never proof that a skill is unused.
HEAD, `git status` and checksums of the memory files must match before and after. A difference is
reported, not reverted.

## 3. Findings file

Outside the repository: numbered, evidence only, no buckets and no proposed fixes.
Memory and computer findings (step 6) go to a separate file, never to the sealed view, the
repository's consult, a PR or a commit. The consult gets this findings file, no raw output; memory
quoted in it is cut first.

## 4. Sealed view

Only after every output is read, in its own folder (Procedure step 2): buckets, proposed fixes,
reasons. Shared-rule, set and Adopt proposals (`audit.md` steps 3 and 4) belong here; the findings
file lists only the copies and the skills' facts. A diff that a run proposes is input, never applied
as given: check each change against the repository's current files and decisions first.

## 5. Second opinion

Second-opinion's Procedure 1-4 without an offer: one consult for all findings, harness-audit's too.
Question per finding: fix now, later or drop; why; the smallest change. Ask too which skill families
and replaced steps the findings miss. Scale the word limit to the count. No proposed change, or a no
to the total → skip the consult.

In the reconcile both sides give, per item, apply or not and the exact final text. A question is
only what the owner alone knows or which of two owner decisions holds; the rest is a proposal.

Memory corrections (step 7) get a consult of their own, without asking: Procedure 1-4 on those items
alone, its brief, view and answer in files of their own. It quotes only what the choice needs, and
nothing of it goes into the repository's consult, a commit or a PR. None to make, `report only`, or
a no to the total → skip it.

Pass no model or effort: the consult inherits the session's. A model the owner named goes to the
consult (which then runs at that model's own effort, not the session's), and to prompt-audit as
`--model`.

## 6. Report

First line, in the chat and in the saved file: `Second opinion:` and how it came out, by this
report's item numbers (agreed, the consult's view taken, still disputed), or `partial` or `not run`
and why.

1. One line per project skill: what it does, size, always loaded or on call, last
   change, uses and last use ("no records" where there are none, never "unused"), and its bucket
   (`audit.md` step 4) with the evidence. An unmarked skill gets a bucket only from other evidence
   (a duplicate, stale content), else unknown. Skills in one bucket with nothing to do may share a
   line that names them.
2. The findings as in `audit.md` step 5, in one numbering: proposed fixes; questions only the
   owner can answer; findings to leave alone. Against the previous audit: gone, still there, new.
   Then a section each, in the same numbering:
   - **Memory**: each finding checked against the repository and the note itself; names the note,
     quotes only what the choice needs. A note that contradicts a project rule is a question: which
     one is right? Say how their own consult came out, or that they had none.
   - **This computer** (from `/skill-doctor`): at most one line each, with the command to type.
     Never applied here. Always name `/doctor`, to type in an interactive session in this project:
     it asks before it changes anything.
   - **Hooks and agent code** (from harness-audit): claims, each checked against the code first;
     consult (none → say they had no second opinion) and PR as for repository findings.
3. Disagreements left after the consult, both sides; what did not run; the actual cost.
   No remote → applying repository items needs one, for the PR.
   Commands for the owner to type in the terminal or desktop app, not over Remote Control; never
   run them here:
   - The owner reports a behavior that began with a new model →
     `/claude-api update this project's prompts for <model id>. Only fix behavior that I confirm.`
   - `<those paths>` exist and harness-audit did not run → `/claude-api harness-audit <those paths>`
     (2.1.335 or later): it proposes a diff.
   - The project's code calls the Claude API → `/claude-api cost-optimize` (2.1.247 or later) or
     `/claude-api latency-optimize` (2.1.319 or later); cost unmeasured.
4. Last line: with a PR left open, "merge" merges it; with picks left, the owner can name their
   numbers and add "merge on PASS".

Save it as `~/.claude/project-audits/<repo>/<date>-<sha7>.md` (taken → add `-2`): its
first line is followed by `Repo:` (the remote URL without credentials, or the path) and `Audited
SHA:`; raw outputs beside it. Cloud session → attach it.

Save it before step 7; add what step 7 did afterwards. The chat gets one message, after step 7, that
stands alone (a phone may not open the file): the `Second opinion:` line; each run that was
`partial` or `not run`, and the cost; done (PR link, review verdict, a line per item; each memory
note changed and the copy's path); `Needs you:` only the questions, each with a recommendation;
`Left alone, no reply needed; name a number to have it done:` a line each; computer items apart,
each with the command to type; the last line. The skill table stays in the file. End the turn.

## 7. Apply

Read `${CLAUDE_SKILL_DIR}/references/apply.md` and follow it, now and again when the owner picks
items or answers a question. It says what is **Agreed**: only that is applied without asking, and
merged only on the yes it names.

## Never

- Change anything before the owner picks that item, except step 7's agreed ones; never train, rename
  or move a skill unpicked.
- Delete a skill, or archive one except as `audit.md`'s **Retire**.
- Touch `~/.claude` settings, any memory item neither picked nor agreed, or plugin-owned text except
  by running the plugin's `rules-hint`, or by hand in the repository where it refuses, for an item
  picked or agreed.
- Call something unused without records, or remove a rule or skill only because "a good model would
  do this anyway".
- Run paid on/off comparisons, merge without step 7's yes, force-push, or require CI.
- Put the report or another project's name in the repository or a PR.
