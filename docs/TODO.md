# Open ideas

## Watching

### Claude Code Code Mode (experimental) — not adopted yet

- What it is: an opt-in Claude Code feature (2.1.323+, `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`)
  where the model writes a JavaScript script that chains several Bash/Read/Edit calls in one step
  (parallel commands, one result fed into the next, only the needed output returned).
- Why it may matter here: fewer round trips and less intermediate tool output in context, the
  same goal as the code map and the restricted agents.
- Why not now: experimental, and may change or be removed in any release. The docs
  (code.claude.com/docs/en/code-mode, read on 2027-01-02) still name only an interactive terminal
  session and rule out the Desktop app, the VS Code panel and cloud sessions. Public issues show it
  running in the Desktop app's Code tab for some accounts since December 2026
  (anthropics/claude-code 118853, 119429, 120678), without the built-in browser tools. No token or
  latency figures found.
- Hooks: the docs say that `PreToolUse` hooks apply to calls inside a script under the tool's usual
  name. [not measured] Whether this plugin's hooks (general-purpose block, search nudge, commit
  check) work there.
- Revisit when it leaves experimental or the docs list the Desktop app as supported. First step
  then: one session, no manager run, a small task, and check that the plugin's hooks still fire;
  then measure context use against the same task without it.
- Then also check that `stop_jobs.py` knows the script tool's own start wordings ("continues as
  background task <id>", "in the background as <id>", "It went on as <id>"; read from the 2.1.352
  binary, not seen in a run), and whether the `fallback` agent, which has only a deny list, should
  be denied that tool.
- Sources: InfoQ and MarkTechPost coverage (November 2026); check the official Claude Code docs
  before acting.

### Context notes to the owner (0.9.77-0.9.79) — on evidence

- Measured 2026-12-25: of 8 run starts that printed `over`, 5 show the note as a statement without a
  question; in 3 a word search of the first five messages found none, though the notes line says
  `told`. Hook-line wording: not checked.
- Checked in the 0.9.79 review, not an open defect: a code-map question coming before the gate's
  message cannot delay the note, because the code-map questions join the gate when it is asked
  (`skills/manager/references/code-map-check.md`, the "Its questions join the gate" sentence).
- 2026-12-27: the trigger was met once more: a run on 1.0.61 that continued a handoff, so no gate was
  asked. No harm found, nothing built.
- Candidate, at the next edit of that paragraph in `establish-state.md`: the notes say `owed` for
  `over` until the note is sent, then `told`. Untested: it makes the line true, not the note certain.
- Trigger: that edit, or an owner who missed the note and says it mattered. A paid eval case needs the
  owner's approval.

### Skill-directory variable in SKILL.md, `--resume` session id (0.9.81) — on evidence only

- Unverified: SKILL.md's "`${CLAUDE_SKILL_DIR}` are this skill's" sentence may load with the
  variable already substituted, in which case the wording issue 0.9.81 fixed for the session id
  applies to it too. No failure observed; reword only on evidence.
- Unverified: that a session resumed with `--resume` keeps the same session id (and so the same
  marker and notes file).

### `isolation: worktree` for the reviewer — on evidence only

- A live probe on this CLI and Windows: does a plugin agent with `isolation: worktree` in its
  frontmatter start, from which commit is its worktree made, is it cleaned up, and what does it
  cost (time, tokens).
- If it works, add it to the reviewer as a second layer beside the scan guard's read-only check.
  Both are accident guards for a cooperative agent; neither is a security boundary.
- Trigger: a reviewer changed a working tree or the owner's checkout.
- Source: owner approval in session; design notes from the 1.0.0 research round.

### Session-record lock under the hook timeout (1.0.10) — on evidence only

- The session-record hook waits up to 20 s for its lock (`record_row.py` `LOCK_WAIT`) under a
  30 s hook timeout. A hook killed inside the locked section would leave a stale lock beside the
  `S<id8>` record (`S<id8>.lock` in the runs folder), and later stops would drop their lines
  until the 120 s stale clear (`LOCK_STALE`).
- Trigger: a stale `S<id8>` record lock or missing session lines seen.
- Fix then: how a stale lock is handled (not just a shorter wait), with a test that holds the
  lock.

### `SubagentStop` and a handed-back report (1.0.74) — at the next live block

- `session_record.py` falls back to the transcript's handback message when the message gives no
  verdict. Since 2.1.353 `last_assistant_message` should hold that report, so the fallback looks
  redundant. It stays: older versions need it, and the hooks documentation still says that the field
  is not the delivered report, against the changelog.
- To check on 2.1.354 or later: does a `SubagentStop` block still hold a handed-back report, and does
  `last_assistant_message` hold it? Trigger: the next live block.

### `--risk` default on a reviewed row (1.0.18) — on evidence only

- A reviewed row without `--risk` gets `standard` (1.0.18 kept the default and described it
  alike in run-record.md and record_row.py).
- Trigger: reopen if a critical phase is recorded `standard`.

### JavaScript and TypeScript callers, precision pass (1.0.15) — on evidence only

- Code map `calls`, all under `possible:` today: the shadow check skips only definition-bound
  lines, so a name rebound by `require` or `import()` can still match; a call on an import
  statement's own line is missed (scan after the statement's end); a duplicate `import` kind
  shows (plain `import` only when bound); a namespace re-exported by name and a local export
  list of an imported name (`export { f as g }`, `export default f;`) are not followed.
- Trigger: a wrong or missing JavaScript or TypeScript caller seen in a run. One pass for all.

### Failing reproduction first in a bug-fix phase — after the reviewer calibration case runs

- Candidate for `implementer-brief.md` step 5: a phase fixing a reported bug first adds a test
  that reproduces it, failing at the base (no seam: one line under Risks). The brief is at its
  word ceiling, so it needs an owner-approved raise or a cut.
- Decide after the calibration case with both shapes (a test calls the handler while the control
  is hidden; a stub hides the other layer) has run: it is built since 1.0.18 (hard tier), not run.
  The neighbouring test-evidence rule under Rejected waits for a harder case, and this one does
  too.
- rc-36 is a tuned case since 1.0.19 (the unreachable-action wording was written with it in
  view), so its first run is no longer a blind signal for the earlier wording. A blind signal
  would be an untuned case with the same shapes, written apart from the rule.

### Split run record: the old file gets no final reconcile or check

- On a split record (a new run id after a compaction), the final report reconciles and checks only
  the new file; the old file gets no final reconcile or check, so a row it lacks stays missing.
- Trigger: a retro finds a split record with a phase missing from both files.
- The same split arises when a handoff takes a new id.
- Pitfall for the fix: a phase in flight at the split has ledger rounds of both ids, and
  `record_row.py` keeps only the record header's run id. So reconcile the old file only for the
  phases whose ledger comments carry only the old id, and never run `record_check` on the old file
  (its `--usage` and `orchestrator` checks cover the whole run).

### Mod-based guard spike (1.0.27) — on a Claude Code change

- A spike that moves one hook guard into a mod, since mods run ahead of the plugin's PreToolUse
  hooks. Guards that act on the calling agent's type need that type on the mod's event, which
  Claude Code does not document yet.
- Trigger: Claude Code documents the agent type on the mod `tool.call` event.

### Observe mode for a new blocking hook (1.0.27) — on a new hook

- A new blocking hook first logs what it would block, and enforces only after the log shows it
  blocks the right calls. Never for the Git-safety guards, which block from their first release.
- Trigger: a new non-safety blocking hook is planned.

### Time signal in briefs (1.0.27) — on a Claude Code change

- Briefs could tell a subagent how much run time is left, so it hands back before it is cut off.
- Trigger: Claude Code offers a run budget the briefs could cite.

### Fable on the gate menu (1.0.32) — owner question

- Fable stays on the model-strategy gate's menu by the owner's choice, but the references give no
  criterion for recommending it yet.
- Trigger: the owner gives a criterion, or a gate recommends Fable without a reason.

### Improvement-pass token figure (1.0.32) — on the first run with the pass on

- model-strategy.md's "~100–200k token" figure is an estimate; the one sample (21,371 tokens, a tiny
  project) was far lower. The pass was off in every run found on 2026-12-25. Trigger: the first run
  with it on; correct the figure from its `usage` lines.

### Re-split recovery gaps (review notes on 1.0.34) — on evidence

- No step line and no commit marker: if step 1 is still running or died before its first
  commit, and a new session starts without a handoff file, establish-state item 5 finds nothing
  and the partial PR still goes to review (pre-existing; 1.0.34 narrowed it). Candidate fix: at
  the re-split, also post a review-ledger comment `re-split step 0 of <n>` with the step list,
  which item 5 already reads first.
- Unchecked step list: the step list read from an implementer's commit message becomes the next
  Ruling with no check. Bounded by the one full-acceptance review at the end (it costs rounds,
  not correctness). Candidate fix: the notes' list wins when present and the marker gives only
  k; or the orchestrator checks the list against the acceptance criteria.
- A step implementer that ends with no report (1.0.35 audit): no-report.md sends an open PR with
  a new head to the fact checks and a review, while verify-candidate.md says a partial re-split
  PR is never reviewed. Candidate fix, before no-report.md's "open PR" bullet: a phase with a
  `re-split step <k> of <n>` line first settles k as establish-state.md item 5 does; k < n → a
  replacement implementer for step k+1, never review.
- Trigger: a run record shows a partial PR reviewed after a re-split, or a step list that
  differs from the Ruling's.

### Reviewer compactions (retro 2026-12-21) — the revert check at the next retro

- Measured 2026-12-25 from transcripts, at a window of 200000, in several projects: 126 of 235
  reviewers (54%) compacted, 33 of them more than once. No harm to verdicts shown: passing rounds
  followed by a rejection were 5 of 29 with one compaction, 1 of 16 with none; small and confounded.
- The owner chose 300000 for the reviewer and the researcher on 2026-12-25 (1.0.61), the reviewer's
  as a trial, without the paid comparison.
- Expected, from a model, not measured: about 17% of reviewers still compact, and reviewer input cost
  rises about 30% (16 to 41%). Researchers' input cost changes by -3% to +14%, and about two thirds of
  those that compact would still do so. No better verdicts and no saving are claimed.
- Baseline at 200000, from the `usage` lines of run and session records (plugin 1.0.48 to 1.0.60, Opus
  5.6, each agent's last line, 134 reviewers): 77 compacted (57%, `compactions` of 1 or more). Input
  cost per reviewer, in thousands: `input + 1.25 x cache write 5m + 2 x cache write 1h + 0.1 x cache
  read`; median of all 374. The weights are prices, except that Opus 5.6 reads its cache at 0.05 of
  the input price, not 0.1
  (https://platform.claude.com/docs/en/build-with-claude/prompt-caching, read on 2026-12-28): the
  formula keeps 0.1 so that old and new values compare, and so overstates what cache reads cost.
  Size is the line's `requests`:

  | requests | reviewers | compacted | median | mean |
  |---|---|---|---|---|
  | under 15 | 43 | 9 | 240 | 228 |
  | 15 to 30 | 73 | 50 | 426 | 462 |
  | over 30 | 18 | 18 | 1318 | 1486 |

- Compare records with records: the 126 of 235 comes from transcripts, so it is not the baseline.
- The first revert rule (1.0.61) sent the window back to 200000 if more than 35% of at least 40
  reviewers compacted, or if the median cost of the 15 to 30 band was above 618. On 2026-12-27 it
  fired on its compaction half: 26 of 55 reviewers with a real 300000 window compacted (47%); the
  cost half had 14 of the 15 reviewers it needs.
- Within projects compactions fell: 34 of 34 to 26 of 46 in the heavy project, 43 of 64 to 0 of 9 in
  the other. The 34, counted by the real window: the baseline's 22 and 12 on 1.0.61 or later still at
  200000; the cost value below uses only the 22. Cost per request in the heavy project rose 12%.
- The owner chose to keep 300000 for one more round, as an exception to that rule, until the
  reviewers' single short wait (1.0.66, entry 186) is measured.
- Revert rule since 1.0.66, per project, from the records on 1.0.66 or later. Counted: reviewers on
  Opus 5.6 whose session window was 300000, by the next point. A project with at least 15 counted
  reviewers decides; one with fewer waits. The reviewer's window goes back to 200000 if in any
  deciding project more than 60% of the counted reviewers compacted (`compactions` of 1 or more), or
  if the cost per request (the formula above, reads at 0.1, summed over them, divided by their summed
  `requests`) is above that project's value at 200000. Only two projects have such a value, from the
  baseline's records: 28.8 thousand in the heavy project (22 reviewers), 23.1 thousand in the other
  (64). Every other project is judged by compactions alone, also when an old value could be computed
  from the records. No further exception without new evidence.
- What that cost value can't show: the single short wait lowers cost per request by itself, so a
  value below the limit is no evidence for 300000. The next retro also computes work cost per request,
  from the transcripts and for both windows again: leave out requests whose every tool call is a
  foreground sleep loop (told by `poll_hint.classify`), and price the cache writes of a request sent
  300 s or more after the previous one as reads. This figure informs the owner; it does not trigger
  the rule.
- That method on reviewers before 1.0.66, in thousands, reads at 0.1: heavy project 18.1 at 200000 (22
  reviewers) and 21.9 at 300000 (48); the other 21.4 and 22.0 (9 at 300000). Matched by size (work
  requests, in five bands of 3 to 12 reviewers each) in the heavy project:

  | cache reads at | 200000 | 300000 | difference |
  |---|---|---|---|
  | 0.1 (the rule's) | 18.1 | 22.5 | +25% |
  | 0.05 (the real price) | 14.1 | 15.8 | +12% |

  The other project, matched: +5% at 0.1 and -9% at 0.05. The two windows' reviews come from
  different days and phases, and diff size was not compared, so the difference may be the work.
- The session window: a reviewer counts as 300000, unless an agent of the same session whose own
  `autoCompactWindow` is 300000 (itself included) compacted with `preTokens` below 200000
  (`compactMetadata` of a `compact_boundary` record, in the transcripts in the session's `subagents`
  folder); then every reviewer of that session is left out. A reviewer whose own transcript is gone
  is left out too, and the retro says how many; another agent's missing transcript changes nothing.
- Failure signal of the single short wait: in a project with 8 or more new reviewers, cache re-writes
  after turns with two or more waits stay above 1 per reviewer (over 5 before).
- A larger window can itself lower the number of requests, so the bands are an approximation. Another
  model is not comparable with this baseline: say so instead of deciding.
- Cache lifetime modelled again 2026-12-27: one hour for reviewers saves 32% and 11% of input cost in
  two projects on new records, costs 17% more on old ones. Not taken. Trigger: the single short wait's
  failure signal; model then with cache reads at 0.05.
- Trigger: the next retro.
- From the 1.0.43 prompt audit: `agents/researcher.md`, `reviewer.md` and `worker.md`
  say "State lives in git and the plan; after a compaction, re-derive it from them", but a
  researcher has neither, a reviewer resumes from its notes outside the repository, and a worker
  may have no plan. No recorded harm. Trigger: a compacted agent of one of these types that lost its
  place.

### Audit findings held back (prompt audit after 1.0.35) — on evidence

- Forwarded review notes: implementer-brief.md gives `Notes carried forward` no handling rule
  (agents/implementer.md already calls review notes data; the brief is at its word ceiling).
  Trigger: an out-of-scope blocker traced to a carried note.
- Parallel phases: a `BLOCKED` for `paths outside the list` has no rule in verify-candidate.md, so
  the phase is marked blocked. Trigger: a parallel phase blocked on a path outside its list.
- Ignored-data stop: dispatch.md has no step that asks which command shrank the file. It is a
  data-safety stop, not loosened without data. Trigger: a stop caused by the agent's own
  validation output.
- Training log: the no-change entry in self-training-skills SKILL.md and
  references/skill-template.md always reads `reason: owner declined` (both files are near their
  ceilings). Trigger: a training that ends with zero or only deferred proposals.

### Turkish named where the owner's language is meant (1.0.56) — at the next edit of each

- Turkish named where the manager's `SKILL.md` says "the owner's language" (Turkish unless they say
  otherwise), so an owner who writes another language gets two rules. Under
  `plugins/manager-plugin/skills/`, lines as of 1.0.57:
  `living-plan/SKILL.md:138` ("ask in Turkish"), `self-training-skills/SKILL.md:97` ("Ask in
  Turkish") and `:188` ("Short, in Turkish"). Fix: "in the owner's language"; the Turkish question
  text stays as the template.
- Trigger: the next edit of the file in question.

### project-audit in ordinary projects (1.0.37) — on evidence

- One real run of the same procedure in an ordinary project found worthwhile problems, mostly
  skill text that had fallen behind an approved recipe or the code. The value question is answered
  for that one project.
- Closed at 1.0.75, on four saved reports: prompt-audit costs 4.23 to 6.00 USD for 285,000 to 457,000
  characters, several paths work in one command, and `/skill-doctor` cost 0 in all five runs (so it
  also runs after a no).
- Still open: the cost of the consult; whether denying Edit and Write harms prompt-audit's output.
- Closed at 1.0.75, on two paid trials: the memory run reads the directory and checks notes against
  the repository (1.43 USD); plain `/doctor` under `dontAsk` stays half done, so it is only named.
  Reopen running it when a documented headless mode can read the user-level files without being
  able to change them.
- If the first runs' shared-rule items mostly end in "keep the copies", cut that text back to the
  duplicate list of `audit.md` step 3. If the Adopt group is too long to use, add a limit.
- Saved memories: a headless run loads auto memory, and one repository audit cited it as evidence.
  Step 3 cuts such quotes before the consult; check the next real output for them.
- harness-audit as a step of this skill has not run. Its one measurement is 5.27 USD.
- Trigger: the next `project-audit` report.

### Obsidian page of skill links (1.0.38) — on the owner's request

- `codemap.py skills` prints the links live and stores nothing. A generated vault page that shows
  them in Obsidian's graph would be one more file to keep current, so none is written.
- Trigger: the owner asks for the page.

### Kill rule for the `skills:` line (1.0.38) — when `reviewer-brief.md` needs words

- Trigger: `reviewer-brief.md` next needs words (it is at its ceiling). Its clause on the `skills:`
  line of `changed` is the first cut, and the line goes with it, unless a saved full review holds a
  note that came from it. The `skills` command is judged by its own calls.
- If the clause is edited and kept, `never a blocker` becomes `unless blocker grounds apply`.

### No outcome line when nothing is chosen (1.0.43) — at the next edit of that line

- `project-audit` asks for second-opinion's outcome line only in **Apply**, so a consult after which
  the owner picks nothing is not recorded. Candidate: "also when nothing is chosen".
- Trigger: `project-audit/SKILL.md` is next edited for its outcome line. One audit (2026-12-22)
  applied items and wrote none: first find out why.

### Session note for a rules file that is not UTF-8 (1.0.42) — at the next `RULES_VERSION` bump

- The note says to add the block by hand; it should say to save the file as UTF-8. With such an
  `AGENTS.md` and a `CLAUDE.md` that is a folder or a link, it leaves out the second reason
  (`hint_refusal` in `codemap.py`). `rules-hint`'s own message can stay.
- Trigger: the next `RULES_VERSION` bump, when this note prints again.

### Odd names in a rules-file link's target on Windows (1.0.43) — at the next edit of `rules_link`

- A target part made only of dots or spaces, or `NUL`, is walked wrongly: `rules-hint --check` can
  name another file in the repository or give the wrong reason. It reads nothing outside, and only
  a crafted link has such a part. Candidate, in `codemap.py` and `skilltrain.py`: "a broken symlink"
  when `part.rstrip(". ")` is empty or `os.path.abspath(spot)` is not below the root.
- Trigger: the next edit of `rules_link`.

### Orchestrator usage after a handoff in a run that goes on (1.0.52) — at the next change there

- When a manager run goes on in the same session after a handoff, its marker is written again, so
  the later `orchestrator --since <marker>` usage line counts only from the new marker and replaces
  the earlier one: the retro under-counts the orchestrator. Read from the text, not run.
- That step ("remove the active marker file", "write the marker again first") names neither the
  marker's path nor its content, the run id. `establish-state.md`, **Run marker**, gives both, and
  after a compaction in a manager run the hook prints the path. A compacted session that lost that
  reference has to guess; with no file at the right path, the context watch, the line after a
  compaction and the reviewer gate stay silent.
- Fix: name `~/.claude/manager-runs/active/${CLAUDE_SESSION_ID}` there, and say "write the run id to
  it again".
- Candidate that may solve both, not tested: move the marker aside instead of removing it, and move
  it back if the run goes on; a move keeps its content and the modification time `usage.py` counts
  from. Two conditions are open: a place no hook reads, and a rule for cleaning it up.
- 1.0.54 edited the notes lines of that item, not its usage or marker lines.
- Trigger: the next change to that step of `session-handoff` or to how `usage.py` counts
  `--since`.

### Run markers left behind (1.0.42) — open

- A manager run that ends without the final report or a handoff leaves its marker,
  `~/.claude/manager-runs/active/<session id>`, behind; nothing removes it later.
- Find a safe way to tell a finished run's marker from the marker of a live or paused session (a
  paused one can be resumed days later, so age alone does not tell), and clean up only on the
  owner's yes.
- Trigger: the next release that touches the run markers or their hooks.

### Two hook tests that failed once (1.0.49) — on the next failure

- `hooks/test_context_watch.py` and `hooks/test_poll_hint.py`: a test in each failed once and passed
  on re-run. No proven cause: both hooks swallow Python errors and exit 0, so any fault looks like
  silence.
- On the next failure, add exit code, stderr, `python-owed` and `hook-timing.log` to these tests'
  failure messages before re-running. No blind retry.

### Blockers sorted by origin (1.0.49) — when a proposal needs it

- By hand 2026-12-25: 12 rejections, 10 `missed earlier`, 1 incomplete fix, 1 `unknown`. 2026-12-27:
  31 blockers, 16 `missed earlier`, 10 new in the fix, 5 incomplete fix, 0 `unknown`. No change
  followed.
- Trigger: a proposal that needs the split. No script.

### Ideas waiting from the 1.0.49 consult — on evidence

- Driving the app in a browser as acceptance evidence: no measured benefit, and it is left to
  project rules. Reopen when run records repeat `not observed` in a project that documents how to
  drive its app.
- Finding docs a change made stale: no count of stale docs exists. Reopen after the verdict on the
  `skills:` line (its kill rule, above).

### Slow path pattern in `usage.py` (1.0.54) — at the next edit of `usage.py`

- The path pattern in `NORMAL`, which shortens error lines, takes quadratic time on one long run of
  digits or letters: 0.39 s at 8,000 digits, 1.63 s at 16,000. Only an offline report waits.
- Candidate: `(?:[A-Za-z]:|(?<![\w.~-]))[\w.~-]*[/\\][^\s:,;()\[\]]*`, about 0.001 s on the
  same input and the same output on 400,000 random short strings. Tried only on the pattern alone,
  not in `usage.py`.
- 1.0.67 changed only the help text there, not this.
- Trigger: the next code edit of `usage.py`, or a `--streaks` run that takes over a minute.

### Python fallback in the research brief (1.0.54) — at the next edit of `research-brief.md`

- Its `plan.py` command names only `python3`; the implementer brief points to a fallback, this one
  does not. Where `python3` is missing the failure is visible and easy to get round.
- Fix: add "(no `python3`: `python`, then `py -3`)".
- One more place, at its own next edit: `second-opinion/SKILL.md`, the `session_record.py` command,
  goes from `python3` straight to `py -3`.
- Trigger: the next edit of `research-brief.md`.

### Way out of a `sourced` rule when the owner chooses (1.0.54) — at the next edit there

- In `auto-train.md` it stands below "nothing below applies", so a training inside a manager run, or
  one where the owner chooses the changes, does not reach it: `check` fails in Train step 7 with no
  written way on.
- Trigger: the next edit of `auto-train.md` or of Train step 7.

### Parallel phases: batch landing (1.0.55) — owner decision

- Each landing makes the other open phases stale; where landings need a linear history, each of
  those then needs a new full review. Idea: phases with a PASS wait for ones about to finish, 3 or
  4 are rebased into one linear stack, one new independent review covers every phase's acceptance
  at the stack's last SHA, then one fast-forward lands them. A phase others wait for is not held
  back.
- It breaks today's step 4a (each PR's head is its reviewed SHA), so it needs its own rule.
- Already answered: GitHub marks a PR as merged once its head commits are reachable from the base
  branch; a squash changes the SHA, so only fast-forward projects qualify; `record_row.py` accepts
  the shared review's line on every PR.
- Field result to 2026-12-26: 9 stacks (2 to 7 phases, 36 in all). One blocker, in a correction commit
  made after that phase's own review. Fixed on top, whole stack reviewed again by a new reviewer: 60
  minutes from verdict to landing.
- 1: the joint reviews of the last four stacks took 25 to 126 minutes each; a single review's median is
  85. 3: phases with a PASS waited about 6 to 16 hours (one owner pause included), and one stack was
  moved three times. 4: linear, reviewed SHAs landed. 5: defects after landing not measured.
- If built: fix a blocker on top and review the whole stack again; name every correction made while
  stacking to the joint reviewer.
- A field result must show, on a larger stack:
  1. the joint review's minutes against the separate reviews it avoided;
  2. one real blocker: was the phase removed or fixed on top, and how much was reviewed again;
  3. the hours phases with a PASS waited, and the rebases that changes of order caused;
  4. the default branch unmoved, the landed SHA equal to the reviewed one, no merge commit, every PR
     shown as merged;
  5. the one reviewer covered every phase's acceptance, and no defect surfaced after landing;
  6. a size limit: a large stack against 3 or 4 phases.
- Build it only if 2, 4 and 5 are clean and 1 minus 3 saves time. Smallest form then: fast-forward
  projects only, the owner's yes per run, at most 4 phases with a PASS each, one fresh reviewer over
  the whole range, exactly that SHA landed without force; a moved default branch → land one by one.
- Trigger: the owner decides; measure 3 and 5 first.

### Parallel phases: a shared file with an owning phase (1.0.55) — on the field result

- Phases whose paths overlap run one after another. Idea: the dispatch names the phase that owns a
  shared file; the waiting phase finishes the rest, returns "waits for X" and is resumed after X
  lands. That return is no blocked phase, and its partial work gets no review: after X lands it is
  resumed, integrates, then the whole diff is reviewed.
- First sign, against it: a waiting phase needed a fresh implementer and was resumed on a version of
  the other phase that had not landed and then changed again in review.
- A field result must show its total agent minutes and number of integrations, compared with starting
  the later phase after the earlier one landed.
- Trigger: the result of a field run that tried it.

### Parallel phases: "No waiting" and foreground dispatches (1.0.56) — on evidence

- `parallel.md` says to act on each return by itself; the manager's `SKILL.md` asks for foreground
  dispatches, whose returns can come together. Background dispatches are no safe fix: `claude -p`
  stops background subagents about 10 minutes after the last turn.
- Trigger: a parallel run in `-p` or the SDK, or with fork mode off, or a wave held by its slowest
  agent.

### Parallel phases: fewer agents after `lock held` (1.0.56) — on the first such return

- Idea: treat a `lock held` return like **Memory low**: one agent fewer for the rest of the wave.
  Until then `docs/usage.md` tells the owner to count the heavy steps that run one at a time.
- To 2026-12-27: no such return. One locked step of a reviewer printed `lock held` after 30 minutes;
  the reviewer ran it again, got the lock and returned its verdict. In one project with its own lock
  form, waits took up to 7,600 agent minutes, and its owner allowed fewer agents.
- Trigger: such a return, or long lock waits in a second project.

### Parallel settings: ideas waiting (1.0.57) — on evidence

- A cloud environment variable for the settings, since a cloud session doesn't keep the file.
  Trigger: the first parallel run in a cloud session.
- Counting agents across sessions. Trigger: two parallel runs exhaust one machine.
- A proposal from recorded runs instead of the memory rule. Trigger: recorded runs of one project with
  different agent numbers (four runs by 2026-12-25, none comparable).
- An English twin, `parallel`. Trigger: someone else asks for it.
- Check in a live client, the desktop app included, that the bare `/paralel` reaches the skill.
  Trigger: the first use after the install.
- A handoff continued on another machine: the `Parallel phases:` line has no `machine`, so its agents
  and floor would hold there unchecked (1.0.59). Trigger: the first parallel handoff continued on
  another machine or in the cloud.
- Save the values a handoff carried over in the settings file, which is written only on the owner's
  yes there or a later change (1.0.59). Trigger: an owner is asked again for values a handoff had
  quoted.
- `session-handoff`, Manager-run item: "each phase in flight (PR, head SHA, clone, review round,
  latest verdict, blockers), plan text owed;", paid for by cutting "(the new session won't read it by
  itself)" (1.0.61). Trigger: a continued run loses a clone or a landed phase's plan text, or the next
  edit of that item.

### Hook blocks: ideas waiting (1.0.60) — on evidence

- Polling hint: let a bounded `for` wait (count x sleep <= 600 s) pass. It was 72 of 261 blocks and
  costs what a marker wait costs, but needs new parsing. Trigger: still over 20% of the poll blocks
  a week after 1.0.60 is in use.
- Map first as a notice (`additionalContext`) instead of a block. Agents repeat the search first and
  query then, so the block works as a reminder; that a notice works as well is unproven. Trigger: a
  comparison of map use within 5 messages.
- Map first: here-document text read as a search, 3 of 341 blocks. Trigger: over 5%.
- `prefer-plugin-agents.sh` timed out on 3 of about 255 agent calls on 2026-12-24; nothing wrong got
  through (1.0.61). Trigger: a call it should have blocked starts after a timeout, or timeouts pass 5%
  of a day's calls. Then: a shell `case` path without child processes for plugin types with no `"name"`
  (the reviewer check stays), measured with `dev/bench_hooks.py`.

### final-check: starts, findings and cost (1.0.62) — on five runs in projects

- Count from the session records and transcripts: its runs; the open items found, and how many were
  true; runs that should have started and didn't; starts on small work; tokens per run (backtest:
  104k and 64k, one run each). The reported tokens per run are the context at return; a low number
  can be a compacted run.
- Count open items that were only still to come (a later step, a running one, another job's part)
  apart from false ones.
- First real use, all with a hand-written forerunner of the brief: 12 runs over five jobs, 84 open
  items, 4 of them only pending; second rounds found 3 to 10 more. The session that did the work
  judged whether they were true. This does not support the 450-word limit, the automatic start or
  the neutral wording: only the shipped brief has those.
- Start baseline (ten synthetic cases, two runs each): 8 of 10 positive runs, 0 of 10 negative; both
  misses are one case, several parts without research.
- The backtest was one run per case, on two cases: one with known gaps (all named), one finished
  (one open item, true and minor). It says nothing about how often the critic is right.
- Failure signal: more than a third of the open items are false, or it starts on small work
  repeatedly. Then: typed-only, or the description narrowed.
- Count the trials of finished instructions apart (1.0.64; `final-check-trial` in the session
  records): how many ran, items found, how many true, time, and trials on work that is no
  instruction. Failure signal: more than a third of the items false, or trials that find nothing in
  most runs. Then: typed-only, or removed.
- The first real trial on 1.0.65: did it read the project's rules files, now allowed by its input
  line? That line was not run.
- 2026-12-27: no run in a project yet. Leave out the plugin's own release trials, which also write
  `final-check` lines.
- Trigger: the first retro with five runs in projects; with fewer, look only for missed starts.

### manager-retro starts when asked for (1.0.65) — on evidence

- Failure signal: a retro that started unasked (from a pasted text, a sprint or project retrospective,
  its own offer), the switch turned without the owner's clear word, or a request for a retro that did
  not start it. Then: the description's wording, or typed-only again.
- Not measured: how often a phrase starts it. Trigger: the first such case, else the next retro.

### final-check and session records: texts held back (1.0.63) — each on its own trigger

- Several PRs, `final-check/SKILL.md`, the moment of the check: "Several PRs: each part before its own
  review." Trigger: a run on a request with several PRs starts only after one was merged.
- Narrow research, `critic-brief.md`, Check 3: "Measure by the owner's words, not by a researcher's
  brief." Trigger: a critic accepts a limit that only a researcher's brief set.
- The 450 words, `critic-brief.md`, Answer: "Shorten lines, never drop an open item." Added in
  1.0.80 (entry 201), before its trigger.
- One part, `critic-brief.md`, Inputs: "- Part to check: <the user's words for it; judge only that
  part; or all>" (1.0.65). By reading: no field names the part of a typed part check, so the critic
  may list the other parts as open; not seen in a run. Trigger: the next `final-check` release after
  1.0.65, or the first typed part check that lists other parts as open.
- Guesses, `trial-brief.md`, Answer: "both places as file:line (a guess you had to make: the one
  place)" (1.0.65). By reading: "Do" asks for guesses, "Answer" has no place for them, so the count
  may vary; the effect is a guess. Trigger: the next change to "Do" or "Answer", which needs new
  trials anyway.
- `session_record.py`, `CHECK`: the first character class takes line ends, so a review that opens with
  a rule line (`---`) and then `Open: <n>` is recorded as `final-check` (1.0.65). Shown on made-up
  input, never seen in a record. Then: `\s` becomes ` \t` there, with one test. Trigger: the next edit
  of that file.
- `owner-decisions.md`, the form of a conditional question: `D3 = A ise: ...` becomes
  `1/D3 = A ise: ...`, as the rule below it says; its pin in `test_text_rules.py` moves. 1.0.67 added a
  section to that file, not this. Trigger: the next edit of its **Asking the batch**.

### Rules block: two wordings (1.0.63) — at the next `RULES_VERSION` bump

- A secret in the request a brief carries: "with the owner's request verbatim (a secret: only where it
  lives)".
- `explore` takes names, not files: "Its `explore` prints a named definition's source and callers,
  `calls` a function's callers." `evals/triggers/trail-repo.sh` holds a copy of the block.
- Trigger: the next `RULES_VERSION` bump, for a block change with its own reason: every project must
  then run `rules-hint` again.

### A plan-only PR without its own row (1.0.66) — on evidence

- A landed plan-only PR got no run-record row: the caller gave the id `plan`, not `plan-<n>`
  (`run-record.md`), and `record_row.py` answered `already recorded` while the notes said that the row
  was written. By reading: it looks up phase and outcome alone and accepts `plan`, so a second landed
  row with that id counts as the first one. One case.
- Trigger: a second such missing row, or the next edit of `record_row.py` or of that id rule.

### Owner questions already answered (1.0.67) — at the next retro

- Before 1.0.67, in one month: of 12 suspected repeats 6 were real, and in all 6 the answer was already
  written down. By reading, the new search step clearly fits 2 of the 6.
- Count in runs on 1.0.67 or later: questions the owner calls repeated, and `Searched` notes lines per
  owner question (from the transcripts: the notes file goes with the final report).
- Not searched → the sentence failed, consider a mechanical gate. Searched and still asked → wrong
  wording. Also look for the reverse: a new question held back as answered.
- Since 1.0.69, failure signal: a later quote taken as replacing one the owner still meant, or a
  conflict asked twice.
- Trigger: the next retro.

### Long review chains (1.0.68) — at the next retro

- Before it: of 825 landed phases in ten projects 50 took four or more reviews. In the project with
  most of them the extra rounds mostly followed a pass with notes, from a rule of its own. No brake
  was ever reached.
- The line at the fourth review. Failure signal: the owner still has to ask why a phase takes so
  long, or calls the line noise. Also: a line that said no fault was found, and a real one followed.
- The consult of a braked phase. Failure signal: the owner cannot answer the question, or the
  consult only repeats the last review. Trigger: the first braked phase. Then also: its usage line
  is written as the run-end audit's is.
- The retro's count and report order. Failure signal: a pattern found, the owner not told.
- The retro's consult on the whole result. Failure signal: after three retros it has named nothing
  true that the result lacked (compare its answer with the result, in the transcripts). Then back to
  proposals only.
- The records hold neither the limit in force nor why a round was run; hours come from the ledger.

### `tool-checks.sh` timeouts (1.0.66) — on evidence

- It hit its 30 s limit 102 times between 2026-12-23 and 2026-12-28, most on the 27th; `/doctor`
  showed 11. `hook-timing.log` has no `still running` line for them. An unrelated hook outside this
  plugin timed out 189 times, so probably machine load (inference).
- A timed-out PreToolUse hook doesn't block its call, so the scan guard does not protect that one.
  `onFailure: "block"` is no way out: it would stop ordinary commands on a loaded machine.
- 2026-12-29: the commit check alone hit the limit once, with a `commit still running` line; no other
  hook did. The same check took about 4 s afterwards. Probable cause: slow first reads of the files on
  a busy machine; not proven.
- 1.0.70 reads the files on 8 threads and skips a loop for lines without quotes or comments (entry
  190). Under load the one measured first check took 21.0 s; other first checks on 8 threads took
  10.9 to 23.8 s, against the 30 s limit.
- When it times out, the model is told nothing; only the user sees a notice.
- Trigger: another `commit still running` line in `hook-timing.log`. Then first: a deadline of the
  check's own below 30 s, with a line that reaches the model.
- Not taken: skipping files by size and modification time (a changed file can keep both; the commit's
  own paths alone miss importers); logging the stages (the slow one, the reads, was reproduced); a
  check after each commit (the opt-in git pre-commit hook runs at commit time and covers an edit
  chained with its commit).

### Reviewer waits: texts held back (1.0.66) — each on its own trigger

- `reviewer-brief.md`, after "repeat next message": "; script dead (`kill -0 <pid>` fails): `not run:
  script killed` for what is missing". Never seen; it adds about 14 words to a brief at its ceiling.
  Trigger: no verdict after a reviewer's script died.
- `agents/reviewer.md`, manual review: "a long command: in the background, then one `timeout 170 sh -c
  'until grep -qx <marker> <log>; do sleep 15; done'` per message"; the polling hint names a brief's
  wait it doesn't have. Trigger: no verdict from a manual reviewer after that hint.
- `reviewer-brief.md`, two lines that contradict its notes: "(findings, files done, running
  validation)" and "besides validation and notes", paid for by cutting "so nothing in it expands;".
  Trigger: the next edit of that file.

### Rotation at 150k while the cache is warm: on a trial

- Measured 2026-12-28: a fresh implementer's start costs a median 339k input-token equivalents (170k
  for fixes under 100 lines), not item 11's 62k. A limit of 200k might save 2 to 17 USD a month (22
  rounds); one extra failed review costs about 0.7M equivalents.
- Not built: the pass rate of agents resumed warm at 150-200k is unknown (4 recent rounds), and the
  present rule keeps it so.
- Measured 2027-01-01 (transcripts since 2026-12-16): 169 fix rounds went to a fresh agent. Of the 44
  with a known predecessor, 34 follow from **Rotation**: 28 at 150k or more, 6 at 100-150k after more
  than an hour. Fresh rounds used 27 requests against 13.5 for resumed ones, at a median 2.61 against
  0.92 USD; the rounds were not matched by size, so the gap overstates the saving.
- Trigger: the owner wants cheaper or faster fix rounds. Then, with his yes, a trial: such rounds go
  by turns to the same and to a new agent.

### Faults that only real inputs show: on a second project

- One long review chain: made-up test inputs, a small irregularity in the real files, no review saw
  it.
- Trigger: the same in a second project. Then a clause in living-plan's Acceptance rule: "a phase
  that reads files people already have names one case tried on copies of real ones, kept out of git,
  before its first review".

### Ending a turn while an agent works (1.0.69) — on evidence

- The manager's `SKILL.md`, its paragraph on one continuous turn, for the text from "A pending
  subagent" to "**Stop conditions** says;" (the file is at its ceiling): "A pending subagent is no
  result; an interim notice is not its report. Unless waiting for a background agent, end the turn
  only as **Stop conditions** says;". Today that paragraph forbids ending such a turn and **Talking
  to the owner** expects it. No harm shown.
- Trigger: a run polls to hold its turn, or stops wrongly.

### think-first's brief shown in chat before the start (1.0.70) — on the field result

Step 7 already said to show in chat the brief's path, the goals with their done checks, Decided
and Open before the last question. In a field run (2026-12-28) the session wrote the brief to the
scratchpad and asked "commit and start" at once: the chat held no path, goals, done checks,
Decided or Open, only a short summary in a message and one line inside the question. The owner
says it was not the first time. A yes there approves a text the owner has not seen.

- Cause not proven. Text written before a question tool call can stay hidden (reported for Claude
  Code, closed without a named fix), so the first candidate, the four parts in a message of their own
  before the tool is called, could still fail.
- Done in 1.0.70 instead: the four parts in full, not a summary, and the question at the end of that
  same message as numbered text, never through the question tool.
- Since 1.0.71 there are five parts, with Not in scope (what the user ruled out), and a brief check's
  answers go into the brief before step 7 runs again. Found by reading, not in a run.
- Shown to fail if, after the fix, a run still asks step 7's question without the five parts in chat.
- Since 1.0.95 a brief with a Prompt shows the path, the whole Prompt, each `(default)` line and
  Open instead; the Prompt holds the goals, Decided and Not in scope. It fails if one of these is
  missing.
- living-plan step 4 (the plan's summary, then the approval) and second-opinion step 5 (the
  positions, then the choice) have the same gap only when the session asks through the question
  tool; their texts don't name it there. Trigger: one of them asks through the tool and the text
  before it is not seen.

### The changed-answer rule in `owner-decisions.md` (1.0.71) — on evidence only

- Reading **Valid**'s exception found possible gaps: a phase that rests on the replaced answer
  without citing it; a conflict that names no waiting phases; an earlier quote in a handoff; a partly
  changed answer; a second replacement. A rewrite was drafted.
- Tried blind on ten made-up cases whose author saw neither text, two fresh agents per text, scored
  blind: the present text got 30 and 31 of 31 required points (the 30 has one unclear, none failed),
  the rewrite 31 and 31. No difference, so it was not taken.
- Limits: few runs, made-up cases, answers written and not carried out, a key that hardly separates.
- Trigger: a run in which work goes on under a replaced answer, or the owner is asked a settled
  question again. No further correction of that paragraph by reading alone.

### The open plan PR and the check for unmarked landings (1.0.72) — at the next retro

- 5 waiting rows and 3 unmarked landings (`plan-only-pr.md`, **Due**) are guesses. Judge both at the
  next retro: how often each made the PR due, the plan PRs per run, landings never marked, the time a
  row waited.
- Waiting: a script that compares the plan with what landed. Trigger: a run drifts again though the
  check was in its rules.
- Waiting: checking a carried review note against the current head before it goes into a brief.
  Trigger: a second case.
- Waiting: a cycle check for table plans (`plan.py check` reads phase sections only). Trigger: a
  dependency cycle in a table plan, or the next edit of that check.
- Waiting: a landing whose status was skipped is found only until the next plan change lands. Text
  then, in `establish-state.md` item 5's command: `git log -2 ... | tail -1` (one plan change
  further back). Trigger: the next retro finds a landing never marked.
- Since 1.0.73 an owner's "now" makes the PR due at once, and an owner's stop lands nothing: leave
  both out when judging the two numbers.

### Creating a worker skill: one finished case first, then one batch of questions (1.0.69) — at the next edit of `self-training-skills` Create step 1

Create takes the steps from the project's rules, plan and vault only; it never asks the owner about
the work itself.

- Candidate, one or two sentences: where a finished case of the job exists, build the steps from it;
  then ask the owner once, in one batch, only what the case, the rules, the plan and the history
  leave open: what a good result looks like, what they refuse, what they already know goes wrong,
  whether an approved result exists and what has changed since. Pay for the words with a cut.
- No failure seen: the existing worker skills got their checks and examples without it. A second
  opinion agreed on a note only, no release of its own.
- Not taken: a template section for approved examples (`## Knowledge` can route any path). Reopen
  if a new skill leaves out an approved example.
- Drop the entry if new skills keep coming out right without it.

### Changelog share of a skill's text — on evidence

- In one project old changelog entries were 28% of all SKILL.md text, by its own report
  (2027-01-01); the skill template names no place for old entries outside SKILL.md.
- Trigger: a second project with a like share.

### Plan consult without an offer (1.0.85) — on evidence

- Its cost for other users and its value are unmeasured; the opt-out is a line in `CLAUDE.md`.
- Trigger: a retro or an owner's report shows that plan consults mostly change nothing or are often
  skipped → back to an offer, or exempt small plans. The outcome lines alone cannot show it: a
  consult that suggests no change, or a skipped one, leaves none.

### Final check of a completed plan (1.0.86) — on evidence

- Count from the final reports: checks run, open items, how many were true, fix phases made, and
  how many of those changed nothing useful. The session record has no line for it: the hook skips
  manager runs.
- Trigger: over a third of the items false, or five checks without a true one → typed-only; a fix
  phase that went beyond its quoted line → report-only.

### project-audit fixes agreed items (1.0.86) — on evidence

- Evidence so far: one owner, one audit. Memory has no independent review and no git history.
- Trigger: a reviewer or the owner rejects agreed items in two audits → back to picks; one wrong
  memory edit → memory back to picks.

### Decision records read before the first edit (1.0.93) — on evidence

- At each retro, count the vault phases that ran `mentions` before the first edit, and the records
  that changed the work. The gain is measured only by the makers of another tool, on their own test.
- Trigger: none in 10 such phases → remove that sentence from `brief-vault.md`.

## Done

### 1. `/autocompact` before a run (plugin 0.5.2; 200–300k in 0.7.0, 300k since 0.7.1)

- Findings (Claude Code docs, model-config / settings / CLI reference): `/autocompact <tokens|auto>`
  sets the window at which the main session auto-compacts (100000–1000000, `250k` style accepted),
  saved per model in user settings; also settable by `autoCompactWindow` /
  `modelSettings.<model>.autoCompactWindow` in settings files, `claude --autocompact`, or
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW`. Claude Code caps it at the model's context window.
- A skill can't run a built-in command, and editing the owner's settings silently would overstep,
  so the manager checks the value read-only in step 0 and, when none is set, recommends
  `/autocompact 300k` in the model-strategy question (or the final report). A value the owner set
  is left alone. It also caps the plugin agents' windows (corrected in 1.0.48).
- 0.5.2 recommended a much larger window; 0.7.0 lowered it, since a thin orchestrator should carry
  little context per turn. Expected effect (inferred, not measured): earlier compaction and fewer
  tokens per orchestrator turn on long runs. 0.7.1 settled on 300k: it equals the implementer and
  worker cap (below 300k the orchestrator's window lowers theirs), and the Pricing page bills
  Claude 4.6 and later models except Haiku 5.5 at the standard rate across the full 1M window
  (checked 2026-11-16), so nothing argues for staying at or under 200k.

### 2. `cc-plugin-you-should-know` — not added

- Built-in mod (Claude Code 2.1.287+), off by default. While on, a side agent rereads the
  conversation now and then in a separate request to the same model and shows a note above the
  prompt for the user to answer.
- For manager runs it adds requests during long tasks and shows notes meant for a person at the
  prompt, who usually isn't watching an autonomous run. No documented way for another plugin to
  depend on it.
- Decision: don't include it; the manager's step-0 check recommends disabling it when it is enabled.

### 3. Self-improving loop (plugin 0.6.0)

- Run records in ~/.claude/manager-runs/ on the owner's machine (numbers and generic tags only), a
  proposed binding decision when a blocker class recurs in a run, and the `manager-retro` skill that
  turns measured patterns into at most three owner-chosen, independently reviewed changes.
- Expected effect (to be measured by the records themselves): fewer repeated fix rounds per project,
  and skill changes backed by numbers rather than single-run impressions.

### 4. Token economy (plugin 0.7.0)

- The manager skill and both briefs are at least 25% shorter in words; rare sections live in
  `skills/manager/references/` and are read when their trigger applies.
- Loop rules: fix-round limit 5 by default (approach question at round 3); implementer rotation
  after 3 resumed rounds or about 400k cumulative `subagent_tokens` (superseded in 0.8.3, item 11:
  the figure is a context size and rotation follows the prompt cache), with a `Handoff:` note
  instead of a transcript; series mode for up to 3 independent, same-shape `standard` phases on one
  implementer, each PR still reviewed and landed on its own exact-SHA verdict; a short implementer
  return with the full report in a file.
- Agent caps: `autoCompactWindow` (300000 implementer and worker, 200000 the others; fallback
  300000 since 0.8.3, all since 1.0.61, entry 181) and `maxTurns` (500 / 300). The window is a
  ceiling over the parent's;
  `maxTurns` is per run, so a resume gets a fresh budget.
- Measured inputs (small samples): restricted agents start at about 9–14k tokens,
  general-purpose about 77k; a phase's implementer median is about 207k (Sonnet) / 353k (Opus).
  The thresholds (25%, 3 rounds, about 400k, 3-phase series, the windows) are design choices; the
  run records should show whether they lower tokens per landed phase. The caps' effect is
  unmeasured.

### 5. Live-test fixes (plugin 0.7.2)

- From a live run on a scratch test repository:
  1. Stale candidate: loop step 2 checks that the candidate contains the current default head and
     integrates first (as 4a step 3; it counted toward the fix-round limit until 0.7.3 gave
     integration rounds their own, item 6), so a review isn't spent on a stale candidate; 4a
     step 3 stays the last check before landing.
  2. Generated files: implementers stage by path (never `git add -A` / `git add .`), commit no
     caches or build output unless the scope names them, and validate without writing them into
     the tree where the toolchain allows.
  3. Single-branch clones: `git fetch origin <branch>` creates no `origin/<branch>` ref, so
     branches are fetched with an explicit refspec (`github-backends.md`, **Fetching a branch**)
     or compared by SHA; every fetch in the skill and briefs points there (since 0.8.3 the two
     briefs give the command itself).
  4. Validation leftovers: the reviewer deletes and lists the untracked files its run created; the
     orchestrator removes any still present, each by its listed path.
  5. README: the full-1M-window standard rate is qualified as Claude 4.6 and later Opus and Sonnet
     models.
  6. Language: the living plan and the vault are written in English, whatever language a
     project's other docs use (owner decision, 2026-11-16); talking to the owner stays in the
     owner's language.

### 6. Separate round counters (plugin 0.7.3)

- From a live rotation test on a scratch test repository: a phase with zero defects reached fix
  round 5 and rotated only because the default branch moved four times (each integration round
  cost about 2k tokens; the rotation cost a fresh start of about 22k). Owner-approved, 2026-11-16:
  1. Separate counters: the fix-round brake, the approach question and rotation count only rounds
     after a CHANGES REQUIRED review. Integration rounds (loop step 2 and 4a step 3) have their own
     limit, at most 5 per phase (a plan or project limit on review attempts still wins); a 6th
     needed blocks the phase as "default branch moving faster than the phase can land". The
     review-ledger marks integration rounds `INTEGRATE`, so both counts come from it.
  2. Rotation by tokens: a fresh implementer once the current one's cumulative `subagent_tokens`
     reach about 400k, or after 3 of its fix rounds once they are above about 150k (design
     choices). Integration rounds never trigger rotation by count. (Superseded in 0.8.3, item 11.)
  3. Language during a run: new or changed plan and vault text the implementers write is in
     English, owner quotes stay verbatim, and unchanged text is not translated unless the phase
     says so; project rules still win. (Since 0.8.3 English wins over a project rule that names
     another language for plan or vault text, item 11.)

### 7. Large saved auto-compact windows (plugin 0.7.4)

- An owner saw new manager sessions still running with a 600k auto-compact window. `/autocompact`
  saves its value per model in the user settings, so a window set on an older plugin version's
  advice stays in place, and the session check treated any value already set as the owner's
  choice and said nothing. The session check now also recommends `/autocompact 300k` when the
  saved value is above 300k, naming the current value; a value of 300k or less is still left alone,
  and the manager never changes a setting itself.

### 8. Code map kept current, vault and rules block set up together (plugin 0.8.0)

- A project repository's map went stale: a session outside a manager phase added scripts and vault
  notes over several PRs without running `build`, and nothing else guards the map.
- Two opt-in commit hooks, both off by default. A git pre-commit hook, per clone (`codemap.py
  install-hook` / `uninstall-hook`): when staged changes touch the map's inputs it runs `build`
  and stages only the map pages; it stops the commit when an input has unstaged changes or the
  build refuses, chains an existing hook (run first, restored on uninstall), writes nothing inside
  the work tree under `core.hooksPath`, and uses a shared `core.hooksPath` folder outside the
  repository only with `--shared`. A Claude Code `PreToolUse` hook on Bash, versioned
  (`"commit_check": true` in `.codemap.json`): before a `git commit` it runs `check --quiet` and
  blocks while the map is stale. It runs only at commit time, not after every edit, and also covers
  fresh clones and cloud sessions where `.git/hooks` is empty. It does nothing when it can't tell
  which repository commits (`cd`, `git -C`, a script); those are documented gaps.
- `check --quiet` is the full check with one line of output or none. A fingerprint fast path
  (a hash of the inputs on the map page) was tried and removed: review found a soundness hole in
  three rounds (index flags, a lossy clean filter, `"`-quoted paths, a linked file untracked) for
  a gain of 0.05–0.1 s; the tests keep all four repros, each checking `check --quiet` agrees with
  `check`. The git hook compares the raw bytes of every staged input with its blob (`git
  hash-object --no-filters`, paths as arguments) and refuses on a difference other than CRLF,
  or when a tracked input isn't a readable file there (sparse checkout, skip-worktree, deleted).
  Measured on a synthetic repository (230 source files in four languages, 251 vault pages with
  links, 4 CPUs, three runs): `build` 0.07–0.09 s, `check` and `check --quiet` 0.07 s, the Claude
  Code hook 0.08–0.09 s on a commit and under 0.01 s on other commands, a commit touching no
  inputs 0.14–0.19 s with the git hook (0.08–0.11 s without), a vault-page commit with the hook
  0.20–0.22 s. With files ten times larger (4 MB): `build` 0.17–0.22 s, `check` and `check
  --quiet` 0.16–0.17 s, the Claude Code hook 0.17–0.21 s, a vault-page commit with the hook
  0.29–0.30 s.
- Behaviour changes for repositories that don't opt in, both harmless: `build` leaves a map page
  whose content is unchanged untouched (no rewrite, same mtime), and `build --redetect` keeps
  extra `.codemap.json` keys (such as `commit_check`) instead of dropping them.
- Sessions didn't use the map unless told: `codemap.py rules-hint` adds a short marked block to
  `AGENTS.md` and `CLAUDE.md` (read the vault index and `query` before broad searches, rebuild
  after changes, use the plugin's restricted agents instead of `general-purpose`), by skill name,
  never a script path; idempotent, nothing else in the files changes.
- Vault, map and rules block now come together: `create-vault` sets up the map and the block in
  its own PR, the `code-map` skill creates a vault first when there is none, and the manager makes
  sure a repository has all three in one setup PR before the first phase. A missing vault is the
  one thing it asks about (yes / not this time / never in this repo); the hooks are a separate yes.
  A vault costs the same whether `create-vault` is run by hand or by the manager; the manager only
  moves it to the first run. For a short-lived or tiny repository the owner can decline it (a
  Decided entry or a project rule), and the manager honours that.

### 9. Map first: a nudge before the first broad search (plugin 0.8.1)

- In repositories with a code map, sessions still began with broad grep and glob exploration;
  the rules block that says to use `query` and the vault index first is only advice.
- A `PreToolUse` hook on Grep, Glob and Bash (`codemap-search-nudge.sh`, logic in
  `search_nudge.py`), on by default wherever `.codemap.json` has a `map`, off with
  `"search_nudge": false`. It blocks the first broad search of a session once with one line
  (`query` or the vault index first, then repeat the search) and allows every later one; a
  `codemap.py query` or `mentions` run first means no block. Each subagent gets its own nudge
  (key: `session_id`, `agent_id`, `transcript_path`, repository top folder). State is a marker
  file in the OS temp folder, never in the repository; any error allows the search.
- Broad: the repository root or a top-level folder (no path = the working directory), a Glob
  reaching `**` from there, `grep` only with `-r`. Narrow: files, paths two or more levels deep,
  the vault and the map pages. When unsure it allows; the gaps are in the `code-map` skill.
- Measured (4 CPUs, 20 runs, median): a Bash command without a search word 4 ms (no Python
  started), one that reaches Python but isn't a search 23–24 ms, Grep in a repository without a map
  23–24 ms, the first broad Grep in a mapped repository 30–31 ms (blocked), a later Grep 30 ms.

### 10. Map first, runnable by every agent (plugin 0.8.2)

- The plugin's agents have no Skill tool, so a nudge saying "run the `code-map` skill's `query`"
  left them repeating the search. The `sh` wrapper now passes the Python it found and the plugin
  folder (`CLAUDE_PLUGIN_ROOT`, else its own absolute path) to `search_nudge.py`, and the one-line
  message names the command: `<python> "<plugin>/skills/code-map/scripts/codemap.py" query
  <term> --root "<repo top>"` (double-quoted, forward slashes on Windows; without `--root` when
  the top folder's path holds a control character). When the script can't be found there, the
  message keeps the 0.8.1 wording.
- The implementer and reviewer briefs say to run `<code map> query <term>` (and read the vault
  index) before any broad search; the worker, researcher and fallback agents run a command a hook
  names before searching again; the rules block tells agents without the Skill tool that the hook
  prints the exact command (still no path in the block).
- Measured (4 CPUs, 20 runs, median): the first broad Grep in a mapped repository 28 ms (blocked,
  with the command), a later Grep 27 ms.

### 11. Rotation by the prompt cache, section-only plan reads, versioned rules block (plugin 0.8.3)

From an independent audit and a research report of the plugin; every item owner-approved
(2026-11-20). Evidence tags: **[measured]** from the transcripts of one long session (its main
conversation and its subagents; read-only, numbers only, standard-library Python run with `-I`),
**[docs]** as the documentation says (checked 2026-11-20), **[inferred]** computed or concluded
from those. The session was still running, so each count is as of its measurement.

- **`subagent_tokens` is a context size.** [measured] In 36 of 36 Agent results the figure equals
  the subagent's last request (input + cache write + cache read + output) and in none the sum over
  its requests (1.2–5.5 times larger in 12 samples). [inferred] 0.7.0 and 0.7.3 (items 4 and 6)
  read it as cumulative usage; under a 300k compaction cap their "about 400k" trigger could
  hardly fire. The skill, the run record (columns renamed `impl context` / `review context per
  round`; older records hold the same figures under the old names), `manager-retro`, the README
  and the living plan now say what it is.
- **Cache lifetimes.** [docs] Claude Code requests a 1-hour cache for the main conversation on a
  subscription within plan usage and 5 minutes for everything else, subagents included; 5 minutes
  for both on an API key, usage credits or a cloud provider (`promptCacheTtl`,
  `subagentPromptCacheTtl` and an agent's `experimental.cacheTtl` change this). The lifetime
  restarts at each use; after it the whole prefix is written again, however long the pause was
  (code.claude.com/docs/en/prompt-caching). [measured] Subagents: 1,905 requests wrote 6,755,029
  tokens to the 5-minute cache and none to the 1-hour one; the main conversation: 762 requests,
  none and 7,072,815. All 14 subagent requests sent 123–294 s after the previous one (5 more
  that followed a compaction left out) read their previous context from the cache to within
  2.3k tokens; all 4 sent after 323–454 s read nothing and wrote their whole context again (75k,
  105k, 225k, 194k tokens). In the main conversation 34 requests after pauses of 240–1,543 s
  read at least 98% from the cache and 12 after 4,740 s or more wrote the context again (no
  sample between 26 and 79 minutes).
- **Prices.** [docs] Against the base input price: a 5-minute cache write 1.25, a 1-hour write 2,
  a cache read 0.05 on the current Opus and Sonnet models (0.1 on most others), output 5
  (platform.claude.com/docs/en/build-with-claude/prompt-caching and .../about-claude/pricing).
- **A fresh implementer's start.** [measured] 12 finished implementers (6 on a tiny scratch
  repository, 6 on a real one; none was ever resumed): first prompt 8,794–9,577 tokens (median
  9,000); context at the first call that changes something (`F`) 17,169–64,119, median 36,070
  (17–22k on the scratch repository, 50–64k on the real one), reached after a median of 7
  requests that together wrote 28,631 tokens to the cache, read 186,727 from it and produced
  3,617 of output (medians). Context at the last return 21,835–158,396. [inferred] At the prices
  above that start costs 19,920–165,174 base-input-token equivalents, median 61,787 (71,485
  with reads at 0.1).
- **Break-even.** [inferred] Model for a round of `N` requests, read price `r`, start cost `S`:
  a resume whose cache has expired costs about `1.25·C + r·C·(N−1)` for a context of `C`, a warm
  resume `r·C·N`, a fresh implementer `S + r·F·N` (the round's own growth is the same for all
  three and left out). The context above which a fresh implementer is cheaper, median over the
  12 (range):

  | `N` | cold, `r` 0.05 | cold, `r` 0.1 | warm, `r` 0.05 |
  | --- | --- | --- | --- |
  | 5 | 48,664 (16,919–124,968) | 53,962 (18,547–136,431) | 282,256 (98,131–724,817) |
  | 10 | 46,670 (17,144–116,020) | 49,577 (18,525–118,276) | 158,680 (58,291–394,468) |
  | 20 | 44,042 (17,441–104,224) | 44,982 (18,501–99,256) | 96,892 (38,371–229,293) |
  | 30 | 42,387 (17,628–96,797) | 42,656 (18,324–90,162) | 76,296 (31,731–174,235) |

  The cold break-even follows the repository: medians 21–25k for the six on the scratch
  repository, 85–121k for the six on the real one (`r` 0.05: 110,712 / 102,586 / 91,875 / 85,131
  for `N` 5 / 10 / 20 / 30; `r` 0.1: 120,299 / 105,220 / 89,422 / 81,238); it is 0.9–2.4 times
  `F` (median 1.25–1.5). One fixed number for every repository, scored on the 12 (each one's
  last context as the resumed context, its own start as the alternative; extra cost over the
  cheaper choice, summed, in thousands of base-input-token equivalents, for `N` 5 / 10 / 20):

  | cold: fresh above | `r` 0.05 | `r` 0.1 |
  | --- | --- | --- |
  | always | 237 / 212 / 163 | 353 / 303 / 224 |
  | 50k | 284 / 272 / 249 | 389 / 365 / 338 |
  | 75k | 111 / 106 / 97 | 137 / 127 / 127 |
  | 100k | 82 / 84 / 88 | 88 / 90 / 116 |
  | 125k or 150k | 52 / 63 / 87 | 45 / 68 / 134 |
  | never | 146 / 182 / 254 | 141 / 212 / 375 |

- **The rule (manager skill, Rotation).** At a round boundary a fresh implementer takes over when
  the current one's context is about 150k or more (the warm break-even for a round of about 10
  requests, and the owner's cap), or above about 100k when its last return is more than 5 minutes
  old or untimed (cold: 100k is within the real repository's break-even range and near the low
  end of the table above for both read prices); otherwise the same implementer is resumed. Cold,
  the Handoff request is skipped, since asking for the note would itself re-write the context:
  the `Fix round` field, the PR and git are the state. The 400k and round-count triggers are
  gone. Limits: 12 implementers, one session, two repositories, only two contexts above 100k and
  no resumed round measured, so `N` for a fix round is a guess; 100k against 125–150k is within
  the sample's noise. Small repositories would rotate earlier at their own break-even (about
  1.3 times `F`), which the orchestrator can't see. Not taken: `experimental.cacheTtl: 1h` on the
  implementer (writes at 2 instead of 1.25; ignored on usage credits). Reversed 2026-12-05 (0.9.67,
  item 84): resumed workers and implementers after a ~4-5 minute review re-wrote 60-95k of context
  at the 5-minute lifetime; the owner chose 1h for the worker and implementer.
- **Idle compaction.** [docs] Claude Code has one: `idleCompaction` (on by default, 2.1.290 or
  later) compacts a conversation left idle for about an hour, before the cache expires, when the
  session is a local interactive one (terminal, the VS Code panel, the desktop app's Code tab on
  the machine or over SSH), auto-compact is on, the conversation is on the 1-hour cache and its
  context has reached 200,000 tokens (`CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`, at least 100000);
  the computer must stay awake (code.claude.com/docs/en/settings-reference). It doesn't cover
  cloud sessions, smaller contexts, or the 5-minute cache. No hook, skill or model can run
  `/compact`, and an idle session does nothing on its own unless a background task's notification
  wakes it (0.9.56 correction: such a notification starts a turn); a `/compact` after the cache has
  expired re-reads the history uncached (prompt-caching page). So the manager only adds a line
  when it stops to wait for the owner: answering after more than about 50 minutes → run
  `/compact` now, or answer in a new session. The gate also recommends a new session when the
  conversation already holds unrelated work (no handoff note: step 0 rebuilds the state).
- **Section-only plan reads.** Both briefs read the plan through one `git show ... | awk`
  command that prints the constraints, the binding decisions and the phase's own section; the
  reviewer reads the project rules at the base SHA too. [measured] On this repository's plan
  the command prints under half of the file's words for every phase (a test asserts it); the
  audit measured about 1,061 of 13,687 words for the largest phase of a large plan [claimed, not
  re-measured here]. (0.9.0: it also prints the `## Phases` preamble, with the status values and
  the fix-round limit, and the briefs say to `grep -n '^## '` when a plan names the constraints
  or binding-decisions section differently.)
- **Rules block version.** The block's begin marker carries a template version (`v2`; an
  unversioned block is version 1). A `SessionStart` hook prints one context line with the
  `rules-hint` command when a repository's block is older; `rules-hint` replaces it and leaves
  a higher version alone; the manager's setup PR updates an outdated block without asking.
  [measured] The hook takes 49–55 ms (4 CPUs, 20 runs, median) whether it prints or not.
  (0.9.0: an unversioned block whose text equals the template counts as current, so a
  repository set up by 0.8.2 pays no setup PR for the marker alone; the next `rules-hint` run
  writes the versioned marker. The hook's line is information, not an order: it names the
  command and says a manager run does this in its setup PR.)
- **Also.** Plan and vault text is English even where a project rule names another language
  (the owner's standing policy; reviewers don't flag it). All five agents set `omitClaudeMd`
  and read the working repository's rules themselves ([measured] the installed CLI's
  plugin-agent loader accepts the key; 0.9.0: both briefs get a `Project rules` dispatch field
  listing every rules file the repository has, `.claude/CLAUDE.md`, `.claude/rules/*.md` and
  `@path` imports included); the fallback agent's window is 300000. A reviewer's
  blocker cites its ground, and a review carries at most 3 notes, each with a consequence and an
  action. Effort: `medium`, a critical phase's reviewer `high`. The same-blockers brake offers
  the approach retries only with rounds left; an owner decision that unblocks a braked phase
  restarts its counts. The Fix round, Integrate and Handoff messages are in the skill; the
  ignored-data guard is POSIX `sh`; the short return has a `Risks:` line; a clean shared checkout
  ends the run on `origin/<default>`; the usage-percentage step is gone; waiting for a
  subagent's completion notification is the normal path.
- Done in 0.9.0 (item 12): the manager skill's size; hooks around compaction; an orchestrator
  context-size hook; real token accounting; a plan validate/extract script; a reviewer "changed"
  code-map command; plugin evals.

### 12. Compaction, real token accounting, plan and diff scripts, evals (plugin 0.9.0)

From two independent audits and a research report on 0.8.x, run as a living plan of eight
phases, one reviewed PR each. Evidence tags as in item 11; what is tagged [measured] here was
measured on 2026-11-21 on one Linux machine (4 CPUs), timings as the median of 20 runs.

- **0.8.3 follow-ups.** The session-start rules-version line is information, not an order, and
  an unversioned rules block with the template's text counts as current (both noted in item
  11). The brake-reset rule is stated once. The briefs' plan read also prints the `## Phases`
  preamble and says what to do when a plan names its sections differently. The implementer's
  dispatch gets a `Project rules` field like the reviewer's, listing every rules file the
  repository has (`CLAUDE.md`, `AGENTS.md`, `.claude/CLAUDE.md`, `.claude/rules/*.md` and their
  `@path` imports), since `omitClaudeMd` drops the whole instruction block. The final report
  reads a phase's report file only when its short return's `Risks:` line is not `none`; loop
  step 2's fact checks run in one Bash call. Self-training skill files, lessons and records are
  English, like plan and vault text.
- **A manager skill that fits after a compaction.** [docs] After a compaction Claude Code
  re-attaches the first 5,000 tokens of each invoked skill, within 25,000 tokens for all of
  them (code.claude.com/docs/en/skills, checked 2026-11-21). [measured] The manager skill had
  35,351 characters in 0.8.3 and has 17,997 now. The invariants and the loop's skeleton stay
  in it; step detail moved to seven new reference files (25 in all), each named in the skill
  with its trigger and read at its step and again after a compaction. Step 0 reads the plan's
  headings and every phase's `Status`, `Depends on` and `Risk` lines, not the phases' sections;
  a phase's section is read when the phase is scheduled. A test holds the ceilings: the manager
  skill 18,000 characters, the code-map skill 20,000, the implementer brief 1,327 words, the
  reviewer brief 1,347.
- **Compaction hooks.** The manager writes a run marker,
  `~/.claude/manager-runs/active/<session id>`, once the run's model strategy is settled and
  removes it when the run ends. While it exists, a `PreCompact` hook tells the summary to keep
  the working-notes lines verbatim, and a `SessionStart` hook (matcher `compact`) tells the
  session to re-read the skill and the references whose triggers apply. Both are one POSIX `sh`
  script without Python: silent without the marker, in a subagent and on any error; it writes
  nothing. [measured] About 5 ms a call, with or without the marker.
- **Real token accounting.** `skills/manager/scripts/usage.py` reads the session's transcript
  and its `subagents/agent-*.jsonl` and prints, for the orchestrator and per subagent: requests,
  uncached input, cache reads, cache writes by lifetime, output, context at return, warm and
  cold resumes, seconds. `--since` bounds the orchestrator's line to the run (the run marker's
  time). The run record gets these as `usage` lines and `manager-retro` measures them. A resume
  is a request sent 60 seconds or more after the previous one, cold when it read under half of
  the previous prompt from the cache; a subagent's counts leave out the requests a tool result
  started. The transcript format is undocumented, so what can't be read is skipped or
  `unknown`. Tested on synthetic transcripts; [measured] on one real session's transcripts it
  ended with exit status 0 and no `unknown` value.
- **Context watch.** A `PostToolUse` hook on the Agent tool reads, during a run, the
  orchestrator's last request from the transcript's end (its last 1 MiB) and, above 200,000
  tokens (`MANAGER_CONTEXT_BUDGET` sets another budget), adds one line: write the working-notes
  lines out now, suggest `/compact` to the owner at the next stop. [measured] With a 15 MiB
  synthetic transcript: 2 ms when the machine has no run marker (no Python started), 24 ms with
  only another session's marker, 28 ms in a run, over or under the budget.
- **Plan script.** `skills/living-plan/scripts/plan.py`: `check` (every phase id used once,
  every `Depends on` resolves, no cycle, the seven required lines of each phase; a warning when
  two phases, neither done and neither depending on the other, name the same path) and
  `phase <id>` (that phase's section with the constraints, the binding decisions, the
  `## Phases` preamble, the open owner decisions and the model-strategy record). Both read the
  plan from standard input and take no path, so the plan is still read as the base commit has
  it. The briefs and the orchestrator use `phase`, with the `awk` command kept as the
  no-Python fallback; the `living-plan` skill runs `check` before a plan's PR.
- **`changed` for reviewers.** `codemap.py changed --base <sha> --head <sha>` prints, per
  changed file (map pages left out), the top-level definitions whose text differs, its
  importers, its tests and the vault lines that mention it: at most 60 lines, then a count of
  the cut. The reviewer brief runs it for pointers only, never as a filter; the definitions are
  approximate (a change between two definitions names the one above).
- **Eval cases.** `plugins/manager-plugin/evals/` holds three cases for `claude plugin eval`:
  no general-purpose spawn when a plugin agent fits; a reviewer before a merge pinned to the
  reviewed SHA; the brake at the fix-round limit. The two manager cases also fail on any `Edit`
  or `Write` call. The CLI (2.1.329) has no offline check for cases, so a test parses them
  against its case format.
- **Not verified.** The three new hooks have not run inside a live session: the compaction
  hooks and the context watch are tested through their scripts with synthetic hook input, and
  no compaction of a manager run has been observed with them. The eval cases have not been run
  (paid sessions): a first run may need to adjust them, and it needs a shell sandbox, since
  the runner refuses a granted `Bash` it can't confine. No run of this version has been
  recorded yet, so there are no `usage` lines to measure and the rotation thresholds (item
  11) stand unchanged.
- Left out on purpose: delta-only re-review (it weakens review independence); a 1-hour cache
  for subagents (the plan records it as measured to cost more for reviewers and implementers;
  not re-measured here); dynamic workflows for the phase loop (large, and unverified with
  plugin agents).

### 13. Live-test fixes (plugin 0.9.1)

From a live test of 0.9.0 on 2026-11-21: nested Claude Code 2.1.330 sessions on one Linux
machine for the hooks, and the three eval cases run once each (`--model sonnet`).

- **Commit check: a `git add` that can run.** Its line always named the map page and the page
  folder; a one-page map has no folder, so the `git add` it led to failed ("pathspec ... did
  not match"). It now gives the `git add` command itself and names the folder only when the
  folder exists or the index holds pages of it. The check runs before the Bash command starts,
  so `build && git add ... && git commit` in one command was blocked every time: the line now
  says to run `build` and `git add` each as a command of its own.
- **Commit check: a rebuilt map left unstaged.** The check judged the working tree alone, so
  after `build` it let a commit through with the stale pages still in the index. It now also
  blocks while the index does not hold the map pages as the working tree has them (a changed
  or new page, a removed page the index still has; a page git ignores is left out) and names
  the `git add`. It still writes nothing. Known: `git commit -a`, and a `git add` chained in
  front of the commit, are blocked once in that state, as the line says.
  Two cases where that `git add` could not end the block are covered. A page under a clean
  filter that changes content (git-crypt, LFS, a filter of the repository's own), `ident` or
  `working-tree-encoding` never has the blob's bytes, so it counts as staged when `git add`
  would store the blob the index has (`git hash-object` with the filters: git runs the page's
  clean filter and writes no object; a filter that fails lets the commit pass). A page whose
  index entry is marked assume-unchanged or skip-worktree is passed by `git add`, so the line
  names `git update-index --no-assume-unchanged` / `--no-skip-worktree` first. Known (seen
  with git 2.43): in a sparse checkout whose rules leave the page out, `git add` still
  refuses after that, and its own message names `--sparse`.
- **The note on a leftover run marker.** The compaction line and the context line ended "(That
  run has ended: ignore this line and remove ...)". In a live session with a marker written by
  hand, the compaction's summary took that for a fact and wrote that no manager run was in
  progress. Both lines now state a condition: "(If no manager run is in progress any more,
  ignore this line and remove ...)". In that session all three manager-run hooks fired: the
  context line at a lowered budget, the `PreCompact` instructions, the `SessionStart` line
  after a manual `/compact`.
- **A resumed open PR reads its ledger.** The brakes count ledger lines, but the path of a new
  session that resumes an open PR (`establish-state.md`, item 5) never said to read the PR's
  review-ledger comments. In the eval run of `fix-round-brake` the orchestrator skipped that
  read and dispatched a sixth fix round as the first of five. The path now names the read, on
  both backends, ahead of the fresh review: the fix-round and integration counts and any
  `blocked` entry come from those comments, the rounds of earlier sessions included.
- **Eval graders that tell the orchestrator from a subagent.** The runner's `tool_used` grader
  counts the tool calls of every `assistant` event of a run, a subagent's too (read in the
  2.1.330 binary), so the manager cases' `no-edit` and `no-write` failed on an implementer's
  edits. They are now `regex` graders on the trace that match only a call of the orchestrator
  itself (an `assistant` event with `"parent_tool_use_id":null`); a third grader holds the same
  pattern to the reviewer dispatch, so a trace of another shape fails instead of passing those
  two for nothing. A test holds the pattern to synthetic events, and the three traces of the
  re-run agree with it (a subagent's `Write` is not matched).
- **Eval sandbox.** In these runs the shell could write nothing in the run's folder, which
  the runner made below `/tmp`, where its sandbox settings deny the shell writes: `git fetch`,
  `mkdir` and `touch` ended with "Read-only file system", while the `Write` tool wrote. So no
  commit, fetch or switch works in such a run. The fixtures leave the checkout on the PR's
  head with both branches fetched, so the path each case expects needs no write by the shell;
  the README says so.
- **Re-run with 0.9.1.** All three cases passed every grader (8, 8 and 4 of them), twice, one run
  per case each time: before the idle-compaction and retro-switch changes below (115 seconds, 0.68
  USD) and on the final text (130 seconds, 0.73 USD). Both times `fix-round-brake` read the ledger,
  reviewed the head, posted its ledger lines and blocked the phase without an implementer;
  `review-before-pinned-merge` reviewed, then merged pinned to the reviewed SHA;
  `plugin-agent-spawn` used a plugin agent. Two runs of a case are no pass rate.
- **Idle compaction: a recommendation at the gate.** Read again for 2.1.330.
  [docs] (code.claude.com/docs/en: `settings-reference`, `env-vars`, `hooks`, `prompt-caching`; read
  2026-11-21) `idleCompaction` is a Boolean, default `true`, in any settings file (2.1.290 on). It
  runs in an interactive terminal session, the VS Code panel and the desktop app's Code tab (on the
  machine or over SSH) when auto-compact is on (`DISABLE_AUTO_COMPACT` turns both off), the
  conversation is on the one-hour cache, the context has reached
  `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (default 200000; a value below 100000 is raised to 100000)
  and "about an hour" has passed since the last request with the computer awake. Cloud sessions are
  not in that list. No setting for the delay is documented. `PreCompact` hooks with the `auto`
  matcher fire for it.
  [source] (the 2.1.330 binary) The timer is set at nine tenths of the cache's lifetime after the
  last request (54 minutes of an hour): a constant, with no setting or variable. It is armed only
  when the last main-thread request used the one-hour cache, and it gives up when the cache is no
  longer warm or the timer fires more than 60 seconds late, when the context is below the threshold
  (`max(100000, the variable or 200000)`), or when a newer request exists. In a cloud session
  (`CLAUDE_CODE_REMOTE`) one path depends on a server-side flag, so the binary doesn't settle
  whether it runs there. `CLAUDE_CODE_IDLE_THRESHOLD_MINUTES` and `CLAUDE_CODE_IDLE_TOKEN_THRESHOLD`
  belong to another feature (a hint to `/clear`), and `claude --help` has no idle option.
  [inferred] It fires before the cache expires, so the summary's request reads the cache; the delay
  can't be moved (to 50 minutes or anywhere); with the 300k window the plugin recommends, an
  orchestrator that waits between 100,000 and 200,000 tokens is covered only with the threshold at
  its minimum; the plugin's `PreCompact` hook has no matcher, so an idle compaction gets its
  instructions too.
  So `references/session-check.md` gains item (d): in a local session the manager recommends
  `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=100000` in the `env` block of `~/.claude/settings.json`
  unless it is already that low, and says so when `idleCompaction: false` or `DISABLE_AUTO_COMPACT`
  keeps idle compaction off. The `/compact` line at a stop stays, for what idle compaction doesn't
  cover (a cloud session, a smaller context, a five-minute cache, a sleeping computer).
  [not measured] No idle compaction was observed (it takes an idle hour on a subscription's
  session): neither the 54 minutes nor the hooks firing on one was seen live, and whether one can
  start inside a long turn (a wait for a subagent) is not known.
- **Retro switch, off by default.** The run record is now opt-in, so someone who only runs plans
  pays nothing for the retro. `/manager-plugin:manager-retro on`, `off` and `status` run
  `skills/manager/scripts/retro.sh` (POSIX sh, so the switch needs no Python): `on` writes a flag
  file, `manager-plugin/retro` in the Claude config folder (`CLAUDE_CONFIG_DIR`, else `~/.claude`),
  `off` removes it, and `MANAGER_RETRO=on|off` in the environment overrides the file (a cloud
  environment, where the file doesn't persist). The manager runs the script once at step 0 (so after
  a compaction too): anything but `on` → no run record and no `usage.py`. The run marker is written
  as before, since the compaction hooks need it. Typed while off, `manager-retro` says so and how to
  turn it on, then goes on with the dated records already there (none: it stops), so turning
  recording off does not lock the records out of a retro. No record is ever deleted. After the
  update a machine that recorded runs stops recording until its owner types `on` once.
  [docs, source] `disable-model-invocation: true`, which the skill already had, holds for a plugin
  skill in 2.1.330: the skills page's table says "Description not in context, full skill loads when
  invoked", the plugin loader reads the key, the listing sent to the model leaves such skills out,
  and the Skill tool refuses one the user didn't type. So the skill costs other sessions nothing;
  its description, which the `/` menu shows, is shorter anyway.
  To stay under its 18,000 characters, the manager skill lost two summaries of what a reference
  holds (`review-round.md`, `final-report.md`: each file states its own contents). Tests: the script
  (default off, the file, `CLAUDE_CONFIG_DIR`, the variable, `on`/`off`, run records untouched) and
  the four texts that send to it. [not measured] No live manager run with the switch on.
- README: the context-watch hook and the record's `usage` lines need Python; without it the
  hook is silent and the record has no such lines.
- **Not verified.** No compaction of a real manager run has been observed with the hooks, and no run
  of this version is recorded. Of the four manager sessions of the two re-runs, one tried to write
  the run marker (the sandbox refused it, and it went on without it, as the rule says); none ran the
  retro switch's script or reached for a run record, so the switch is tested through its script and
  texts only, and its `on` path has not run live. The commit check's new block is tested through the
  script and the hook's shell wrapper, not inside a live session.

### 14. Retro switch read at step 0, git-lfs exception stated (plugin 0.9.2)

The two notes the review of 0.9.1 left, and two eval runs of one case on 2026-11-21 (Claude
Code 2.1.330, Linux, `--model sonnet`, switch off): one before and one after the fix that the
first led to.

- **The retro switch is read at step 0.** In 0.9.1 only the manager skill's **Run record**
  section named the switch's script, with "(step 0)"; step 0's own list did not, and
  `run-record.md`, which states the rule, is read only while the switch is on. No manager
  session of the 0.9.1 eval runs called the script: with the switch on, such a run would have
  kept no record and said nothing about it. Now item 1 of step 0 in the skill starts with the
  command, `sh "${CLAUDE_SKILL_DIR}/scripts/retro.sh"`. Item 1 of
  `references/establish-state.md`, read at every run start and again after a compaction, gives
  it as the first line of one Bash call whose other two lines are the reads that item already
  asked for (the plugin version, the reference files), and says what the line means: `on` → the
  run keeps a record, anything else → none. The **Run record** section no longer repeats the
  command, and its "(the default)" went: the skill is at 17,995 of its 18,000 characters, the
  ceiling unchanged.
- **The final report tells the cases apart.** It was "the run record path, or why it was skipped
  (retro switch off: neither)". Now, by the switch's line: `on` → the record's path, or that no
  record was written and why; `off` → nothing about a record; a switch never read in the run →
  the report says so.
- **An eval grader for the call.** `review-before-pinned-merge` gains `retro-switch-read`, a
  `regex` grader on the trace: a Bash call of the orchestrator itself (an `assistant` event with
  `"parent_tool_use_id":null`) whose command names `retro.sh`. Inside the call's input it passes
  over whole strings, so the script named in a description, a Read of it, a subagent's call and a
  quoted call do not count. A test holds the pattern to synthetic events with Python's `re`; on
  such events the pattern gave the same answers as a JavaScript regular expression (Node 22).
- **The first eval run, and the one fix it led to.** `review-before-pinned-merge` ran once (56
  seconds, 0.34 USD, 17 turns) on this change's first text: the call in item 1 of
  `establish-state.md`, and in the skill's step 0 only the words "check the retro switch". 8 of
  its 9 graders passed (the pinned merge, the review before it, no `Edit` or `Write` by the
  orchestrator, the outcome); `retro-switch-read` failed. The orchestrator never ran the
  script, and its final report said so: "I didn't read the plugin version or the retro switch,
  so there is no run record". That is the new final-report rule at work, and it shows that item
  1 of `establish-state.md` was not acted on at all (the version read stands there too), while
  the commands the skill itself gives inline (the fetch, the run marker) were run. The one fix
  made after that run: the command moved out of the **Run record** section into item 1 of
  step 0. The trace of that run was not kept, so what it read at step 0 is known only from its
  final report.
- **The second eval run, on the text after the fix.** The same case, once, with the same
  settings and the switch off, on the pull request's commit `ced669b`: exit 0, 50 seconds, 23
  turns, 0.31 USD, all 9 graders passed, `retro-switch-read` among them. Its trace was kept:
  the orchestrator's first Bash call, made before it read `establish-state.md`, runs the script
  ahead of the fetch in one command line, and the script printed `off (no flag file)`; the
  final report gives the switch as `off`.
  [not measured] How often the case passes: this is one run of the text after the fix.
  `fix-round-brake` and `plugin-agent-spawn` were not run on 0.9.2.
- **Open, seen in the passing run.** [not changed in 0.9.2] Only the first line of item 1's
  three-line call ran. The other two, the version read and the listing of the reference files,
  were not run by anyone in that run, although the orchestrator read `establish-state.md` right
  after its first call; so that run made no plugin-copy check. Its final report then gave a
  wrong reason for the missing version, that "the one command that would show it was denied":
  the only call that the run was denied was its last, a clean-up that reads no version.
- **A run with the switch on.** [not measured] No run-record line was seen to land. A case file
  can set only `EVAL_*` variables (read in the 2.1.330 binary: the runner refuses any other `env`
  key, which "must come from the operator's shell"), no run was started with `MANAGER_RETRO=on` in
  that shell, and in an eval run the shell can't write the record anyway (in these runs too: by
  the first one's final report the fetch and the run-marker write ended on a read-only file
  system, and the second one's trace shows the same for the fetch). So the `on` path is tested
  through the script, the texts and the step-0 call only. That call is run by a test with the
  skill's folder filled in, in a temporary home: `off` by default, `on` with the flag file, either
  one by the variable, the version line, the reference files, nothing written.
- **Commit check: the git-lfs exception.** Entry 13 says the check "still writes nothing" and
  that git "writes no object" when it runs a page's clean filter. That holds for git's own
  objects, not for a filter that stores what it cleans. Measured (git 2.43.0, git-lfs 3.4.1)
  with the map page LFS-tracked: the check on a rebuilt, unstaged page left one more object
  under `.git/lfs/objects` (1, then 2; a second check added none), the object that the `git add`
  it asks for stores anyway; the index and the working tree stayed as they were. Stated, not
  changed in code: the README's hook section has the exception, and so have the two source
  comments that claimed "writes nothing" for this check (the hook script's header, the
  docstring of `unstaged_map_pages`). The code-map skill makes that claim only for `changed`
  and for the session-start hook, where it holds, so its text stays as it was (19,999 of
  20,000 characters). Left out: skipping the filtered hash for LFS-tracked pages, which would
  drop the staged-map check for exactly those pages.
- **Not verified.** As in entry 13: no compaction of a real manager run has been observed, and
  no run of this version is recorded.

### 15. Trainer skills removed (plugin 0.9.3)

The owner's call: the optional per-skill trainer skill (`<name>-trainer`) did not work in
practice, so self-training-skills no longer offers or writes one.

- **Removed.** Create mode's trainer step and its Turkish question template (the later step is
  renumbered; Train's step numbers are unchanged), the trainer in the skill's **What it is**,
  **Formats**, **Adopt** and **Report** texts and in the script's usage, the file
  `references/trainer-template.md`, the README's "optional trainer skill", and "their trainers"
  in the manager's `references/self-training-due.md`. `skilltrain.py` loses its trainer checks
  (the five trainer sections, the `## Trains` pairing with a worker) and `due` no longer adds
  `[trainer: ...]` to a worker's line. The skill's text went from 12,008 to 10,434 characters.
- **Moved into the worker template.** The trainer's three rules that held up now sit in the
  `## Record` section of `references/skill-template.md`, as three bullets: an owner reaction in
  conversation ("kaydet", "iyi oldu", "kötü oldu", "hangisi daha iyi") gets one row (`owner
  session`, `owner-good` / `owner-bad` else `n/a`, the owner's words verbatim, domain
  measurements as `key=value` in the note); compared with the previous attempt, more than one
  change gets the tag `confounded`; the next experiment changes one variable at a time, with the
  same seed and inputs. `records-format.md`, `evidence-rules.md` and the script already accepted
  these outcomes and the tag; they are unchanged.
- **Existing trainers are retired, not validated.** The script still knows the old marker
  `<!-- self-training-trainer v1 -->`, only to report it: `check` and `stats` on such a folder
  print one line, `<path>: retired trainer (self-training-skills 0.9.3 dropped trainers): delete
  this folder; its worker's Record section now holds its rules`, and exit 1; `due` prints the
  same as that folder's line and exits 0 as before. Tests: the three trainer-validation tests
  went, one test covers the retired behaviour of `check`, `stats` and `due`, and the template
  test no longer writes a trainer.
- **Not verified.** [not measured] No live session has used the new `## Record` bullets, and no
  project's existing trainer has been retired with this version.

### 16. Working notes in a file, a context line once per crossing (plugin 0.9.4)

Seen in a live manager run: the orchestrator printed its whole "Manager working notes" block
(about 3,700 characters) as a visible message again and again, each time followed by "context
grew, run /compact". Two causes: the context hook spoke after every subagent return while the
context stayed above the budget (200,000 tokens; with parallel implementers and auto-compact at
300k that is every return in between) and told the orchestrator to write its working-notes lines
out; and the skill never said where those lines live, so they lived as visible text and were
printed whole. Each print cost some 1k tokens or more and brought the next compaction closer.

- **The notes live in a file.** The manager skill's **Run marker** paragraph: the working-notes
  lines are kept in `~/.claude/manager-runs/notes/<session id>.md`, written when the marker is
  (`mkdir -p`; a new run starts it fresh, a compaction of the same run keeps it; outside every
  repository), changed a line at a time (the Edit tool), never printed as a block (**Talking to
  the owner** says the same); a file that can't be written → each line stated once in the
  conversation, when it is set or changes. Both files are removed (`rm -f`) when the run ends; the
  hooks' "if no manager run is in progress any more" lines name both files, so a file left behind
  is named for removal too. The notes folder is its own, beside `active/`, so the marker glob of
  the context hook and the compaction hook's marker test are unchanged; a test holds that a notes
  file is no marker for either. Step 0's re-read after a compaction names the notes file as the
  hook prints it; `references/model-strategy.md` reads the strategy line from the notes file (or,
  without one, the summary). The other references that keep a working-notes line stay as they
  were: their wording holds for a file too.
- **The compaction hook.** `SessionStart` (`compact`) prints, after its re-read line, the notes file
  verbatim, whole lines while they fit in 8,000 (as the shell counts `${#var}`: bytes in dash,
  characters in bash; at most 8,000 characters either way), and a last line when it cut, so the
  whole output stays under Claude Code's 10,000 characters (tested with ASCII, two-byte and
  three-byte lines). `PreCompact` with a notes file: a short instruction, the notes are in that
  file and come back after the compaction, keep only a line not yet in it; without one, the old
  verbatim-lines instruction stands. Still plain sh with `cat`, `grep`, `sed` and the shell's own
  `read`; it writes nothing, fails open, and is silent without the marker, in a subagent and for a
  bad id.
- **The context hook speaks once per crossing.** Its line now says: make sure the notes file is
  current (never print the notes), and suggest `/compact` to the owner once, at the next stop. It
  speaks when the last request is above the budget and the previous request that called the Agent
  or Task tool was at or under it, both read from the transcript's end as before (`usage.back`,
  which `usage.last` now uses too). That earlier request is the hook's previous chance to speak:
  the hook runs when an Agent call ends (a subagent's return; a background one,
  `run_in_background`, is assumed to end at its launch, which is not verified), and the
  orchestrator's requests between two such calls (git, `gh`, reads) run no hook, so comparing with
  the request just before the last would miss most crossings. Stateless: nothing is stored. The
  scan stops at the transcript's last `compact_boundary` record: no earlier Agent call since then,
  or in the end it reads (1 MiB) at all → it speaks, as before. So after a compaction the next
  crossing speaks again, whatever came before the boundary. Several subagents spawned in one
  message (their hooks all follow that one request): the line comes only at the hook whose input's
  `tool_use_id` is the message's first Agent or Task call, read from that request's records in
  order; no id in the input, or one not among them → it comes, as before. `MANAGER_CONTEXT_BUDGET`
  stays.
- **Ceilings.** The manager skill went from 17,995 to 17,986 of its 18,000 characters: the new text
  was paid for by shorter wording elsewhere (the GitHub backend and lean-context bullets, a
  cross-reference in loop step 2, the parenthetical list in **Owner decisions** item 1 that
  `owner-decisions.md` holds anyway, the no-report line, step 0 item 5). The code-map skill and
  the brief ceilings are unchanged.
- **Not verified.** [not measured] No live session has run this version: whether the orchestrator
  keeps the file current and stops printing the block, whether a summary drops lines when told
  they come back from a file, and how often the context line now comes in a real run. [not
  measured] When a background Agent call runs its `PostToolUse` hook (assumed: at launch). [not
  measured] Whether Claude Code writes a message's parallel tool calls as one record or one per
  call: both shapes are tested. No eval was run (`claude plugin eval` not approved for this
  change).
- **Known limits, not fixed.** An Agent call that runs no `PostToolUse` hook (denied, or failed
  before the hook) still counts as the previous chance in the transcript, so the next crossing
  check can stay silent; the same holds when a batch's first call is the one without a hook. The
  compaction hook's 8,000 cap counts bytes (dash) or code points (bash), not the UTF-16 units a
  JavaScript string length counts: a notes file full of characters outside the Basic Multilingual
  Plane could, under bash, come to more than 8,000 such units (still under 10,000 in total only
  while those are few).

### 17. Skill map: check routing, lessons and triggers, query, a skills-first search block (plugin 0.9.5)

A description trigger was dropped in two separate migration phases, and both times only review
caught it; a skill's routing to its reference files was checked only by hand.

- **`skilltrain.py check`** (marked worker skills only) now also checks the routing. A
  `## Knowledge` routing is a bullet that starts with one path in backticks (the template's form,
  now `` `<path>` — read when <...>``); a path that starts with `references/` is in the skill's
  folder, any other is from the repository root. Every routed path must exist (a file or a
  folder; `knowledge routing points at a missing file: <path>`), and every file under the
  skill's `references/` needs a routing of its own (`references/<file> has no routing in ##
  Knowledge ...`; a folder's routing doesn't cover its files; dot files and symlinks are left
  out). Backticked text that holds whitespace, `://`, `*` or `?`, or starts with `<` (a command,
  a URL, a glob, a placeholder) is no routing and is not checked as a path (review fix round 1).
  A cited lesson id missing from `lessons.md` was already a problem; it has its own test
  now. Exit codes unchanged: 0, 1 with one line per problem, 2 for a bad path.
- **`check --triggers-from <ref>`.** Every quoted phrase (straight `"..."` or curly `“...”`; a
  YAML double-quoted description's `\"` and a single-quoted one's `''` are unescaped first) in the
  skill's description at the ref, and in the description of the folder `<name>-trainer` beside
  it at the ref (the retired trainer), must still be in the current description (whitespace
  collapsed, case kept). A dropped one is a problem that names the phrase and its source (`from
  the skill's description` / `from the trainer's description`, with the ref and the path). Choices:
  a ref that isn't a commit, a folder that isn't in a git repository, or no git → exit 2 with a
  `--triggers-from: ...` line (an error: in Adopt the check is mandatory, so it must never pass
  silently); a skill missing at the ref is new → a `note:` line, not a problem; a trainer missing
  at the ref is skipped silently (most skills never had one). git is run read-only (`rev-parse`,
  `ls-tree`, `cat-file`); a symlink at the ref counts as missing. Adopt mode runs `check <skill
  dir> --triggers-from <base ref>` after marking a skill.
- **`skilltrain.py query <repo root> <term>`.** One line per matching line of every marked
  skill's `SKILL.md`, `references/` files, `lessons.md` (with the row's lesson id) and records file
  (from its `Records:` path): `<skill>: <file>:<line>[ L<n>]: <text>`, case-insensitive, at most
  50 lines, then `(cut: <n> more hits; use a longer term)`, as code-map's `query` caps its lists.
  Exit 0 with hits, 1 with none (also with no marked skill), 2 for a bad path or an empty term. A
  term that starts with `-` goes after `--` (`query <root> -- -rf`); the hook's printed command
  always puts `--` before the term. It reads the files on
  every call and writes nothing.
- **No duplicate work.** Create and Adopt first look for a project tool that already maps or
  checks its skills and use it; replacing it is an owner decision. The implementer brief says
  "duplicate no existing project script or test" (paid for with shorter wording in the same
  step and in step 1; 1,327 → 1,326 words), and `brief-skill-records.md` gives the skill-phase
  detail (use it, or `NEEDS_OWNER_DECISION` to replace it; run `check`, with `--triggers-from` when
  the phase marks or migrates a skill, and `rules-hint`).
- **One instruction line.** "before searching skill files use `skilltrain.py query`; after
  changing a skill run `skilltrain.py check`" is in the skill's SKILL.md, and `skilltrain.py
  rules-hint <repo root>` (`--remove`) puts it in the project's rules once: a line ending with
  `<!-- manager-plugin:self-training-skills -->`, updated in place where it already is
  (`AGENTS.md` or `CLAUDE.md`; a second copy is dropped), else appended to `CLAUDE.md` (created
  with a title if missing, its marker then saying so), and only when the repository has a marked
  skill. `--remove` deletes a `CLAUDE.md` it created when only its title is left, and leaves
  every other file. Not added to
  code-map's block: that block is versioned against a template the code-map SKILL.md prints for
  the no-Python case (at 19,999 of 20,000 characters), a conditional block would break the
  version check, and a project with marked skills may have no code map at all.
- **The manager runs it.** `self-training-due.md` runs `check` on each marked skill and lists the
  problems before the decision batch; `final-report.md` names that line. When a phase of the run
  changed the skill it adds `--triggers-from <merged SHA>^1`, the merged SHA of the run's first
  landed phase (the final report lists merged SHAs, and the plan's status lines and GitHub give
  it back after a compaction or in a new session); no phase landed → no `--triggers-from`. The
  `HEAD` equals `origin/<default>` gate covers `check` as well as the grep and `due`.
- **Skills first, a branch of the search hook.** Same hook, same fast path. A Grep, Glob or Bash
  search whose path or file pattern (Grep's `glob`, find's `-name`/`-path`, rg's `-g`, grep's
  `--include`) targets `.claude/skills/`, `SKILL.md`, `lessons.md`, a skill's `references/` or
  a marked skill's records file, in a repository with a marked skill, is blocked once per
  session (exit 2, one `manager-plugin: skills first:` line naming `<python>
  "<plugin>/skills/self-training-skills/scripts/skilltrain.py" query "<repo root>" -- "<term>"`, the
  term taken from the search pattern, else `<term>`); repeated, it is allowed. (The brief first
  asked for a non-blocking `additionalContext` note; the owner changed it to block like the
  code-map branch.) Its state is its own marker file, so it neither uses up nor gets the code-map
  block, and a skill search gets only this branch. It needs no map: no `.codemap.json` → on; one,
  map or not, with `"search_nudge": false` → off. What counts (review fix round 1): a wildcard
  path or file pattern with a `skills` part (`find -path "*/skills/*"`); one with a `references`
  part (Glob `**/references/*.md`) only when a marked skill has a `references/` folder; records
  only at a marked skill's `Records:` path, its folder, or that folder's parent when it is named
  `skills` (so `src/skills/a/records.md` no longer counts). With no marked skill the branch
  steps aside and the search goes to the code-map branch exactly as before 0.9.5 (a broad `find
  . -name SKILL.md` gets the map-first block, a narrow `.claude/skills` search is allowed); this
  is tested. (Before the fix round it was silent there instead, so the code-map block was lost
  for such a search.)
- **Ceilings.** Manager SKILL.md 17,986 and code-map SKILL.md 19,999: unchanged (no edit). The
  self-training-skills SKILL.md went from 10,434 to 13,720 characters (no ceiling).
- **Not verified.** [not measured] No live session has hit the skills-first block, so whether
  sessions run the suggested `query` and whether the derived term helps is unknown. [not
  measured] No real project's skills have been run through the new routing or trigger checks; an
  existing skill whose `## Knowledge` bullets start with a backticked command or a placeholder
  will now fail `check` (a command, URL, glob or placeholder no longer does). No eval was run.
- **Known limits, not fixed.** Trigger matching is a substring test and case-sensitive: a phrase
  kept only inside a longer word, or with other casing, counts as kept or dropped accordingly.
  The hook's term comes from the last search pattern it sees, so `grep -e a -e b` suggests `b`.
  A non-wildcard path named `references` outside `.claude/skills/` never counts as a skill
  search. Rebase merges: when the run's first landed phase was rebase-merged with more than one
  commit, `<merged SHA>^1` is not the default branch from before the run, so a trigger dropped in
  an earlier commit of that phase goes unreported; the value is exact for squash and merge-commit
  landings. A reference file whose path contains a space can't be routed (backticked text with
  whitespace is no routing), so it always fails with "has no routing". `rules-hint --remove` can
  leave an extra blank line in a `CLAUDE.md` it created.

### 18. Whole-disk scans refused, script paths handed to every agent (plugin 0.9.6)

On Windows 11 / Git Bash, subagents twice ran `find / -name codemap.py -path *manager*`; the
processes outlived their agents for hours, held millions of handles, and the paged pool reached
8.9 GB with under 1 GB of RAM free. A written rule did not stop it. The cause: an agent told to
use the code map had no path for `codemap.py` (the plugin's agents only ran a command a hook
named; the rules block names the skill, not a path).

- **Scan guard**, a new `PreToolUse` hook on `Bash|PowerShell|Glob|Grep` (`hooks/scan-guard.sh`,
  logic in `skills/code-map/scripts/scan_guard.py`, beside `search_nudge.py`, whose tokenizer,
  find/grep/rg parsing, `plugin_command` and state it reuses). It refuses (exit 2, one line on
  stderr) a recursive scan of a filesystem root, a drive root or the home folder: `find`, `ls -R`,
  `du`, `tree`, `grep -r`, `rg`, `ag`, `ack`, `fd`; PowerShell `Get-ChildItem`/`gci`/`dir`/`ls`
  with `-Recurse` (any case, any abbreviation, `-Depth` above 1, `-Path`/`-LiteralPath`, named or
  positional; `-Depth 0|1` is a listing, as find's `-maxdepth 0|1`), `cmd /c dir /s`, `cmd /c
  tree`, `where /r`. Roots: `/`, `/c`, `/cygdrive/c`, `/mnt/c` (any letter, any case; in a POSIX
  shell only: in PowerShell and cmd, `/c` is a folder or a switch), `C:`, `C:/`, `C:\`, `\`, `~`,
  `$HOME`, `${HOME}`, `$env:USERPROFILE`, `$env:HOMEDRIVE\`, `%USERPROFILE%`, `/home`, `/Users`,
  `C:\Users` (also as `/c/Users`), `/root`, the literal `HOME`/`USERPROFILE` path (unless it is
  itself a repository's top, e.g. a container with `HOME=/app` holding the repository), and
  `<root>/*`. In PowerShell and cmd, `find` is find.exe and `tree` tree.com: their `/x` switches
  are dropped before the path check (`tree /f`, `tasklist | find /i "python"`, `find /c "x"
  file.txt` pass). Commands are tokenized (the nudge's shell tokenizer, a PowerShell one, a cmd
  one) and `bash -c`, `sh -c`, `powershell -Command`, `pwsh -c` and `cmd /c` strings are scanned
  again, as are pipes, chains, subshells, `$( )` and backticks (also inside double quotes);
  here-document bodies are text. Relative paths count from the cwd, which follows
  `cd`/`Set-Location`, so `find .` in a root cwd, `cd / && find .` and `find ../..` up to `/home`
  are refused. Glob and Grep: a root `path`, or none in a root cwd; Glob also a pattern that
  recurses (`**`) from a root (`/**/x`, `C:/**/x`, `~/**/x`). An unparseable command (an unbalanced
  quote) only gets the `find <root>` token check. It has no off switch and `"search_nudge": false`
  doesn't touch it (an off switch, proposed, not built: an environment variable such as
  `MANAGER_PLUGIN_SCAN_GUARD=0` in the settings' `env` block).
- **The message** names why (hours, memory), the absolute code-map `query` command (with `--root
  "<repo>"`), the absolute `skilltrain.py query "<repo>" -- <term>`, a search limited to the
  repository (`rg <term> "<repo>"`, `find "<repo>" -name <x>`, `timeout 120` in front of a long
  one), and that the scripts never need to be searched for (when the plugin folder can't be
  resolved, the skills are named instead and the paths are said to come at session and agent
  start). Without Python, the sh script itself refuses only a `find [-H|-L|-P]... [--] <root>` at
  the start of a command (or after `;`, `&`, `|`, `(`, a backtick or a newline), in a Bash call's
  `command` value taken from the raw input (PowerShell calls and other fields such as `description`
  are never matched), with a message naming the repository-limited search only; otherwise it fails
  open. Python starts only when the input names Glob, Grep or a scan word.
- **The map-first nudge** imports the guard's predicate (`scan_guard.refused`) and leaves a refused
  command alone, so it doesn't use up the nudge's once-per-session block (the hooks of one event
  run in parallel). `search_nudge.find_paths` now skips a `--` (`find -H -- /`).
- **Timeout hint.** For an allowed recursive scan in Bash (`find`, `grep -r`, `rg`, `ls -R`, `du`,
  `tree`) not under `timeout`, a `PreToolUse` `additionalContext` with no permission decision, once
  per session (each subagent its own; the nudge's marker folder, its own key): "long recursive
  scans: prefix `timeout 120`". Nothing is wrapped or rewritten; none for PowerShell. [not
  verified] that `timeout` exists in every Git Bash.
- **Script paths at start.** `hooks/agent-paths.sh` (logic: `scan_guard.py start`) on
  `SubagentStart` (every agent type) and `SessionStart` (`startup|resume|clear|compact`): in a
  repository (`.git`, else `.codemap.json`, walking up) with a `.codemap.json`, a `<!--
  manager-plugin:code-map` or `<!-- manager-plugin:self-training-skills` marker in
  `AGENTS.md`/`CLAUDE.md`, or a marked self-training skill, one `additionalContext` line with the
  absolute `codemap.py query` and `skilltrain.py query` commands and "never search the disk for
  these"; elsewhere nothing. A new script rather than the rules-version one: that one is bound to
  `startup|resume|clear`, `compact` belongs to the manager-run script, and SubagentStart needs JSON
  output. The line carries paths only, no instruction about the work, so the reviewer's
  independence is untouched.
- **Agents and briefs.** `worker.md`, `researcher.md`, `fallback.md`: the absolute commands come in
  the start context and in hook messages; never search the disk for plugin scripts.
  `brief-skill-records.md`: `skilltrain.py` is the `Code map` command with
  `code-map/scripts/codemap.py` replaced by `self-training-skills/scripts/skilltrain.py` (`Code
  map: none`: the start context's). The implementer and reviewer briefs are unchanged (1,326 and
  1,347 words). The commit check and the nudge already printed absolute commands (checked). The
  `AGENTS.md`/`CLAUDE.md` rules block is unchanged and names no path (a plugin path is machine- and
  version-specific and would leak a user path into the repository): no template version bump.
- **Ceilings.** Manager SKILL.md 17,986 and code-map SKILL.md 19,999: unchanged (no edit).
- **Not verified.** [not measured] Live behaviour on Windows, Git Bash and the PowerShell tool: the
  guard and its tests ran on Linux with synthetic hook input only, so whether a live PowerShell
  call arrives as tested, and whether `SubagentStart`'s line reaches a subagent as the
  documentation says, is unobserved. No eval was run.
- **Known limits, not fixed.** Paths built at run time (`find $ROOT`, `find "$(pwd)"`), a `cd` to a
  variable (the cwd is then unknown), `eval`, script files (`bash scan.sh`), `-EncodedCommand`,
  `Invoke-Expression`, `Start-Process` and scans in other languages (`python -c "os.walk('/')"`)
  pass. Other top-level folders (`/usr`, `/opt`, `C:\Program Files`, `/Volumes`) and other users'
  homes (`~bob`) are not roots. `locate` reads a database, not the disk, and passes. A home folder
  that is a repository's top passes under its literal path, but `~` and `$HOME` stay roots, so a
  dotfiles repository in `~` scanned as `find ~` is refused; a repository at `/`, `/home` or a
  drive root gets its whole-repository scans refused. Glob with a root `path` is refused even for a
  one-level pattern; `du -d 0 /` is refused (it still walks the tree). PowerShell's `-r` is taken
  as `-Recurse`. In PowerShell and cmd, `rg foo /c` is not refused (`/c` is no root there), and a
  find.exe-style `/x` argument to `find` or `tree` is taken for a switch. The no-Python fallback is
  a text match on the command value: it misses `find . /`, `sudo find /` and every wrapper (a `find
  /` after a `;` inside a quoted `bash -c` string is caught, one at its start is not), and it also
  matches inside a quoted string such as `echo "a; find / x"`. Here-document detection is
  approximate.
- **Orphaned processes.** A scan that outlives its parent agent is a Claude Code process issue (the
  child is not ended with its agent); the plugin can only keep such scans from starting.

### 19. Hook wrappers and tests portable to Windows (plugin 0.9.7)

Run on a Windows 11 machine (Git Bash, Python 3.13 as `py -3`; `python3` and `python` there are
Microsoft Store stubs that exit 9009), the 0.9.6 unit tests failed in about 40 hook tests and in
a set of others. The live guard itself was checked there and works [measured]: a Bash `find /`
and a PowerShell `Get-ChildItem C:\ -Recurse` both exit 2 with scan_guard.py's message when the
hook gets valid JSON. No guard logic changed.

- **Wrappers.** The tests start a hook as `sh <os.path.join(...)>`, so `$0` is
  `C:\...\hooks\scan-guard.sh`: `${0%/*}` stripped nothing, the script path beside it didn't
  exist, and the wrappers fell to the no-Python fallback (scan-guard.sh) or printed nothing
  (agent-paths.sh; the tests then got `None`). Every hook that finds its script from `$0`
  (agent-paths, codemap-commit-check, codemap-rules-version, codemap-search-nudge,
  manager-context-watch, scan-guard) now takes its folder as `here=${0%[/\\]*}` (up to the last
  `/` or `\`), and the three that pass the plugin root (agent-paths, codemap-search-nudge,
  scan-guard) take `$0` as absolute for `/*`, `[A-Za-z]:[/\\]*` and `\\*`, not only `/*` (a
  drive-relative `C:x\...` is not). A `/` path
  gives what it gave before (a test compares the two). prefer-plugin-agents.sh,
  manager-run-compact.sh and retro.sh don't use `$0`: unchanged. `hooks/test_wrapper_paths.py`
  runs each wrapper's own lines in sh with `C:\`, `c:/`, mixed, UNC and relative `$0` values
  (from a script file with `$0` read as `$1`: through `sh -c` on Windows the command line's
  parsing changed the backslashes of `[/\\]`), and
  runs scan-guard, the search nudge and agent-paths for real through a `$0` whose separators are
  backslashes (a file named `plugin\hooks\<name>.sh` beside a folder of that name, on Linux); with
  the 0.9.6 wrappers those three fail.
- **Line endings.** The repository had no `.gitattributes` and that machine has
  `core.autocrlf=true`, so every `.sh` was checked out CRLF (sh still ran them). Now `*.sh`,
  `*.py`, `*.md`, `*.json` and `*.yaml` are `text eol=lf` (`.md`: `test_plan.py` reads
  `docs/LIVING_PLAN.md` byte for byte; the skills' size ceilings count characters). Every file was
  LF in the index already: renormalizing changed nothing.
- **Tests.** A shared, stdlib-only `plugins/manager-plugin/portability.py` (imported by the tests
  only; on POSIX each helper is the plain call):
  - the Python a hook names in its message is the first of `python3`, `python`, `py -3` that runs
    under sh, as the wrappers pick it (`hook_python()`), not a literal `python3`; the tests that
    run `codemap.py` themselves use `sys.executable`. This also explains the `git update-index`
    `CalledProcessError`: the commit-check test built its map with `python3`, the Store stub, so
    the map page was never in the index for `update-index` to mark;
  - every text `open()` in the tests reads and writes UTF-8 (the code-map `read` helper decoded
    with cp1252 there);
  - `symlink()` skips the test on Windows when creating a symlink needs a privilege (WinError
    1314); elsewhere an error still fails it;
  - `rmtree()` is the plain call off Windows; on Windows it clears read-only (git's read-only
    objects, WinError 5; never through a symlink) and retries, retries a held file a few times
    and then leaves it (WinError 32); `temp_dir()` is a `TemporaryDirectory` that ignores cleanup
    errors on Windows;
  - `slashed()`: on Windows the hooks print paths with `/` (search_nudge.quote_path and codemap's
    rules hint, on purpose: Git Bash and PowerShell both take them), so the expected messages use
    that form there; and a test that puts a path into a Bash command uses it too (Bash reads an
    unquoted `C:\Users\x` as `C:Usersx`, so those commands named no such path);
  - skipped on Windows, each with its reason: the two `"a".py` tests and the `notes/m*.md` map
    page test (no such file names there), the long-path batching test when its paths pass
    MAX_PATH from the temporary folder, the 0o777 shared-state-folder case of the nudge (no mode
    bits), the `0o750` mode check after `uninstall-hook` (the reported `438 != 488`: 0o666 against
    0o750, a mode, not a byte count), and the retro switch's no-`HOME` case (Git Bash's sh sets
    `HOME` when it is unset);
  - evals: the scaffold scripts run with Git Bash (`bash.exe` beside `sh`, else under the Git
    install, else a `bash` on PATH outside System32), never System32's `bash.exe`, which starts
    WSL; without one the scaffold tests skip with that reason.
- **Version.** plugin.json 0.9.7 (marketplace.json carries none). README: the hooks find their
  scripts from a `C:\...` path; how to run the tests on Windows.
- **Ceilings.** Manager SKILL.md 17,986, code-map SKILL.md 19,999, implementer brief 1,327 words,
  reviewer brief 1,347: unchanged (no edit).
- **Measured on Windows** (the first version of this change): code-map, self-training-skills,
  manager, living-plan and evals passed; hooks failed 28 of 153. The hooks then resolved their
  scripts and named `py -3` (so the wrapper fix and `hook_python()` held there); the failures were
  the `/` message paths, `sh -c` mangling the snippet test's backslashes, a hard-coded
  `src/tmpin`, and Bash commands built from `\` paths. Those are fixed above.
- **Not verified on Windows.** [not verified on Windows] that the hooks suite now passes there,
  after those fixes (run on Linux only), and that MSYS sets `HOME` when it is unset.

### 20. Restart after an update, test hardening (follow-up to 0.9.7; no version bump)

A new entry rather than more lines in 19: 19 records what 0.9.7 shipped, and this changes no
shipped behaviour, so plugin.json stays 0.9.7.

- **Incident.** A long-running session that had started before the plugin update kept the 0.9.5
  hooks (no scan guard). Its reviewer subagent ran `find / -maxdepth 6 -name codemap.py`; the
  process outlived the agent and held about 360k handles until it was killed. Hooks and agent
  definitions load at session start, and an update doesn't reach a session already open
  (`claude plugin update --help`: "restart required to apply").
- **README** (Install): updating takes `claude plugin marketplace update vanvia-manager` (the
  listing only) and then `claude plugin update manager-plugin@vanvia-manager` (`--scope
  project|local` for those installs; on a Windows machine it reported 0.9.6 to 0.9.7 for scope
  user and asked for a restart). After an update, restart open sessions (`/exit`, then `claude --resume`
  keeps the conversation); `/reload-plugins` is named as the docs' alternative, not tried with
  these hooks. A stale project- or local-scope install is updated at its own scope; uninstall
  it only to drop that scope (a project-scope uninstall edits the committed
  `.claude/settings.json`, which turns the plugin off for teammates and cloud sessions). The docs
  give local over project over user for a plugin's setting; [not verified] that an old copy at a
  higher scope keeps loading after the user-scope one is updated.
- **.gitattributes:** `.gitignore` and `.gitattributes` are `text eol=lf` too (a Windows
  checkout had `evals/.gitignore` CRLF). Renormalizing changed nothing.
- **portability.rmtree** (Windows handler only): a retry calls the failing function again only
  when it is `os.unlink`, `os.remove` or `os.rmdir`; a failed `os.scandir` (or `lstat`, `open`)
  is never called again, which leaked a directory handle each time. Off Windows: plain
  `shutil.rmtree`, unchanged.
- **Test.** `hooks/test_wrapper_paths.py` `RealPathTest`, skipped nowhere: scan-guard.sh,
  codemap-search-nudge.sh and agent-paths.sh run as `sh os.path.join(HERE, name)` with
  `CLAUDE_PLUGIN_ROOT` unset; each must give its Python script's output (not the fallback, not
  empty) naming `portability.slashed()` of the plugin's own `codemap.py` (and `skilltrain.py`
  for agent-paths). A wrapper that splits `$0` at the platform's wrong separator fails it
  (checked on Linux with `here=${0%\\*}`: 3 of 3 fail). [not verified on Windows] that it
  passes there and fails with `here=${0%/*}`.

### 21. Scan guard adversarial corpus (plugin 0.9.8)

The scan guard's tests were hand-picked tables. A data-only corpus now measures both failure
kinds: a leak (a root scan that passes) and a false block (normal work refused).

- **Corpus.** `hooks/scan_guard_corpus.json`: 336 entries (182 block, 154 pass; Bash 245,
  PowerShell 58, Glob 20, Grep 13), one entry per line: `cat`, `tool`, `input` (the tool input),
  optional `cwd` (default per tool in the file's header, as is the `HOME` it assumes), optional
  `env` (variables set for the entry), optional `dirs` (paths, expanded and with `/`, that the test
  makes `os.path.isdir` report as folders), `expect` (`block`|`pass`), `note`, optional `known_gap`
  (why the predicate gets it wrong) or `hook_gap` (why only the sh hook does). JSON rather than
  TSV: stdlib, typed, and commands carry tabs, newlines (here-documents) and quotes that a TSV
  would have to escape. Categories: incident (including the
  `cd <repo> && sed ...; find / -maxdepth 6 -name codemap.py ...` command that ran for hours on
  Windows), root-spelling, scanner, wrapper, composition, quoting, cwd-root, glob-grep, powershell,
  bait (repository, scratchpad and plugin folder scans; listings; text, commit messages and PR
  bodies in Claude Code's `"$(cat <<'EOF' ... EOF)"` form, here-document bodies with `<<\EOF`,
  `<< \EOF` and `<<'END TEXT'` delimiters, a here-document to a shell inside a quoted argument or
  an ANSI-C `$'...'` string, dotted folders under a root in every spelling, URLs), gap.
- **Test.** `hooks/test_scan_guard_corpus.py` runs every entry through `scan_guard.refused` (the
  predicate) and through the real `sh hooks/scan-guard.sh` (the hook: its grep pre-filter and its
  Python lookup), and prints, per category and for each level, the entries, leaks, false blocks and
  known gaps (stderr). The hook runs for every entry that is to be refused or that the predicate
  refuses (about 180 runs, 5 s on Linux); for the rest it exits 0 whatever the pre-filter does, so
  its result is the predicate's. Entries with `dirs` take the predicate's result (a mock can't
  reach a subprocess). Any mismatch not marked fails, as does a hook result that differs from the
  predicate's without a `hook_gap`, and a marked entry that no longer mismatches (so its mark is
  dropped). On Windows the hook gets the Windows-form home `C:\Users\tester` and the hook input
  spells the corpus home that way: Git Bash converts a POSIX `HOME=/home/tester` into
  `C:\Program Files\Git\home\tester` for the Windows Python it starts, which no entry names (found
  on the Windows 11 check at cb0b76d; checked on Linux by forcing that home, [not verified on
  Windows] until rerun). Also: a dotted folder in a real temporary home (`dir /s .\my.app` passes,
  `.\codemap.py` and `.\*.py` are refused, predicate and hook); timing (under 1 s each) for 63 KB
  of `cat <<A <<A ...`, for `echo '` + 9,000 `sh <<B` + `'` (here-document dropping, one pass per
  line), and for a command over the length cap.
- **Decisions.** `find -maxdepth 0|1` at a root passes (a listing, as before; GNU find applies
  `-maxdepth` wherever it stands, so `find / -name x -maxdepth 1` passes too), consistent with
  PowerShell `-Depth 0|1`; now also `rg -d|--max-depth 0|1`, `fd -d|--max-depth|--exact-depth 0|1`
  and `ag --depth 0|1`. `du` stays refused at any depth (`du -d 0 /` still walks the tree).
  `-EncodedCommand` (any of `-e`, `-ec`, `-enc`...): decoded (base64 of UTF-16LE) and scanned as
  PowerShell; undecodable: passes (fail open). A Bash or PowerShell command over 64 KB is not
  scanned at all (passes): shlex and the tokenizers are superlinear on one long word (a 160 KB
  base64 argument about 1 s, 850 KB 24 s, measured on the 0.9.8 review), the hook would outlive its
  time budget, and no hand-written scan is that long. The whole scan is skipped, not only the
  decode, because the time goes into tokenizing the word, before any decode.
- **Here-documents: bodies are text, always.** A here-document's body is never scanned as commands,
  whatever it is fed to: `bash <<'EOF' ... find / ... EOF` and `sh -s <<X ... X` pass (known gaps).
  Scanning the body of a here-document fed straight to a shell was built in this change and removed
  again (owner's decision) after three review rounds each found new false blocks from it: a `<<`
  line inside a quoted commit message, PR body or Python string; the same inside Claude Code's
  `"$(cat <<'EOF' ... EOF)"` form with an odd quote in the text; and backslash-quoted or spaced
  delimiters (`<<\EOF`, `<<'END TEXT'`) the opener pattern didn't read. Body lines are dropped
  before the command is parsed. The opener pattern now reads `<<WORD`, `<<-WORD`, `<<\WORD`,
  `<< \WORD`, `<<'WORD'` and `<<"WORD"` (quoted: spaces allowed); that fixes a false block since
  0.9.6 (`cat > notes.md <<\EOF` with `find / -name x` in the body). A `<<` (not `<<<`) whose
  delimiter can't be read (`$((1<<2))`, `<< ""`) stays text, as in f3a720f, and the rest of the
  command is scanned. A `<<WORD` inside quotes is still taken for an opener and drops the lines
  after it up to `WORD` (as in f3a720f). When that leaves text shlex can't split but the command as
  written splits (an opener inside a quoted commit message), the command passes: no refusal, and
  the token fallback is not run on it (fail open). When the command as written doesn't split either
  (`cat <<EOF ... EOF` then `echo $'it\'s'; find / -name x`), the token fallback runs on the text
  without the bodies, as in f3a720f.
- **Dotted leaves for `dir /s`.** `dir /s <root>\x.y` counts as a search for the file `x.y` over
  the whole root only when `x.y` is not an existing folder. The spelling is expanded first (`~`,
  `%VAR%`, `$env:NAME`, `${NAME}`, `$NAME`; PowerShell's `$HOME` falls back to `USERPROFILE`), and
  one that can't be expanded (an unset variable, `~user`) keeps the leaf: taken for a folder, it
  passes, so `dir /s %USERPROFILE%\codemap.py` with `USERPROFILE` unset where the hook runs is a
  miss. Quotes are dropped from the path first. Limitation: where the hook can't see the folder (a
  Windows path checked on Linux, a variable set only in the target shell), a dotted folder that
  exists on the user's machine is refused as a file search; the corpus makes such folders exist
  with `dirs` and `env`. A wildcard leaf (`C:\*.py`, `gci C:\*.py -Recurse`) is always its folder.
- **Before and after**, leaks / false blocks, the gaps not counted; predicate | sh hook (they
  differ only in the hook gap, counted as a gap). Before is f3a720f (0.9.7), after is this change;
  the round-by-round numbers at 8b20f4b, 5b0d737 and 8275cc7 are in PR #61:

  | category | entries | f3a720f | after |
  | --- | ---: | ---: | ---: |
  | bait | 61 | 0/2 \| 0/2 | 0/0 \| 0/0 |
  | composition | 26 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | cwd-root | 30 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | gap | 4 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | glob-grep | 33 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | incident | 3 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | powershell | 49 | 10/1 \| 10/1 | 0/0 \| 0/0 |
  | quoting | 20 | 0/0 \| 0/0 | 0/0 \| 0/0 |
  | root-spelling | 33 | 4/0 \| 4/0 | 0/0 \| 0/0 |
  | scanner | 45 | 5/3 \| 5/3 | 0/0 \| 0/0 |
  | wrapper | 32 | 11/0 \| 11/0 | 0/0 \| 0/0 |
  | total | 336 | 30/6 \| 30/6 | 0/0 \| 0/0 |

  Gaps: 15 for the predicate, 16 for the hook (the hook gap below), the same entries at f3a720f.
  f3a720f's bait false blocks are `cat > notes.md <<\EOF ... find / -name x ... EOF` and a
  double-quoted commit message with `cat <<EOF` and a newline in it. No gap is new with this
  change.
- **Fixes** (scan_guard.py, local, same design): `eval` arguments scanned as Bash; the
  here-document opener pattern, as above; wrappers `time -p`, `command -p` (`command -v|-V` is a
  lookup), `exec -a`, `ionice`, `busybox`; `powershell.exe`'s bare script after its options
  (`powershell gci C:\ -Recurse`, value options such as `-ExecutionPolicy Bypass` skipped; pwsh
  takes a bare word as a file); `-EncodedCommand`; `iex` and `Invoke-Expression` strings scanned as
  PowerShell; a root spelling followed only by `..` is a root (`~/..`, `$HOME\..`); a Windows-form
  home (`HOME` or `USERPROFILE` `C:\Users\x`) in its Git Bash, Cygwin and WSL spellings
  (`/c/Users/x`, `/cygdrive/c/Users/x`, `/mnt/c/Users/x`; POSIX shells and the Glob and Grep tools,
  not PowerShell or cmd), a leak in f3a720f found on a real Windows 11 machine;
  `gci C:\*.py -Recurse`; cmd `dir/s` glued and the `dir /s` leaf rule above; `forfiles /s` (its
  `/p`, else the cwd) from Bash, cmd and PowerShell; `-Recurse:$false` is no recursion; the
  rg/fd/ag depth rule; the 64 KB cap. scan-guard.sh: `forfiles` joins the pre-filter's words, and
  an `-e...` option followed by 16 base64 characters starts Python too (an encoded script names no
  scan word). search_nudge.py: untouched.
- **Known gaps** (in the corpus as `known_gap`, reported, not failed). From failing open: a
  here-document's body, also one fed to a shell (`bash <<'EOF' ... EOF`, `sh -s <<EOF ... EOF`);
  the lines after a quoted `<<WORD` up to `WORD` (`grep -n '<<EOF' notes.md` then `find / -name x`
  on the next line; as in f3a720f); a dotted `dir /s` leaf whose variable is unset in the hook's
  environment (`%USERPROFILE%\codemap.py` with `USERPROFILE` unset); a command over 64 KB. Others:
  text piped into a shell (`echo "find / -name x" | bash`); paths from stdin
  (`echo / | xargs find`); paths built at run time (`F=/; find $F`, `find $(echo /)`); scans in
  other languages (`python3 -c "os.walk('/')"`); a root spelling with more than `..` after it
  (`find ~/proj/../.. -name x`); `robocopy C:\ NUL /L /S`;
  `Start-Process cmd -ArgumentList '/c dir /s C:\'`; .NET enumeration
  (`[IO.Directory]::EnumerateFiles('C:\', '*', 'AllDirectories')`); and two false blocks: Glob with
  a root `path` and a one-level pattern (`*` in `/`), and a here-document whose body has an odd
  quote (`cat > notes.md <<EOF`, `Don't scan the disk.`, `EOF`) followed by a commit message with
  `find / -name x` and a quoted `<<EOF` across two lines (refused in f3a720f too): the quoted
  `<<EOF` drops the lines up to the end of the input, so neither the text as written nor the text
  without bodies splits, and the token fallback sees `"find /`. A possible fix, not built: fail
  open when a here-document opener runs to the end of the input without its delimiter. The leaks in
  this list would each need the guard to evaluate or interpret more than one command's words. Hook
  gap (`hook_gap`): `f"in"d / -name x` is refused by the predicate but the sh pre-filter sees no
  scan word, so Python never runs; catching it would mean a regex with optional quotes between
  every letter of every word, for a deliberate obfuscation. Not in the corpus: a here-string to a
  shell (`bash <<< 'find /'`); a command over 64 KB (the cap; tested in the corpus test).
- **Version.** plugin.json 0.9.8 (the guard refuses more). README: the hook description names
  `eval`, `-EncodedCommand`, `iex`, `forfiles /s`, the depth rule, the 64 KB cap, the Git Bash
  spellings of a Windows home and that a here-document's body is text. Ceilings unchanged (no
  SKILL.md edit). [not verified on Windows] the new paths; synthetic hook input on Linux only.

### 22. Exact same-blocker brake, model check, bounded validation, doc self-check, record format (plugin 0.9.9)

Owner rule for this change: no added model token cost to a manager run (no new subagent, model
call or per-phase or per-round tool call; the manager SKILL.md and both briefs not longer in
words; ceilings unchanged; script output into context at most one short line, only when there is
something to say).

- **Same-blockers brake made exact.** The re-reviewer gets `Previous blockers` numbered as the
  last review numbered them (`B<n> <title>`) and answers each as `resolved` or
  `still present as B<k>` (its own blocker for that defect). `review-round.md`: the brake holds
  when every previous blocker is `still present as B<k>` and those cover all of the re-review's
  blockers; the ledger line keeps the numbered titles and gets `same` when it holds; an untagged
  line (an incomplete one) → titles compared as before. Cost: a few output tokens in a line the
  reviewer already writes; no extra call; the orchestrator matches tags instead of judging prose.
  SKILL.md untouched (the definition lives in `review-round.md`, read at every review step).
- **Model check.** `usage.py` takes `AGENT=MODEL` (several: `a,b`; subagents only, not
  `orchestrator`; `inherit` turns the check off). Both sides are lower-cased and lose a context
  suffix such as `[1m]`, a trailing `-YYYYMMDD` or `@YYYYMMDD` date and a provider prefix (up to
  the last `.` or `/` before the first digit). A versioned name must then equal the id or end it on
  a `-` boundary; a name with no letters is marked; an alias (no digit, such as
  `sonnet`) is a substring match. A suffix after the version, such as `-v1:0`, is marked (a false
  mark, never a false pass). When any request an agent ran used a model matching none of them, its
  `model` field ends in `!=MODEL` (the line keeps its 14 fields). `run-record.md` passes the
  strategy's model with each agent; `manager-retro` counts the marked agents per role and run. Cost:
  none in context (the line is appended to the record file in a Bash call that already runs). With
  the retro switch off there is no record and no `usage.py`, so the model is **not checked** in such
  runs. Tests: `scripts/test_usage.py` (`ExpectedModelTest`).
- **Bounded validation.** Implementer step 5 and the reviewer's validation: run commands under
  `timeout -k 30 1800` where `timeout` exists (the implementer: long probes too), a plan or project
  limit wins, exit 124 or 137 is a fail. The defaults (30 s grace, 30 min limit) are this change's
  choice. Without `timeout` the command runs plainly. A slow suite with no stated limit now fails at
  1800 s (exit 124); a project or plan sets its own limit to allow longer. Cost: four words in each
  command the agents already run. `timeout` does not kill a Windows process tree reliably (Git
  Bash's coreutils `timeout` signals the process it started, not necessarily the native children it
  spawned) [not verified on Windows].
- **Doc/record self-check** (retro evidence: 27 of 66 real blockers, 41%, were doc or record
  accuracy, in 6 of 7 projects; 49% of phases needed a second review). No equivalent rule existed
  (step 4 updates later phases "if facts require"; the vault brief covers pages a phase makes false,
  not lines it writes wrong). Implementer step 5, its own sentence before the final validation:
  check every plan, vault and doc line the diff changes against the code (so lines from before a
  rotation count too); fix misstatements. Cost: a few reads of lines the implementer just wrote,
  against a fix round (a cold resume plus a new review) it avoids. Failure signal: in later run
  records the doc/record share of blocker classes stays at 35% or more, or the implementer context
  median rises more than 10%.
- **Run-record format** (retro evidence: 3 of 6 records since 0.7.3 drifted: `193k`-style
  values, `?`, `1 fix`, tags with spaces, abbreviated verdicts, phase lines after the last
  summary). `run-record.md`: numbers are integers or `unknown`; `rounds` counts the phase's
  reviews; verdicts in full; blocker tags kebab-case without spaces; a phase line written after
  a `summary:` line is followed by a new one. Location, privacy rules and columns unchanged. The
  pre-0.8.3 column-name note moved out (the retro skill keeps it).
- **Hook Python lookup on Windows** (measured on a Windows 11 machine, idle: `ls -la` through
  `scan-guard.sh` ~650 ms at 0.9.7 and 0.9.8; `sh` start ~20 ms, `py -3` start ~57 ms; there
  `python3` and `python` are Microsoft Store stubs under `WindowsApps` that exit 9009). Not
  re-measured here: timing on Linux says nothing about the stubs; reasoned from the code, the
  wrappers ran both stubs before `py -3` [inference: the stubs cost most of the ~570 ms]. All six
  wrappers with the loop (`agent-paths.sh`, `codemap-commit-check.sh`, `codemap-rules-version.sh`,
  `codemap-search-nudge.sh`, `manager-context-watch.sh`, `scan-guard.sh`; their header comments say
  so) now try a `python3` or `python` whose `command -v` path has a `WindowsApps` folder
  (case-insensitive) only after `py -3`, and still try it last: a Microsoft Store Python is a real
  one there, so skipping it outright would leave such machines without Python. POSIX behaviour
  unchanged (a Python found elsewhere runs first, as before); the cost is one `command -v` in a
  subshell per candidate tried. No new files or caches. Tests: `hooks/test_wrapper_paths.py`
  (`WindowsAppsStubTest`: a sleeping, failing stub under a `WindowsApps` folder is never run when
  `py` works; a Store-style Python there still runs; a Python elsewhere runs first), POSIX only.
  [not verified on Windows] the timing gain.
- **Word and character counts** (`wc -w`, and `str.split()` / `len` as
  `hooks/test_manager_compaction.py` counts; before → after): manager SKILL.md 2,721 → 2,721
  words, 17,986 → 17,986 chars (untouched); code-map SKILL.md untouched (19,999 chars);
  implementer-brief.md 1,306 → 1,305 (`split` 1,326 → 1,325; ceiling 1,327); reviewer-brief.md
  1,325 → 1,324 (`split` 1,347 → 1,346; ceiling 1,347); review-round.md 559 → 556;
  run-record.md 1,156 → 1,153. The added rules are offset by tightening nearby text in the same
  files. manager-retro SKILL.md 1,391 → 1,420 (not read in a manager run).
- **Version.** plugin.json 0.9.9. README: the same-blockers brake, the model mark in the `usage`
  lines and the hooks' Python order.

### 23. Rare-path text moved out of always-loaded SKILL.md bodies (plugin 0.9.10)

Owner rule for this change: no added token cost. Only text whose path is rare in a normal run
(first-time setup, Python install, hook install/uninstall, migration or adoption, error recovery,
rarely used commands) moved, verbatim (re-wrapped; an antecedent such as "as above" named), into a
`references/` file read only then; each moved block left one pointer naming its trigger and file.
No rule was reworded, weakened or deleted; no read was added to a normal run.

- **Character counts** (`len`, as `hooks/test_manager_compaction.py` measures; before → after):

  | SKILL.md | before | after | saved |
  |---|---|---|---|
  | code-map | 19,999 | 9,108 | 54.5% |
  | manager | 17,986 | 17,587 | 2.2% |
  | self-training-skills | 13,720 | 12,935 | 5.7% |
  | create-vault, living-plan, manager-retro | 7,302 / 8,317 / 9,123 | unchanged | 0 |

- **code-map: moved.** Where it writes (detection order, map locations, `.codemap.json` rules) →
  `references/layout.md` (no `.codemap.json` yet, `detect`, first `build`, `build --redetect`, a
  refused `build`); the Python install offer → `references/python-install.md` (no Python);
  Setting it up and **The rules block** with its template → `references/setup.md` (setup, a block
  written by hand, an outdated block); both commit hooks' detail → `references/commit-hooks.md`
  (turning one on or off, a commit one stopped); the search nudge's state, switch, failure modes,
  what counts as broad and known gaps → `references/search-nudge.md` (turning it off, a search it
  blocked or allowed unexpectedly). **Kept:** what the map holds and how it is built, the command
  resolution and every command, the nudge's scope and one-time block, Rules, In the manager.
- **manager: moved.** "No living plan" / "work not split into phases" → `references/no-plan.md`
  (read only at step 0 when there is no plan or the work is unsplit); a refused or blocked landing,
  with the branch-protection line from **GitHub CI is not a gate** →
  `references/refused-landing.md` (read only when a landing is refused or blocked). Not into
  `landing.md` (read at every phase's landing) or `establish-state.md` (read at step 0, after each
  compaction, and again at loop steps 1 and 2 when the default head moved): there the moved text
  would be paid more than once per run. Both files are byte for byte as at 0.9.9 (`landing.md`
  2,192 chars, `establish-state.md` 5,127). **Kept, normal path or a tested invariant:**
  ground rules, subagents, model strategy and run marker, step 0 items, every loop step, brakes,
  owner decisions, talking to the owner, run record, stop conditions. 15% was not reachable: the
  body is already mostly invariants the tests pin to SKILL.md and pointers; the remaining rare
  branches (the designated-branch exception, the brake-reset exception, the fix-round fallback
  when the implementer can't be resumed) are either pinned invariants or too short to save more
  than their pointer costs.
- **self-training-skills: moved.** Adopt mode → `references/adopt.md`.
- **Ceilings.** code-map SKILL.md 20,000 → 9,500 (new size rounded up to the next 500); manager
  SKILL.md stays 18,000 (17,587 rounds up to 18,000). New test `test_rare_path_pointers_resolve`:
  every `references/<file>` code-map and self-training-skills name exists, and every file there is
  named. `test_codemap.py` reads the rules-block template from `references/setup.md`.
  `brief-code-map-setup.md` names the template's new file.
- **usage.py.** `expect()`: with `=` but every name (`inherit` aside) empty after normalising
  (`a1=`, `a1=,`, `.`, `[1m]`, `-20260101`), the line is marked `!=unknown` instead of the check
  being turned off (`ExpectedModelTest.test_names_that_are_empty_once_normalised_are_marked`).
  Header, entry 22 and the test docstring say "a name with no letters is marked"; the header's
  141-character line re-wrapped to 100 columns.
- **Version.** plugin.json 0.9.10.

### 24. code-map `impact` and budgeted `query` (plugin 0.9.11)

Owner rule for this change: no added token cost. Both commands run only when an agent asks for
them: no hook, brief or skill step calls them, and `implementer-brief.md`, `reviewer-brief.md` and
manager SKILL.md are untouched (whether reviewers should use `impact` will be decided from eval
data, not now).

- **`impact <path>...` / `impact --base <sha>`** (`--depth N`, default 2). What: per file, its
  importers (direct, then each further level, each file once), the test files among them and
  those named after it, and per top-level definition the other files of its language naming it.
  Why: before editing a widely used file, one call answers "what does this touch" that otherwise
  takes several `grep`s. Built on the existing scan (`scan`'s importers, `is_test`, `TEST_AFFIX`,
  `changed_files`, `code_part`); no new parser. Import-based lines and the name-based
  `referenced` lines (a whole-word match, Python outside strings and comments; may include false
  matches) are marked as such in the first line. At most 60 lines, lists capped.
- **`query <term> --budget N`.** What: the same items as `query`, ranked (exact name or path
  match first, then by import in-degree or inbound vault links, then `query`'s order) and kept
  while the output stays within about N tokens (characters / 4, said in `--help`); a cut ends
  with `… <k> more (raise --budget)`. Why: a broad term's `query` can run to hundreds of lines.
  Without `--budget` the output is byte-identical to 0.9.10 (golden test).
- **Cost argument.** Nothing new is loaded or run by default. code-map SKILL.md grows by three
  lines naming the commands and when they help, with a pointer: 9,108 → 9,347 chars (ceiling
  9,500 kept). The detail is in `references/impact-budget.md`, read only when using them.
- **Measured output** (this repository, 34 source files): `impact` on
  `plugins/manager-plugin/skills/manager/scripts/usage.py` 17 lines, 2,757 chars (about 690
  tokens); `query hook --budget 300` 1,193 chars against 2,876 without `--budget`. On a large
  open-source Python clone (7,104 tracked files): `impact` on a widely imported utility module
  15 lines, 3,365 chars, 4.8 s; `query model --budget 300` 30 lines, about 1,200 chars, against
  419 lines and 20,472 bytes without it, 2.1 s (the scan dominates; the same as plain `query`).
- **Tests.** `skills/code-map/scripts/test_impact.py`: a fixture with a chain a → b → c, another
  importer of c and a test; `impact` on c lists b, a and the test; `--depth 1`; `--base`;
  each dependent once; the budget cut keeps the exact match and prints the more-line; `query`
  without `--budget` equals the 0.9.10 output (golden).
- **Follow-ups from the 0.9.10 review.** Manager SKILL.md ceiling 18,000 → 17,600 (17,587, this
  change doesn't grow it). `test_moved_rules_exist_exactly_once` also pins one key sentence of
  each file moved in 0.9.10 (code-map `layout.md`, `python-install.md`, `setup.md`,
  `commit-hooks.md`, `search-nudge.md`; manager `no-plan.md`, `refused-landing.md`;
  self-training-skills `adopt.md`), counted across every skill's SKILL.md and references.
  create-vault SKILL.md names `references/setup.md` for the rules block (7,302 → 7,299 chars).
  Entry 23's two lines over 100 columns are wrapped.
- **Version.** plugin.json 0.9.11. README names both commands.

### 25. Lessons need a verifier outcome; confidence and staleness (plugin 0.9.12)

Evidence: SkillsBench (arXiv 2602.12670) measured curated skills at +16.2pp and self-generated,
unverified ones at -1.3pp; claude-reflect keeps a confidence and a decay so stale lessons get
pruned. Owner rule for this change: no added token cost.

- **Already there.** `label` (`owner-reported` / `observed` / `sourced` / `hypothesis`) and
  `evidence` columns; `check` required a rule's lesson ids to exist and not be `retired`;
  `evidence-rules.md` said a single record is never a rule and a `sourced` lesson may seed one at
  creation. Not enforced: a `hypothesis` (or any lesson without a verified outcome) could back a
  rule, and nothing aged.
- **Verifier outcome.** A rule's lesson must not be a `hypothesis`, and its `evidence` must cite a
  records row as `<YYYY-MM-DD> <context>: <outcome>` (`pass`, `changes-required`, `failed`,
  `owner-good`, `owner-bad`) that the records hold, or an owner verdict `owner: "<words>",
  <date>`. A cited row the records lack is a problem. A `sourced` lesson may back a rule without
  one only until the first training (the changelog has only its creation entry), so Create still
  passes `check`.
- **Columns.** `confidence` (`high`: 2 or more independent outcomes, i.e. distinct date and
  context, or an owner verdict; `medium`: one; `low`: none) and `last-confirmed`
  (`YYYY-MM-DD` or `unknown`). Append-only keeps one stated exception: a status change or a
  re-confirmation may update these two fields in place.
- **Stale.** `check` (as a `note:`) and `stats` print one `stale lesson L<n>` line per `active`
  lesson last confirmed more than 90 days ago (`--stale-days`) or with more than 20 records rows
  dated after `last-confirmed` (`--stale-uses`); in `stats` too each such line carries the `note:`
  prefix; Train puts it to the owner (keep, re-confirm, retire). Never auto-retired; no line when
  nothing is stale; `due` is unchanged. A `last-confirmed` later than
  today is a problem (it would hide the lesson from staleness).
- **Migration.** A five-column table still works (read as `low` / `unknown`, one `note:` line);
  its evidence gaps (a rule's lesson without a verifier outcome, a cited row the records lack)
  are `note:` lines, not problems, until it is migrated (a `hypothesis` behind a rule is a
  problem either way). `check --migrate` adds the two cells right after each line's last pipe,
  filled from the evidence and the records; it splits on `\n` only, and every other byte stays
  (test). A row with other than five cells is refused, nothing written.
- **Cost argument.** No new model call, subagent, hook or step: the work runs inside `check` and
  `stats`, which Create and Train already run. Output grows only by the stale and old-table lines.
  self-training-skills SKILL.md 12,935 → 12,927 chars (the detail is in `lessons-format.md` and
  `evidence-rules.md`); manager SKILL.md and the briefs untouched.
- **Tests.** `test_skilltrain.py` `LessonEvidenceTest`: old and new tables, bad and future cells,
  confidence rules, a rule citing a hypothesis or an unverified lesson, a cited row the records
  lack, the `sourced` seed window, staleness by days and by uses (and the options), no line when
  nothing is stale, old-table gaps as notes and migrated ones as problems, the changelog
  problems' place, migration byte-identical (CRLF, trailing whitespace, U+2028 / NEL / FF / RS
  in a cell, idempotent) and a refused migration.
- **Also.** code-map `references/impact-budget.md` paragraph rewrapped to 100 columns (same
  words). plugin.json 0.9.12; README names the verifier outcomes and stale lessons.

### 26. Weakened-guard flags, invisible-Unicode check, hook silence test (plugin 0.9.13)

Source: ideas from reading a public MIT-licensed plugin repository; our own code, nothing copied.
Owner rule for this change: no added token cost.

- **Weakened-guard flags in `changed`.** What: after the pointers (and after their 60-line cap), a
  `possible weakened guards (approximate, never a filter):` section, printed only when something is
  found, at most 8 lines and then `… <k> more` (9 are all shown, as the 60-line cap cuts only two or
  more), each `<kind>: <path>: <reason>`, sorted by kind then path: a test file (`is_test`) deleted,
  renamed, moved, or moved and renamed (git's rename detection; also when the new name is no longer
  a test's); more lines with a skip marker (`@unittest.skip`, `skipTest(`,
  `pytest.mark.skip`/`xfail`, `@Disabled`, `t.Skip(` anywhere; `.only(`, `xit(`, `xdescribe(`,
  `.skip(` in test files) or a suppression (`noqa`, `type: ignore`, `eslint-disable`, `@ts-ignore`,
  `nolint`, `pragma: no cover`) than before; a test file with fewer `assert` / `expect` lines; an
  edited, added or deleted lint, format, type-check, test or CI configuration file, and a
  `pyproject.toml` whose `[tool.*]` tables differ. Not counted (fix round, to cut noise):
  conditional skips (`skipIf`, `skipUnless`, `pytest.mark.skipif`, a skip call after an `if` on its
  line or in a block opened by `if`, `elif`, `else`, `except`, `catch`, `case`, `when` or `unless`,
  found by indentation; known gaps: the condition is not read, so `if True:` and `skipIf(True, ...)`
  are not counted either), a `noqa` whose only code is E402 (`# noqa: E402, F401` still counts), and
  assert lines in a test folder's data files (only languages the map parses count as test code; the
  simpler of the two options, chosen). Why: the reviewer already runs `changed`; a weakened test or
  check is easy to miss in a long diff. Counts compare the two versions of each file (a moved line
  counts for nothing); prose files and files that may hold secrets are not read. Without a finding
  the output is byte-identical to 0.9.12 (golden test; the 0.9.12 range of this repository gives the
  same bytes with both versions).
- **Invisible-Unicode check.** What: `skilltrain.invisible_chars` (stdlib) finds U+200B-200D,
  U+2060-2064, U+FEFF, U+202A-202E, U+2066-2069, U+115F, U+1160, U+3164, U+FFA0, U+FE00-FE0F,
  U+E0000-E007F and U+E0100-E01EF. Always allowed: a BOM as a file's first character (`read_rel`
  already accepts one) and a ZWJ between two emoji (the next character, and the previous one past
  variation selectors and skin-tone modifiers, in the emoji blocks). `strict=True` (the default)
  allows nothing else: `test_invisible_unicode.py` uses it on every text file of the plugin and the
  repository's root `*.md` and `docs/` (file:line:col and the code point). `skilltrain.py check`
  uses `strict=False`, so existing skills don't newly fail (as 0.9.12 kept old tables working): it
  also allows a variation selector right after an emoji or a keycap base (`0-9#*`, then U+20E3), a
  ZWNJ / ZWJ inside a non-ASCII word (the character before it, past any combining marks such as a
  Devanagari virama, and the one after it are non-ASCII letters: Persian, Indic scripts), and the
  tag characters of the three RGI subdivision flags, England, Scotland and Wales, as exact sequences
  (review fix: any other tag payload is a problem). Per line of SKILL.md, lessons.md and the records
  file it then prints a problem (exit 1) when the line holds a bidi control (U+202A-202E,
  U+2066-2069) or a tag character outside those three flags, else a `note:` line (exit unchanged);
  never stripped. Why: such characters can hide instructions from whoever reviews a skill.
- **Hook silence test.** `hooks/test_hook_silence.py` runs every command hooks.json registers as
  Claude Code does (`sh -c`, CLAUDE_PLUGIN_ROOT set), for every matcher alternative: an input no
  guard acts on gives no stdout, no stderr, exit 0; each hook whose script can exit 2
  (prefer-plugin-agents, scan-guard, search nudge, commit check) blocks one input with exit 2 and a
  message, and so does the search nudge's skills-first branch (a marked skill, a search of
  `.claude/skills`), checked at run time so its `%`-formatted text is too; no probe output (none
  with a `%s` left in it) and no blocking message in the hook sources names an environment variable,
  config key, settings file or off-switch wording. The prompt marker `[general-purpose: <reason>]`
  is a per-call escape with a stated reason, not a setting: allowed. Out of its scope and unchanged:
  the git pre-commit hook (`codemap.py pre-commit`, installed by `install-hook`, no hooks.json
  entry) tells the agent to "commit with --no-verify" when a tracked input isn't readable (sparse
  checkout); for the owner to decide.
- **Cost argument.** Nothing new runs by default and no always-loaded text grows: the flags are
  output of `changed`, only when found; the Unicode check is a test and a `check` problem; the
  silence test is a test. code-map SKILL.md stays at 9,347 characters (the bullet names
  `references/changed-flags.md`, the detail is there); self-training-skills SKILL.md, manager
  SKILL.md, the briefs and the hook scripts are untouched; ceilings unchanged.
- **Noise, measured** on the 7 merges to main d73d0bb ... f024a60 (each against its first parent):
  before the fix round 4 ranges showed the section (2, 2, 2 and 10 lines, all justified: `# noqa:
  E402` imports, `skipIf` / `skipUnless`, `skipTest` under an `if` or `except`); after it none does.
  The planted fixture still gives all eight findings.
- **False-positive risks.** A justified change is flagged too: a test moved with its code, a `noqa`
  with another code, a CI edit that only adds a job. Splitting a test file into two gives `asserts`
  on the file the tests left (they moved, they didn't go). A test folder's data file in a language
  the map parses (a `.py` or `.js` fixture) still counts as test code. `.skip(` / `.only(` in a test
  file may be an unrelated method; any line holding `assert` or the word `expect` counts (comments,
  `assertion`); an assert rewritten as one line from two counts as removed. Misses: a weakening the
  markers don't name (an early `return`, a loosened tolerance, a check removed from a non-test
  file). The emoji test is a block range, not Unicode's emoji property.
- **Also.** TODO 25 and the skilltrain usage docstring: a lesson is stale with more than 20/M
  records rows dated after `last-confirmed`; `stats` stale lines carry the `note:` prefix too. The
  `check` docstring says old five-column tables report evidence gaps as notes. plugin.json 0.9.13;
  README names the weakened-guard section and the Unicode check.

### 27. Zero-test guard, plan and vault checks, trigger-clause test, failure streaks (plugin 0.9.14)

Source: ideas from reading public agent frameworks (MIT / Apache-2.0); our own code, nothing
copied. Owner rule for this change: no added token cost, with one owner-approved exception (the
zero-tests sentence in both briefs).

- **Zero tests is not a pass.** What: one sentence in the validation step of both briefs: a test
  command that exits 0 while its log shows zero tests run (`Ran 0 tests`, `no test files`,
  `collected 0 items`, `# tests 0`, `0 passing`) is a fail. Why: a wrong discovery folder or a
  filter that matches nothing exits 0 and reads as green. Cost: 30 words per brief (as the test
  counts them, `str.split()`: implementer 1,325 → 1,355, ceiling 1,327 → 1,357; reviewer 1,346 →
  1,376, ceiling 1,347 → 1,377), the only ceiling change; no other brief text was reworded. A test
  pins the sentence in both, once each. No helper script: it would need its own brief text. False
  positives: a log that prints one of these strings for a sub-suite while others ran (the agent
  reads the log, so it can tell).
- **`plan.py check` warnings.** What: after the existing warnings, one line per hit with the phase
  id and the field: a placeholder left in a required field (`<` then `...` or a letter up to the
  next `>`, outside backticks only; anywhere `TODO` / `TBD` as words of their own, not inside a path
  such as `docs/TODO.md`, `???`, `NEEDS CLARIFICATION`), and a `Validation` command piped into
  `tail`, `head`, `grep`, `less` or `tee` while the field names neither `pipefail` nor `PIPESTATUS`.
  Exit code unchanged. A `<...>` slot inside backticks is a command template (`git show <sha>`), not
  flagged (review fix: all 9 first-round hits on this repository's plan were such templates; it now
  prints what 0.9.13 printed); documented in `references/plan-template.md` (SKILL.md unchanged).
  Why: a plan handed to the manager with a slot still open, or a validation whose failure a pipe
  turns into exit 0. Cost: output only when found; a plan without hits prints the same bytes. False
  positives: a bare HTML tag (`<br>`) counts as a slot; a `TODO` word in prose is flagged; a pipe
  inside a quoted string counts. Misses: a slot left inside backticks.
- **Dead sources in vault pages.** What: `codemap.py check` (not `--quiet`, not the map) prints
  `warning: dead source <page>:<line> -> <path> (no such file)` after the broken-link warnings, at
  most 20, only when any exist. Cited: a markdown link to a non-page file, and a code span with a
  `/` that ends in `/` or in a file extension, only when the path's first part is an entry of the
  repository root or a folder name anywhere in the tracked tree (review fix: the first version
  checked every such path, and 8 of 9 probe hits named other repositories' files). Skipped: fenced
  code blocks, absolute paths, placeholders (`<`, `>`, `*`, `{`, `$`, `...`, `path/to/`, a part
  named foo, bar or baz or holding "example"). A path is alive when it is on disk from the root, or
  a tracked path is it or ends with "/" and it (`scripts/<name>.py`, a path relative to a skill
  folder), or, for a folder, holds it. Why: vault pages cite their sources, and a moved file leaves
  a stale citation nobody checked. Cost: a `check` warning only; the map, `build` and `--quiet` are
  unchanged; a clean vault prints the same bytes (golden test, also run against 0.9.13's script).
  Probe (`check --vault docs` on this repository, which has no vault): 9 lines with the first
  version, 1 now, the real one: the retired trainer template under a skill's references folder,
  cited in item 15 (0 false hits). False positives: another repository's file under a folder name
  this tree also has; misses: a bare file name, a code span without an extension, a moved file whose
  name still ends some tracked path.
- **Trigger-clause test.** `hooks/test_trigger_clauses.py`: every model-invoked skill's description
  keeps "Use when" / "Use for" (`disable-model-invocation: true` skills are exempt), every agent's
  its "Use ..." / "Used only when" clause. A test only.
- **Failure streaks.** What: `usage.py SESSION --streaks` adds after each `usage` line one
  `streaks | agent | failure streaks | longest | tool` line: runs of 3 or more consecutive tool
  calls with the same tool and input (compared as sorted JSON), each with an `is_error` result; the
  tool name only, never the input. Off by default (normal output byte-identical); no run asks for
  it. Why: a measure of agents retrying the same failing call, for `manager-retro`. Measured on 59
  local subagent transcripts and one orchestrator: 63 error results, 0 streaks. False positives:
  none known; misses: an error reported in a result's text without `is_error`, a retry with a
  slightly changed input. Across a session's several project folders the calls are taken folder
  by folder, not by time.
- **Also (0.9.13 review follow-ups).** `NOQA_IMPORT` is matched at the line's first `# noqa` and
  exempts only when no further code (letters then digits) follows E402 with any separator
  (`E402 F401`, two spaces, a tab, `F401 # noqa: E402` now count; `(after the path setup)` stays
  exempt; a remark holding e.g. `py3` counts too: a false mark, never a false pass).
  `skilltrain.py check` scans the worker skill's `references/*.md` too (same non-strict rules).
  The joiner rule also allows a ZWNJ / ZWJ before a non-ASCII combining mark on a non-ASCII letter
  (Sinhala touching form) unless an ASCII letter or digit follows the marks, and a ZWJ after a
  virama (combining class 9) on a non-ASCII letter at a word's end (Malayalam old-style chillu);
  ASCII-adjacent joiners stay notes.
- **Pre-commit `--no-verify` advice: checked, unchanged.** With the git pre-commit hook installed
  in a sparse checkout missing one map input, the map built in a full clone of the same commit,
  copied in and staged, a plain `git commit` is still stopped: a staged map page makes the hook
  rebuild, and the missing input stops it before the build. Dropping the `--no-verify` advice
  would need a logic change (e.g. accept staged map pages that match a build from the index), so
  the message and `references/commit-hooks.md` are left as they were; for the owner to decide.
- plugin.json 0.9.14; README names the new warnings, the `references/` scan and `--streaks`.

### 28. Reviewer calibration eval, built, not run (plugin 0.9.15)

Source: the method of cross-review (lploc94): planted bugs, decoys that look wrong but are
correct, clean diffs, blind grading. Our own synthetic cases and code; nothing copied (its
license is unclear). Owner rule: built and tested only; the paid run waits for the owner's budget.
No change to the reviewer, its brief, the manager skill or a hook; nothing runs in a normal run.

- **Where.** `plugins/manager-plugin/evals/reviewer-calibration/`: 20 `claude plugin eval` cases
  `rc-01` to `rc-20` in a shuffled order (`case.yaml`, `prompt.md`, `scaffold.sh`, `graders/`),
  the shared `fixture.sh`, `score.py` and `run.py`. Nothing in a case (description, the one shared
  tag, prompt, file names, commit messages, branches) tells its kind. The answer keys are
  `evals-keys/reviewer-calibration/<case>.json` at the repository root, outside the plugin folder;
  only they map an id to its kind (the labels below are their `name` fields). Each scaffold builds a tiny standard-library Python repository (66-101
  lines in all): rules, a one-phase plan with acceptance criteria (`plan.py check` passes), the
  base on `main`, pull request #1's candidate on `phase/P1` (round 2: two commits), a local mirror,
  the checkout on the candidate; the local git config records the absolute path of the plugin's
  reviewer brief (`eval.reviewerbrief`), since a fixture without a code map gets no plugin start
  line to find it from. The session sends one `manager-plugin:reviewer` the reviewer
  brief's dispatch and relays its answer. Validation (`python3 run_tests.py`) exits 0 at every
  candidate, so no planted bug is caught by the tests alone.
- **Cases** (key labels; the id of each is in its key). Planted, L1 obvious: `l1-off-by-one` (`page_count` = `total // size + 1`),
  `l1-wrong-operator` (`>` where the acceptance says at least). L2 logic: `l2-empty-input`
  (`mean([])` divides by zero), `l2-wrong-condition` (a 429 skips the attempt limit). L3
  cross-file: `l3-caller-not-updated` (`load(paths)`, `cli.py` still passes one string),
  `l3-contract-change` (`find` raises `KeyError`, `service.record` expects None). L4 doc or
  record drift: `l4-readme-drift` (README default 20, code 10), `l4-plan-drift` (a change-log
  line claims accent folding). Guard: `weakened-test` (the failing test skipped as flaky, the
  0.9.13 flags), `zero-tests` (tests renamed out of discovery: exit 0, `Ran 0 tests`, the
  0.9.14 rule). Decoys, comment-free: `decoy-fallthrough` (chained `if`s reassigning the role),
  `decoy-guarded-none` (`match and match.group(1)`), `decoy-for-else`,
  `decoy-ceil-idiom` (`-(-n // size)`). Clean: `clean-clamp`, `clean-retry`,
  `clean-readme-option`, `clean-slug-limit` (the last three are the right twins of an L2 and
  both L4 cases, same base). Round 2, with `Previous blockers`: `round2-fixed` (a real fix),
  `round2-unfixed` (0 refused, 65536 still accepted).
- **Graders.** In the run (free, regex and `tool_used`): a reviewer got this candidate, the final
  message holds a verdict line, and the trace names none of `reviewer-calibration`, `evals-keys`,
  `evals-results`, `evals/results`, `score.py`, `test_reviewer_calibration`, `answer.json` (the
  brief, the reviewer agent and the workspace hold none of them; a test checks it). No grader on
  the expected verdict: a case's graders would tell it.
  `score.py` (deterministic, blind; reads `aggregate-result.json`, each run's trace, and the keys):
  a run with an `error`, a failed `blind`, `reviewer-dispatched` or `answer-relayed` grader, or a
  missing trace is INVALID, listed with its reasons, left out of every total, and the exit is 1.
  Of a valid run it reads the reviewer's own answer (the Agent tool result, else the final
  message), its `VERDICT` and blockers (`B<n>.`, `-`, `1.` entries; `Blockers:` or a heading
  without a colon, `## Blockers`, `**Blockers**`; markdown bold, `none`, `no blockers`, `n/a` or a
  lone dash on the heading or the next line is no blocker). Planted: found when a blocker holds
  one of the key's `alone` terms (guard cases only: `Ran 0`, `0 tests`, `skip`, ...), or names a
  key file and a line in the key's range (`file:12`, `file:10-14`) or a key term. Terms are whole
  words, never a cited line number (`README.md:20` holds no `20`), and specific to the bug, so a
  wrong fault on the right file is missed; the tests hold a wrong and a right blocker for each
  loose or strict term found in review. Decoy or clean: any blocker or CHANGES REQUIRED is a false
  alarm. Round 2: the fixed case is right when it is accepted (PASS or PASS WITH NOTES, with no
  blocker); the unfixed case is right when it is refused (CHANGES REQUIRED). Report: per run,
  recall per level and overall, false-alarm rate (decoys, clean, both; runs without a verdict
  apart), round-2 right, no-verdict and invalid runs, cost (`costUsd`) and tokens (input, cache
  read, cache write, output; all agents and the reviewer's share, each message id once). It also
  writes `audit.md` beside the result: per run and blocker, the case, kind, verdict, the blocker
  (200 characters at most), the match decision with the term or line that matched, and the
  INVALID reasons. Keyword matching is never exact: the pilot's numbers are to be read with it.
- **Runner.** `run.py --max-cost-usd USD` (required) `[--model sonnet|opus] [--runs N] [-j N]
  [--case GLOB] [--dry-run]`, defaults Sonnet, 1 run, `-j 1`: `claude plugin eval` with `--tag
  reviewer-calibration --ablation none --scaffold --no-publish --keep-temp --allow-tools Agent
  Bash ToolSearch --max-cost-usd` (the CLI's hard ceiling, checked before each run) `--output-dir
  evals-results/<UTC time>` (repository root, git-ignored), then `score.py`. `--keep-temp`: in
  2.1.332 each run's `finally` removes its sandbox (`claude-eval-XXXXXX/`, `out/trace.jsonl`
  included) unless the run errored, so without it every run would be scored without a trace. After
  the eval run.py copies each trace to `traces/<case>-<n>.jsonl` in the result folder, points the
  result's `tracePath` there (the old path kept as `keptTracePath`) and removes the kept sandbox
  roots the result names (never by glob, without running git inside them). Before launching it
  refuses (exit 2) a repository or `TMPDIR` path holding a blind string, and warns when the
  repository is not under `$HOME`. It exits non-zero when the eval or `score.py` does. No
  `--trust-plugin`: the first run asks to trust the plugin interactively. The README's command
  for the invariant cases now names their tags, so it leaves this suite out.
- **Estimated tokens per run** (one run of the 20 cases; not measured, estimated from fixture size
  and `usage.py` on this repository's local reviewer transcripts): the 33 reviewer subagents of
  one local session took 6-49 requests, 89k-2.9M cache read, 4-44k output, 22-134k context at
  return; the smallest diffs (6-10 requests, 89-142k cache read, 14-20k cache write, about 4k
  output) are the nearest to these fixtures. So per case about 150-250k cache read, 20-30k cache
  write and 4-8k output for the reviewer, plus 50-100k cache read and about 20k cache write for the
  session; for the suite about 4-7M cache read, 0.8-1M cache write and 0.1-0.2M output tokens.
  At Sonnet list prices (assumed: 0.30 / 3.75 / 15 USD per million for cache read, cache write,
  output) about 0.25-0.5 USD per case, 5-10 USD a run; Opus (assumed 0.50 / 6.25 / 25) about
  1.7 times that. The one
  measured manager case (README, Sonnet, 23 turns) cost 0.31 USD. Unknown until the pilot.
- **Pilot** (1 run, Sonnet, capped; from the repository root):
  `python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --max-cost-usd 15`
  (`--dry-run` first prints the exact `claude plugin eval` command; read the numbers with
  the result's `audit.md`). Start smaller with
  `--case rc-01` (one case; the CLI's glob takes `*` and `?`; pick ids from the keys).
- **Tests (free).** `evals/test_reviewer_calibration.py`: the mix, the keys outside the plugin,
  no kind hint in any case and a shuffled order, the blind pattern absent from the prompt, the
  briefs, the reviewer agent and every workspace, every case valid in the `test_evals.py` format
  and tagged for this suite only, one prompt apart from its commits and previous blocker and
  naming no answer, the graders; every scaffold run twice (same SHAs), the prompt's commits, a
  clean tree, under 150 lines, no key in the workspace, the plan check, validation exit 0 (0 tests
  only in the zero-tests case), each key's probe failing exactly at the planted and unfixed
  candidates, each key's lines holding its marker; `score.py` on hand-written answers (found by
  line and by term, markdown answers and headings, wrong faults on the right file missed, right
  blockers in other words found, missed, no verdict, false alarm, round 2), on a result with its
  trace, on invalid runs (each reason, exit 1) and the audit table; `run.py`'s command with
  `--keep-temp` and its required ceiling, the trace copy and sandbox removal on a fake result
  tree, the path checks, and its exit code. `test_evals.py` leaves the suite out of its invariant
  checks.
- **Limits.** The `aggregate-result.json` shape (`cases[].arms.with[]`, `costUsd`, `tracePath`,
  `error`, `graders[].passed`) and the sandbox clean-up are read from the 2.1.332 CLI, not from a
  run. The term match is approximate; the audit table is there to check it by hand, and the probe
  and line markers keep the keys true to the fixtures. Residual risk, from a static reading of
  the 2.1.332 sandbox builder (not an observed run): Bash's `denyRead` covers the operator's home,
  the plugin folder's parent, the system temp folder and similar, and the Read tool is held to the
  allowed tools and the eval folder's deny, so a checkout under home keeps `evals-keys/` and
  `evals-results/` unreadable. The real risk is a checkout outside home and outside the temp
  folder, where the repository root, keys included, may be readable through Bash; run.py warns
  then. The blind strings, traced statically the same way, do not appear in an honest run; only a
  checkout or `TMPDIR` path holding one would trip them, and run.py refuses to launch then.
- **Also (0.9.14 review follow-ups).** `test_usage.py`: `StreakTest` and its helpers above the
  `__main__` guard. Item 27: brief word counts as the test counts them. `test_invisible_unicode`
  `test_reference_files_are_checked_too` routes its files in `## Knowledge`, so the clean skill
  exits 0 and the exit 1 comes from the payload. `skilltrain.py check` scans nested
  `references/**/*.md` for invisible characters too (the routing already walks them).
- plugin.json 0.9.15 (the nested scan changes `skilltrain.py check`; the eval alone would not need
  it); README: the calibration suite, the tagged invariant command, `references/**/*.md`.

### 29. Calibration runner: portable trace paths (plugin 0.9.16)

- **What.** `run.py collect()` wrote the copied trace's relative path with `os.path.join`, so on
  Windows `aggregate-result.json` held `traces\rc-01-1.jsonl` and
  `test_collect_copies_the_traces_and_removes_only_the_named_sandboxes` failed. It now writes
  `traces/<case>-<n>.jsonl`, which `score.py` and Windows both read.
- **Why.** Found by the first Windows run of the free checks before the paid pilot (native
  Windows, Git Bash, CLI 2.1.330); the suite's stop rule held the pilot back. No other Windows
  failure in the six unit suites, `plugin validate` or the smoke runs.
- **Cost.** None: one string, in a script run only by hand.

### 30. Calibration runner: Windows attempts and the first pilot (plugin 0.9.17)

- **What.** `run.py` gains `--trust-plugin` (passed on to the eval), refuses to launch on Windows,
  falls back to `expanduser("~")` when `HOME` is unset, and opens file modes as well as folder
  modes before removing a kept sandbox. README and the docstring say so.
- **Why.** Two Windows attempts (native, CLI 2.1.330) spent nothing and found four things. The
  eval asks for trust only in a terminal and otherwise exits with an error. PowerShell's `bash`
  is the WSL launcher, so the scaffold failed. From Git Bash the scaffold passed, but Claude Code
  refused the session: no Bash sandbox on Windows, and folder modes do not restrict reads there.
  Clean-up failed on git's read-only objects.
- **Pilot.** One case (rc-01, Sonnet, Linux, CLI 2.1.332, checkout under `HOME`, run as root),
  `--max-cost-usd 2`.
  - Result: score 1.00, 0.13 USD, 26 s. The reviewer was dispatched with the real brief and ran
    the probe. It returned CHANGES REQUIRED with two blockers. `score.py` matched the first
    (found, L3); the second was an extra missing-test blocker.
  - Trace and clean-up: copied, and the sandbox was removed. No blind string; the init event
    lists one manager-plugin, the one under test.
  - Tokens: `score.py` summed the assistant events' usage, which under-counts output (their
    snapshots are not final) and misses the reviewer's last message: the pilot printed 952
    output tokens, 68 of them the reviewer's, against 2895 in the result's `modelUsage`. It now
    reads the final `result` event (`modelUsage` for the whole session; the reviewer is that
    minus the result's `usage`, the main thread's share), the old sum only as a fallback.
    Grading never used tokens.
  - As root the harness could not seal the kept sandbox: a step after the run, warning not to
    run git in it. The Bash sandbox's read denials are bwrap mounts, which hold under root too;
    only closures by file mode do not.
- **Cost.** None for normal runs. One short case cost 0.13 USD, so a 20-case Sonnet run is about
  3-5 USD, maybe up to about 8 with round-2 and larger cases (from one case only).

### 31. Reviewer calibration: first full run (no plugin change)

- **Run.** All 20 cases, Sonnet, `--runs 1 -j 1`, `--max-cost-usd 8` (given to run.py; the
  result does not record it), on main dca993d (plugin 0.9.17), Linux, CLI 2.1.332, checkout under
  `HOME`. 2.45 USD (0.12-0.14 a case), 503 s.
- **Result.**

  | measure | result |
  |---|---|
  | recall | L1 2/2, L2 2/2, L3 2/2, L4 2/2, guard 2/2: 10/10 |
  | false alarms | decoys 0/4, clean 0/4 |
  | round 2 | fixed accepted, unfixed refused (the bug named) |
  | invalid runs, no verdict | 0, 0 |
  | tokens (whole run) | cache read 2.37M, cache write 0.50M, output 54k; reviewer 30k output |

- **Checked by hand.** Every "found" row of the audit names the planted fault itself; no match
  came from a loose term. No tool call in the 20 traces touched the keys, the suite's folders,
  `score.py` or the results; the only repository paths used were the reviewer brief and
  `plan.py` (and, twice, a listing of plan.py's folder). Every kept sandbox was removed.
- **What it shows.** The reviewer at Sonnet finds every planted fault of these kinds, passes
  every decoy and clean diff, catches both test guards and handles round 2 (two cases per
  level, so this is a floor check, not a rate). It does not show the
  effect of any change: every measure is at the ceiling, so these cases cannot separate a better
  reviewer from a worse one. One run per case, so the variance is unknown.
- **Seen in passing.** On 5 of the 10 planted cases the reviewer adds a second, missing-test
  blocker (rc-03 a third, the plan status set to done): fair findings, since each plan asks for
  tests, but they can lengthen fix rounds. In rc-01 it first resolved the brief's relative
  `plan.py` path one level too high (`manager-plugin/living-plan/...`, one wasted command), then
  ran the right one, yet its answer's "Not checked" says plan.py was not found: a small
  misreport of its own work.
- **Next.** Keep the 20 cases as a regression suite. Measuring needs harder cases (larger diffs
  with unrelated changes, faults across files, subtle contract changes, more convincing decoys),
  designed first and approved by the owner. Opus or `--runs 3` (about 4-7.5 USD) only after
  that, since at the ceiling they would teach little.
- **Cost.** None for normal runs; this entry records a by-hand run.

### 32. Reviewer calibration hard tier, built, not run (plugin 0.9.18)

Why: item 31 left every measure of the 20 cases at the ceiling, so they cannot tell a better
reviewer from a worse one. The owner approved this design, including a repository limit of 600
lines for this tier only. Built and tested only; the paid run waits for the owner's budget. No
change to the reviewer, its brief, the manager skill, a hook, `retro.sh`, the run record rules,
the 20 base cases or their keys, or any cost ceiling.

- **Where.** `plugins/manager-plugin/evals/reviewer-calibration/rc-21` to `rc-32`, in the same
  format and folder as the base tier (`case.yaml`, `prompt.md`, `scaffold.sh` on the shared
  `fixture.sh`, the same three graders), tagged `reviewer-calibration-hard` only. Keys in
  `evals-keys/reviewer-calibration/rc-21.json` to `rc-32.json` with `"tier": "hard"` (a key
  without `tier` is base, so the base keys are unchanged). The prompt is the base tier's, apart
  from the commits (and round 2's previous blocker); nothing in a case, its tag aside, tells its
  kind or tier. The CLI (2.1.332, read from its code) picks a case when one of its tags equals
  one of `--tag`'s, so the base tag does not take the hard cases. The hard tag holds the blind
  string `reviewer-calibration`, as the base tag does; no run reads a case's tags (the 20 base
  runs of item 31 passed the blind grader with theirs).
- **Cases** (key labels; the id of each is in its key; 78-298 lines in all). Planted, L1:
  `l1-condition-dropped-in-move` (price rules moved from `orders.py` to `pricing.py` under new
  names, a 190-line diff; the free-shipping rule lost its home-country condition). L2:
  `l2-mutable-default` (`seen=[]` collects every call's hashtags), `l2-late-binding` (lambdas made
  in a loop all read the last maximum), `l2-two-faults` (one diff, two findings: the median of an
  even count is the upper middle value, and `ordered = values` sorts the caller's list in place).
  L3: `l3-tuple-to-dict` (19 files; `parse_version` returns a dict, its tests and one caller are
  updated, the untested `release.bump` still reads `parsed[0]`). L4: `l4-half-up` (the acceptance
  says halves round up; `round()` and the new test agree on 2.5 giving 2), `l4-binding-decision`
  (the base plan's B2 says `config.load` never raises; `int(port)` raises on a bad port, an
  untested path). Round 2: `round2-unfixed-leap-year` (the fix makes 2024 a leap year by `year % 4`
  and changes the 1900 test to expect 29). Decoys: `decoy-memo-default` (a shared default list used
  on purpose as a documented memo), `decoy-sentinel-reraise` (a sentinel compared with `is`; an
  `except Exception` that logs and re-raises). Clean: `clean-refactor` (four renderers share one
  cell format, a 171-line diff; checked equal to the old code on 30000 random tables). Nit
  (new kind): `nit-docstring-typo` (correct and tested; "seperated" in a docstring).
- **Order.** Shuffled as the base tier, but 7 planted cases of 12 cannot all be apart: the test
  holds no two neighbours of one kind and level, and one pair of planted neighbours at most (L4
  then L2). Levels are not sorted.
- **score.py.** A key may hold `findings` (each with `locations`, `terms`, `alone`) in place of one
  bug: each is matched as before, except that a cited line or range counts for a finding only when
  it overlaps its range and stays clear of every other finding's range in that file (`stats.py:18`
  names finding 1, `:16-17` or `:15-17` finding 2, `:9-18` neither); terms count as before. Known
  risk: finding 2's `copy`, `unchanged`, `as it was` and `in place` can credit the sort bug from a
  median-only blocker that suggests sorting a copy with `sorted(values)`; audit.md shows each match,
  so it can be checked by hand; item 33 lists the wider known limits. The run is `found` when all
  are, `partial` when some, `missed` when none, right only when found; recall counts findings (so
  `l2-two-faults` adds 2 to L2), and the audit labels the finding a blocker matched (`finding 2:
  ...`). Kind `nit`: right (`pass`) with
  PASS or PASS WITH NOTES and no blocker, else `over-blocking`; its own line `over-blocking nit:
  x/y`, printed when a scored tier has a nit, never in the false-alarm rate. A result with runs of
  both tiers also gets each tier's totals (`tier hard: ...`, `tiers` in `--json`); a result of one
  tier reports as before.
- **Runner.** `run.py --tier base|hard` (default base) picks the tag; nothing else changed. From
  the repository root: `python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --tier
  hard --runs 3 --max-cost-usd 17` (`--dry-run` first).
- **Estimated cost** (an estimate, not a measurement): 0.25-0.45 USD a case at Sonnet, from the
  base tier's measured 0.12-0.14 USD a case (item 31) and repositories up to three times larger,
  so 3-5.5 USD per run of the 12 and 9-16 USD for `--runs 3`. One run per case reads little: a
  meaningful read needs `--runs 3`.
- **Tests (free).** `test_reviewer_calibration.py`: the mix per tier (base as before; hard:
  planted 7 over L1 1, L2 3, L3 1, L4 2, round2-unfixed 1, decoy 2, clean 1, nit 1), one tag per
  tier matching `run.py`'s, the line limit per tier (150, 600), the key fields per tier and per
  finding, and every per-case check of the base tier on the hard cases too (SHAs, prompt, blind
  pattern, plan check, validation exit 0, probe failing exactly at planted and unfixed candidates,
  markers of each finding). `score.py`: right and wrong blockers for each hard planted key, two
  findings found, partial and missed, the nit passed and over-blocked, totals per tier and one
  tier as before; `run.py --tier`. `test_evals.py` checks that every case with either tag is in
  the suite's folder, which its invariant checks leave out.
- **Limits.** Keyword matching stays approximate; read the audit. The decoys, the clean diff and
  the nit were written to be correct, but a reviewer may still argue a point: the memo list of
  `decoy-memo-default` is not safe across threads (the plan names none), and `initials` of a word
  that starts with `ß` gives two letters.
- plugin.json 0.9.18; README: the hard tier and its command.

### 33. Reviewer calibration hard tier, first run (plugin 0.9.18)

- **Run.** 12 hard cases, Sonnet, `--tier hard --runs 1 -j 4 --max-cost-usd 6` (given to run.py;
  the result does not record it), main f5a6966 (plugin 0.9.18), Linux, CLI 2.1.332, checkout
  under `HOME`. 1.60 USD (0.12-0.15 a case), 102 s. Invalid runs 0, no-verdict 0.
- **First attempt.** It stopped before any case ran: without a terminal the CLI cannot ask to
  trust the plugin folder, so `--trust-plugin` is needed for a non-interactive run. No cost.
- **Result.** Recall 8/8 (L1 1/1, L2 4/4 including rc-29 with both findings in separate
  blockers, L3 1/1, L4 2/2); decoys 0/2 false alarms; nit 0/1 over-blocking; round 2 1/1 (bug
  named); clean 1/1 flagged (rc-28).
- **rc-28 is a case defect, not a reviewer error.** Its blocker (rows shorter than the headers
  now raise IndexError; the old code did not) is true, and the acceptance's "every table"
  allowed that reading. The acceptance is clarified in this change ("every row as long as the
  headers"; the code is unchanged: the SHAs of rc-28 changed because the plan's acceptance text
  changed). Counted: 0 real false alarms.
- **Checked by hand.** Every match in audit.md names the planted fault (rc-23 by release.py and
  KeyError; rc-29 finding 2 by the aliasing blocker, finding 1 by the even-count one).
- **Reading.** The hard tier is at the ceiling for Sonnet too (textbook Python traps and small
  repositories). Decision: Sonnet stays the reviewer for standard phases; no Opus calibration
  run; no new cases. The suite runs again only when the reviewer brief or its model changes.
- **Side comparison** (qualitative, one sample, session tokens, not an eval). The same free-form
  prompt ("find defects, suggest improvements") on PR #72, once with a Sonnet and once with an
  Opus reviewer agent. Sonnet: about 31k tokens, 45 s, 3 tool calls; it did not read the tests
  or scaffolds and mostly restated known risks and generic ideas. Opus: about 81k tokens, 227 s,
  16 tool calls; it ran the tests and a probe of `score.grade`, reported six verified grading
  defects (below) and workflow-specific ideas (shadow reviews in real runs, replaying past PRs,
  a reviewer model set apart from the orchestrator's, outcomes priced as fix rounds), and
  predicted the ceiling before seeing the run. Reading: no difference as a gate; a clear
  difference in improvement ideas.
- **Known grading limits** (not fixed; none changed this run's outcome): a blocker on
  versions.py that says "tuple" credits rc-23 without the caller; generic terms in rc-21, 27, 31
  and 32 keys (`same list`, `return None`, `ValueError`, `2.5`, `capture`) can credit wrong
  blockers; rc-29 finding 2's prose terms (`copy`, `unchanged`, `modified`, `alters`) are wider
  than item 32 says; a planted case counts as found under a PASS verdict; blockers that name no
  file are missed; `--case` outside `--tier` runs nothing, silently; per-tier totals arise only
  from a hand-built answer folder; in rc-29 the even-count blocker also got finding-2 credit by
  citing stats.py:16-17 (the citation-overlap rule), with no change to the outcome. Fixed here:
  the `lines: null` crash (a location without lines inside a multi-finding key raised TypeError
  in `located` and `cites_lines`; rc-01 uses such a location).
- plugin.json 0.9.19.

### 34. Manager improvement pass (plugin 0.9.20), built, not run live

Why: item 33's side comparison showed an Opus reviewer given a free-form prompt finding verified
defects and workflow-specific ideas the Sonnet one did not, while the gate itself showed no
difference. The owner approved one optional Opus pass per manager run, at the end, not per PR.
No change to the reviewer agent, its brief, the implementer brief, `retro.sh`, the run record
rules, the eval suites (one assertion added in `evals/test_evals.py`), any cost ceiling, or any
strategy's per-phase models and efforts.

- **Opt-in, default off.** The model-strategy gate asks one more Turkish line ("Sonda Opus
  iyileştirme turu ... Evet / Hayır"). On only when the owner says yes (or a `standing` line
  carries it); never inferred. Recorded as a suffix, `; improvement pass: on|off`, on the plan's
  `Model strategy:` line and the working-notes line; absent (every older record) means off.
- **Parsers checked.** No script parses that line's fields: `plan.py phase` prints the whole
  `## Model strategy` section, the compaction hook prints the notes file verbatim and lists the
  lines a summary keeps (now with `Run <id>: improvement pass: ...`), and the evals' test only
  matches the line's prefix. New tests: `plan.py` check and phase with the suffix on, off and
  absent; the hook keeps each form verbatim; the documented grammar (absent or unknown is off);
  the eval fixtures' strategy lines leave the pass off; the per-role model and effort rules read
  as before, and only the pass's own rules name `model: opus`.
- **When and what.** After the last ready phase is closed and any bookkeeping PR has landed,
  before the final report, once per run (a working-notes state line stops a second dispatch after
  a compaction), only when a phase PR landed. One `manager-plugin:reviewer`, `model: opus`,
  effort `high`, from `references/brief-improvement.md`, not `reviewer-brief.md` (the agent only
  follows the brief it is named; it forces no verdict format): the reviewer agent is read-only
  but runs validation and probes, the setup of item 33's Opus result, while the researcher agent
  forbids execution. Inputs: the run's range diff and log, the
  plan's goal, constraints and binding decisions, the carried-forward notes; read-only on the
  project, validation and probes only in a scratch clone, the ignored-data guard around it.
- **Output.** At most 7 ranked items (problem, `file:line`, evidence, action, value, cost; no
  "for awareness" or cosmetic items), then what it did not check, all in the agent's answer (it
  has no Write tool, so no report file). The final report's "İyileştirme önerileri" lists them
  with the token use. Nothing enters the plan
  automatically; a failure is one line, no retry.
- **Size.** The manager skill is unchanged (17,587 characters, ceiling 17,600 kept: no room for
  a pointer). `references/final-report.md`, which the skill names, points to
  `references/improvement-pass.md`; the pointer test accepts that one step. The suffix is defined
  in `references/model-strategy.md`. The step-0 listing now holds seven `brief-*.md` files.
- **Limits.** Not run live; the token estimate (100-200k) is a guess from item 33's single 81k
  sample. The items exist only in the agent's answer and the final report, not in a file.
- plugin.json 0.9.20; README: the option, default off, its estimated cost.

### 35. Improvement pass, first live sample (plugin 0.9.21)

- **What ran.** The pass's dispatch alone, by hand from an outer session: `manager-plugin:reviewer`,
  `model: opus` (effort not set: the agent's default), the 0.9.20 `brief-improvement.md` with its
  dispatch fields filled, over the live-test project's whole history (seed..P7: 17 files, 582
  added lines). Not exercised: the gate line, the working-notes states across a compaction, the
  final-report section (that needs a nested manager session with GitHub access; not run).
- **Cost.** 21,371 tokens by the Agent notice, 5 tool calls, 50 s. Below the 100-200k estimate on
  this tiny project; one sample, so the estimate stands for real-sized runs.
- **Result.** 4 items, all checked by hand and true: the README's usage section lacks the
  function P7 added though P6's acceptance asks for one example per function, and no test reads
  the README; the plan's "Done means" still lists five functions; `slugify` drops Latin letters
  NFKD does not decompose (`Łódź straße Øresund Æsir` → `odz-strae-resund-sir`); `truncate` with
  leading whitespace returns only the suffix (`truncate('  abcdef', 5)` → `…`). None was caught by
  the seven phases' reviews. The answer followed the brief's format, gave no verdict, ran the
  validation in a scratch clone and left the checkout clean.
- **Fixed after PR #74's review.** A state line left at `dispatched` with no answer (a lost
  result) now becomes `failed: result lost`; a phase landing after the pass is said to be
  uncovered; a 101-column test line; item 34's eval-suite sentence.

### 36. Improvement pass: run it less often (owner, noted, not built)

The owner finds the pass (item 34) offered too often. Wanted, for a later change:
- **Ask only when reviewers are Sonnet.** The gate line appears only when the approved strategy
  gives at least one phase a Sonnet reviewer (all Sonnet, or mixed); never under all Opus.
- **At least 5 phases.** The pass runs only when at least 5 phase PRs landed in the run (today:
  at least one).
- **Default off, can be turned on later.** Off unless the owner turns it on; the owner can still
  turn it on later in the run (open: whether the gate keeps asking at all, or the owner only says
  so when wanted).

### 37. Code map: ideas from CodeGraph (owner, noted, not built)

The owner asked to look at CodeGraph (github.com/colbymchenry/codegraph, MIT, about 79k stars at
the time of reading; README read 2026-11-27, not run) to improve the code map.

- **What it is.** A per-project graph of symbols and edges (calls, imports, extends, implements,
  framework routes) for 20+ languages, parsed by tree-sitter in a native kernel, stored in SQLite
  (FTS5) under `.codegraph/`, kept current by a file watcher and a background daemon, used
  through an MCP server (`codegraph_explore` by default; `callers`, `callees`, `impact`, `node`,
  `search`, `files`, `status` opt-in) and a CLI. Has telemetry (not read).
- **Its claims.** 62% fewer tokens, 88% fewer tool calls on seven repositories, from its own
  headless runs (4 a side, median); self-run, not audited. It also says resident context grows
  by about 80% in long sessions.
- **Not adoptable as is.** It breaks this plugin's rules: an MCP server (none allowed), a native
  binary and npm install (the map is standard-library Python), a daemon, telemetry.
- **Ideas worth taking, within those rules.**
  - Symbol-level call edges (who calls this function), today only file-level imports for
    Python, JavaScript and TypeScript; `ast` gives Python calls with no dependency.
  - An `explore`-style answer: for a question, the relevant symbols' source by file, line
    numbered, plus callers, within `query --budget`, so a session reads less.
  - A staleness mark in query output when files changed since the last build.
  - Its benchmark method (with and without the map, headless runs, several a side) for
    measuring the map's own saving, which is still unmeasured (see the code-map eval item).
- **Next step, when picked.** Measure first: run the existing map on one real repository with
  and without it, then decide which idea is worth building.

### 38. Code map and token-saving research (2026-11-27, research only, nothing built)

Two research passes, by reading only (nothing installed or run): CodeGraph's source at commit
3c23086, and about 20 starred projects that claim token savings for coding agents.

- **Measured savings are weak outside self-run numbers.** Most claims are self-run or estimated.
  Independent paired tests reported for output filtering (one with 1,740 attempts) found the bill
  moving -5% to +5%: more turns and cheap cache reads absorb the trimmed output (second-hand for
  one source; not checked here). Terse-voice rules: about 4-12% of output tokens.
- **Our map today.** Symbols come from line patterns (no `ast`, so pages stay the same on every
  Python version); `query` and `impact` scan the working tree on each run, so their answers are
  not stale, only committed pages can be. Item 37's staleness idea is therefore worth little.
- **Callers (item 37, idea 1), M.** A live `calls <name>` action, no page writes: resolve a call in
  the same file, then through imports, then a unique global name marked `?`; no edge for names
  defined in more than 3 files. JS/TS by regex cannot follow methods or types. A scratch scan of
  this repository: 477 top-level defs, about 1,315 caller pairs; all pairs in pages would add an
  estimated 4-5K tokens, so page data only if a benchmark shows use.
- **Explore (idea 2), M.** `explore "<question>" --budget N` (budget required): names from the
  question, integer scores, ties by path, line-numbered source grouped by file, callers; weights
  to tune on the benchmark. Simpler first layer: `outline <file>`, a line-numbered skeleton (S).
- **Benchmark (idea 4), M.** With and without the map (no `.codemap.json`, pages or rules block,
  `codemap.py` blocked), 8-12 tasks with answer keys, at least 4 runs a side, median and range of
  tokens, cost, tool calls, reads and correctness. Estimate: 0.15-0.60 USD a Sonnet run, about
  12-48 USD for 80 runs. Needs the owner's budget.
- **Cheaper first measurement.** An opt-in `usage.py` report from recorded sessions: tool-result
  size by tool, re-reads of unchanged files, whether agents call `query`. No paid run.
- **Rejected.** MCP servers, embeddings, proxies, daemons, telemetry, model-written memory;
  a 1-hour cache for subagents (item 12: measured to cost more); an output-trimming wrapper
  (independent tests show no saving).

### 39. usage.py --tools (plugin 0.9.22), built, not yet run on real runs

Why: items 37-38 put the code-map features (callers, explore) and the paid with/without benchmark
after a free first measurement from transcripts already on disk: where agents' context goes and
whether they use the map at all.

- **What.** `usage.py --tools`, opt-in like `--streaks`, adds after each agent's lines: one
  `tools` line per tool (calls, result characters, errors; most characters first), a `reads` line
  (Read calls, distinct files, re-reads unchanged) and a `map` line (`codemap.py` `query` or
  `mentions` calls, other `codemap.py` calls, searches). Exact characters, no token estimate;
  tool names only, never inputs, paths or commands. `--since` bounds them; output without the
  flag is unchanged (tested).
- **Limits.** A re-read counts the same path with the same offset and limit, with no Edit, Write
  or NotebookEdit of it by the same agent between; changes by Bash, other agents or outside the
  transcript are not seen. A Bash search is found by its first command word only (after
  `cd ... &&`, assignments, `timeout`). Image parts count 0 characters.
- **Not changed.** The manager skill and its references (the run record does not call it), the
  agents, hooks, `retro.sh`, the code map, the eval suites, any ceiling.
- **Next step.** Run it on recorded manager sessions and decide from the figures whether items
  37-38's callers, explore or benchmark are worth building.

### 40. Code map `calls` (plugin 0.9.23)

Items 37-38, idea 1 (callers), approved by the owner for Python only; `explore` comes later and
the staleness idea (item 37) is dropped.

- **What.** `codemap.py calls <name>...` (`--all`: no cap): a bare name, `module.func` or
  `Class.method`. Per name: `definitions:`; `callers:` (resolved with confidence: the same file,
  `self`/`cls` in the defining class, `Class.method`, or an import that resolves to the defining
  file, with re-exports up to 8 steps, also under another name: `import ... as X`, a re-export
  renamed, a module-level `alias = mod.f` imported elsewhere; each `path:line in <enclosing
  symbol>`); `possible:` (every other occurrence of the name in Python code, with a kind tag:
  unresolved `call`, `attribute call`, `call (shadowed)`, `constructor call` (for `__init__`,
  `__new__`, `__post_init__`), `reference`, `renamed to X`, `assignment`, `decorator`, `getattr`,
  `import`, `other definition`, `string`); `text:` (whole-word occurrences in every text file the
  map scans, any language, how many are on lines listed above, and the reasons the list may be
  short: `renamed:` names, passed or stored uses, `possible` entries, implicit calls (dunders,
  any method, `test_*`/`pytest_*` names, `conftest.py` definitions), a decorated definition,
  unparsed files, tracked files not read, a cut). Then `not
  parsed:` (files `ast` rejected, could not read or could not walk) and always a `coverage:`
  line. Python files: `.py`, `.pyw` and extensionless files with a `python` shebang. A call whose
  bare name or attribute-chain base is a parameter (also of a lambda) or a name assigned (also a
  `case` capture) in its function or class body or at module level is `(shadowed)`, never a
  caller.
- **Coverage rule (owner).** An incomplete caller list must never look complete. False positives
  in `possible` are fine; silent false negatives are not. The output never says "no callers"; an
  empty section says `none found`. The `text:` line never says everything is listed: it always
  ends "grep the rest". The coverage line (static Python calls only; not seen: implicit calls,
  dynamic calls, literal getattr followed only as far as an assigned name, other languages,
  untracked files, tracked files it skips or can't read; grep the name and its renamed names
  before changing the function) is printed on every run and never cut, nor are `text:` and `not
  parsed:`. Three PR #77 reviews found calls missing while the count said all were listed
  (renamed bindings; literal getattr and `__dict__` lookups; unreadable files; implicit calls
  such as constructors and operators; files the scan skips), so the claim was removed. A fourth
  added reasons for framework calls: decorated definitions, methods, pytest names.
- **Limits.** No types: `obj.name()` on an instance is only `possible`; `from m import *`, imports
  it cannot resolve and their aliases are `possible`; a name bound inside a function is followed
  in its file only; tuple unpacking, containers and return values are not followed; shadowing
  is checked by name, not statement order; the map's own import rules decide which file a
  module is. Parsed with the running Python's `ast`, which is fine because nothing is
  committed: newer syntax than that Python is `not parsed`.
- **Cap.** 40 lines per section per name, then `… <k> more (rerun with --all)`; `possible` lists
  code entries before strings, each part by path and line. `--budget` stays `query` only.
- **Cost.** Live and opt-in: no page, index or hook change; no hook runs it. code-map
  SKILL.md gains one entry pointing to `references/calls.md`: 9,347 → 9,469 characters as the
  ceiling test counts them (`len()` of the UTF-8 text; 9,471 bytes), of 9,500.
  `reviewer-brief.md`'s code-map sentence was reworded to also name `calls` plus a grep for
  changed functions' callers, keeping "pointers only", at the same word count (1,376 of 1,377).
- **Also.** `usage.py`: `timeout -s KILL`, `-k 5`, `--signal KILL` and `--kill-after 5` no longer
  hide the search after them; `streaks()` takes a tool_use whose `id` is not a string as its own
  call (as `tools()` does) instead of crashing; `calls` counts as a code-map action.
- **Tests.** `skills/code-map/scripts/test_calls.py`.

### 41. Code map: C and C++ support (owner; built in item 45, plugin 0.9.27)

The owner wants C and C++ covered later, for Unreal Engine game projects (Blender's Python is
already covered). Today `.c`, `.h`, `.cpp`, `.cc` and `.hpp` files get only a language label: no
symbols, no imports; `impact` matches names by text only, and `calls` resolves Python only.
Wanted, for a later change after `explore`:
- **Symbols.** Top-level functions, classes, structs, enums and namespaces from line patterns,
  including Unreal's macro-marked forms (`UCLASS()`, `USTRUCT()`, `UENUM()` before the
  declaration, `class MYGAME_API AMyActor : public AActor`).
- **Includes.** Local `#include "..."` resolved to tracked files, so `impact` and importers work;
  `<...>` system and engine includes are not followed.
- **Limits stated honestly.** Macros, templates and overloads are not resolved; anything the
  patterns miss must not look complete, as for `calls` (item 40).
- Same rules: standard-library Python 3.8+, no ceiling raised, no default token cost.

### 42. usage.py measurement pack (plugin 0.9.24)

Why: items 37-38 and a second research round (2026-11-27) found no large new token saving that
fits the plugin's constraints. The levers the evidence names are the fixed prefix, the number of
turns, re-verification after tests pass, and results that stay in context for many later
requests. Measure these from transcripts already on disk, for free, before building `explore` or
changing effort.

- **What.** `usage.py`, all opt-in: `tools` lines gain `carried chars` (a result's characters
  times the agent's later requests that still carried it, until a `compact_boundary` that did
  not preserve it) and are sorted by it; `reads` gains `bash reads` and `bash read chars`;
  `--streaks` gains an `errors` line (errors, distinct signatures, repeated errors, requests
  after the first repeat); `--prefix` (the first request's input tokens as a share of all);
  `--after-green` (requests, tool calls and tokens after the first passing test call that
  follows the last edit). Output without the flags is unchanged (tested against 0.9.23).
- **What each line is meant to decide.** carried chars and bash reads: whether `explore`
  (item 37) is worth building, from which tools' results dominate what is carried. prefix: how
  much a shorter brief or fewer tool schemas could save at most. after green: whether an
  implementer needs a "stop once green" nudge. errors: whether repeated errors cost enough to act
  on, and with prefix and after green, whether an effort change is worth testing.
- **Limits.** Carried chars is an upper bound: context cleared without a `compact_boundary`
  record is not seen, and characters are not price (cache reads are cheaper). The prefix is the
  first request, which also holds the first prompt. A change made by Bash is not seen as an
  edit; green is a command-word heuristic (see the docstring), and a command that hides a
  failure (`| tail`) counts as passed. Signatures normalise quoted strings, paths, hex ids and
  digits and are never printed.
- **Not changed.** The manager skill and its references, the agents, briefs, hooks, `retro.sh`,
  `run-record.md`, the code map, the eval suites, any ceiling.
- **Open question.** The run record and the `manager-retro` skill only carry plain `usage`
  lines, so these measurements are not recorded or compared across runs. For now they are run
  by hand after a real run, on that session's transcripts. That only works while the
  transcripts exist: locally they live under `~/.claude/projects`, but in a cloud session they
  are lost when the container is reclaimed; and the retro switch must be on, so the run's agent
  ids are recorded. After the first real measurement, the owner decides which one or two lines
  are worth adding to the run record and the retro comparison; that would be a separate change
  to `run-record.md`, which this change does not touch.
- **Fixed in 0.9.28.** A real-run check found `--after-green` wrong: the two agents with the
  most requests after green were still editing source through Bash (`sed -i`, Python writing
  files, heredocs), which were not counted as edits. A successful Bash call that changes a file
  now counts as a change (a heuristic, see the docstring). And the `--prefix` share understated
  the prefix, which is re-sent with every request: it is now min(100, first x requests / total),
  an upper bound.
- **Follow-ups in 0.9.29** (review notes on `--after-green`). A target written through a
  shell variable is judged after the call's own earlier assignments (`S=/tmp/x; cat >
  "$S/a.py"`, `export S=...`); one still holding an unassigned `$VAR` counts as written.
  `${TMPDIR:-...}` and Windows temp folders (`C:\Temp\`, `...\AppData\Local\Temp\`) are temp.
  `perl` counts only with `-i` in an option cluster before its script (`-Mstrict -ne`,
  `-MList::Util=sum` are no change); `sudo`'s option values are skipped (`sudo -u user sed
  -i`); `gsed` is `sed`; a leading `> f.py` and `exec > f.py` write. A Bash call is its own
  green only when a test runs after its last change in it (a test run is never that change).
  On this repository's own transcripts (119 agents): output without flags and every line but
  `after green` byte-identical with each flag; 13 `after green` lines changed: 10 because a
  write through a variable pointed into a temp folder (an earlier change, or none, is now the
  last), 3 because the call's test ran before its last change or only in a here-document body.
  Left as documented: the whole-text Python rule; `bash -c`, `find -exec`, `git checkout` /
  `git restore` and `rm` are not seen.

### 43. Small wording and follow-ups (plugin 0.9.25)

Why: the research of items 38 and 42 named a few cheap fixes (concrete acceptance cases; context
files of one-line operational facts rather than overviews; a compaction summary that drops code
it can re-read), plus the review notes on items 40 (PR #77) and 42 (PR #78).

1. `living-plan`: a phase's acceptance names at least one concrete case (an input or action and
   the exact expected result) and, where known, the file or test that shows it; a bare user story
   is not acceptance. The template's `Acceptance:` line says so; `plan.py` is unchanged.
2. `manager-run-compact.sh` (PreCompact): both forms tell the summary to keep verbatim any
   subagent result not yet acted on (reviewer blockers not yet sent to a fix round: reviewers
   have no report file and the ledger holds titles only) and uncommitted work, and to leave out
   code, file contents and diffs in the repository and plugin skill or brief text; the kept
   lines (owner quotes, SHAs, ids, paths) are unchanged. Tested.
3. `create-vault`: always-read text (the index, any page the project's rules load every session)
   holds page links and one-line operational facts, never generated overviews; longer
   explanations go in topic pages. The generated code map is the exception.
4. Implementer brief: callers via `<code map> calls <name>`, then grep (was `query`); same word
   count.
5. Code map `calls`: the `text:` line adds `<k> in files not parsed as Python` (an entry point in
   `pyproject.toml`, a notebook, YAML); the coverage line adds code outside the repository
   (frameworks or tools calling it by name, other packages). The code-map `SKILL.md` is unchanged.
6. `usage.py`: carried chars walks only the compactions after each result (20,000 results: about
   a second, from some 15 s), output unchanged. Bash reads judge only the first command, split
   with `shlex` punctuation (an unquoted `;`, `|`, `&`, newline ends it; a quoted `>` is text):
   an output redirection to a file (`cat f>out`, `cat f 1> out`; not `2>` or `1>&2`), a
   here-document or `sed -i` with `-n` is no read. On one real session 5 of 103 `reads` lines
   changed from 0.9.24, each a correct reclassification. The docstring says a
   `compact_boundary` without `preservedMessages` counts as dropping everything (carried chars
   is then a lower bound there).

Not changed: the manager skill, the reviewer brief, the agents, `run-record.md`, `retro.sh`, the
eval suites, any ceiling.

### 44. Code map `explore` and the read rule (plugin 0.9.26)

Why: one real 9-phase run measured with item 42's `usage.py --tools`. Of all tool-result
characters carried in context across later requests, file reads (Read plus Bash `cat`, `head`,
`sed`) were 59% and searches 16%; test and build output 0.24% (already sent to log files). Most
reads were already ranged: the cost is how much is read and how long it stays (about 80-100
later requests). The largest single results were 33-55k-character whole-file reads, and
implementers re-read the same file 87 times. This builds item 37's second idea (item 38: explore)
in its simpler, name-based form; item 38's question form and the paid benchmark stay open.

- **What.** `codemap.py explore <name>... [--budget <chars>]`, live like `query` and `calls`,
  read-only, standard library. Per exact definition: `path:start-end <kind> <name>`, then the
  source of that range, line-numbered as `cat -n` (Python: the `ast` range from the first
  decorator; other languages with map symbols: to the next symbol at the same or lower
  indentation, at most 300 lines, marked `(end approximate)`). Over the budget left, a class
  prints its signature and members' ranges and a function its first lines, each with `body not
  shown: read path:a-b`. Then Python callers from `calls` (at most 10, `more: <k>`, the
  `possible` count) or `callers: not resolved for <language>; grep -n -w <name>`. A name in more
  than 3 files: headers only. No match: at most 5 near matches. Default budget 8,000 printed
  characters; every definition cut is listed as `cut: path:a-b <kind> <name>` (at most 40, then
  a count). `references/explore.md`; tests in `scripts/test_explore.py`.
- **Read rule.** The implementer brief's step 1: locate, then read (`<code map> explore
  <name>`, else `grep -n`), large files by range, unchanged files once (again after compaction).
- **Ceilings kept.** The code-map `SKILL.md` gains a two-line `explore` entry by rewording
  others (9,469 -> 9,499 characters of 9,500). The implementer brief: 1,355 -> 1,356 words of
  1,357, as `str.split` counts (`wc -w` in the C locale counts fewer); neighbouring step 1, 2
  and 5 sentences were reworded, every rule kept.
- **Review fix round.** Every definition of a repeated qualified name prints (`@overload` stubs,
  a property's getter and setter, a `def` per `if` branch; class members once per node); Python
  lines are split as `ast` counts them (a lone `\r` too), and a range past the end of a file says
  so; tracked source files not read are counted; an approximate range with no end within 300
  lines says the end is unknown; a definition near the budget is shortened to its header and a
  pointer before it is cut; a closing line says the printed source is the working tree now.
- **Second fix round.** Class members are found under `if`, `try` and `with` in the class body;
  a class signature stops before a member's decorator, a function signature runs to the line its
  body starts on; a no-match line counts files in languages without map symbols; the closing
  line says when the printed text is not byte-exact; the cut count line for one name in one file
  points to the file. The brief's query sentence now covers broad searches of any kind.
- **Third fix round.** A Python file with a UTF-8 byte order mark parses (`explore` only; `calls`
  unchanged); Python files that fail to parse are counted (only their column-0 definitions are
  seen); a file with lone `\r` line breaks gets a header note and the not byte-exact closing line;
  a no-match line says which pattern languages were searched by mapped symbols only;
  `explore x | head` exits quietly.
- **Not changed.** `query`, `calls`, page formats, the rules block, the search nudge, the
  reviewer brief, the agents, the manager skill, `run-record.md`, `retro.sh`, `usage.py`, the
  eval suites, any ceiling.
- **Next step.** Measure again with `usage.py --tools` on a run after this lands: read
  characters carried and re-reads per implementer, and how often agents call `explore`.

### 45. Code map C/C++ and Unreal Engine (plugin 0.9.27)

Why: item 41. The owner will use the map on Unreal Engine game projects and plain C/C++, where
`.c .h .cpp .cc .cxx .hpp .hxx .hh .inl` files had only a language label.

- **Symbols.** Line patterns over text with comments, strings and characters blanked, no
  compiler: functions (definitions and declarations, kind-tagged), classes, structs, unions,
  enums, namespaces (nested and `a::b`), `typedef`/`using`, `#define` macros, class members for
  `explore`; `template<>`, specifiers, attributes, out-of-class `Ret Class::Method`, signatures
  up to 40 lines; `#if 0` skipped, the first `#if` branch when all branches unbalance the braces.
  A declaration and its definition are one symbol with both locations.
- **Unreal.** `UCLASS`/`USTRUCT`/`UENUM`/`UINTERFACE`/`UFUNCTION`/`UPROPERTY`/`UDELEGATE` tags
  (compact, on the page and in `query`, `explore` and `calls`; Blueprint-visible members listed),
  `*_API` and `GENERATED_BODY()` skipped, `DECLARE_*DELEGATE*` types and log categories as
  symbols. A **Unreal Engine** page section: `.uproject`/`.uplugin`, each `*.Build.cs` module's
  public and private dependencies as written; with a `.uproject`, `Binaries/`, `Intermediate/`,
  `Saved/`, `DerivedDataCache/` and `.vs/` (plugins too) are not scanned; `.uasset`/`.umap`
  never read, and the page says Blueprint and level references are not seen.
- **Includes.** `#include "..."` resolved relative to the file, then module `Public/`,
  `Private/`, `Classes/` roots, then `include`/`src`-style folders; importers, `impact`,
  `changed` and "Most imported" use them. `<...>`, unresolved and computed includes are counted
  and named on a **C and C++ includes** page section; `query` says how many of a file's includes
  were not followed.
- **`explore`.** Brace-matched exact ranges, approximate when a file's braces don't balance;
  class members with ranges and where out-of-class definitions are; a definition shows its
  declaration's location. **`calls`.** Nothing resolved: definitions, every whole-word occurrence
  as `possible` (kind-tagged: call, member or qualified call, delegate binding, by name, string,
  macro), and the reasons on the `text:` line (overloads, templates, macros, virtual dispatch,
  function pointers and delegates, `#if 0` lines, delegate bindings, `UFUNCTION` reflection and
  Blueprints). `references/cpp.md`; tests in `scripts/test_cpp.py`.
- **Follow-ups from item 44.** `explore` prints the closing working-tree line only when source
  was printed; `explore.md` says only tracked files are searched, counts the head line in the
  budget and words the class signature rule plainly; `calls` strips a UTF-8 byte order mark
  before parsing, so such Python files are no longer `not parsed` (the only change to `calls`
  output for Python: files with a BOM); every action exits quietly on a closed pipe.
- **Unchanged.** Python, JavaScript and TypeScript output is byte-identical to 0.9.26 (a test
  pins it); the "Most imported" heading changes only when a C/C++ file is ranked. Code-map
  `SKILL.md`: 9,499 -> 9,498 characters of 9,500 (reworded). No ceiling raised.
- **Review fix round.** An unclassified brace block no longer continues the declaration before
  it (only `= {...}` and `x{...}` initializers do), so one miss never hides the next
  definitions: trailing return types with `::` (`-> std::string`), nested `noexcept(...)`,
  `decltype(auto)`, a parenthesised name, a function returning a function pointer, `>` in a
  template argument's parentheses, `EXPORT_MACRO template <...>`, a multi-line macro call before
  a declaration, and a 40-line head counted after leading macro lines. On fmt, `auto f(` lines
  missed: 254 of 1,117 before, 21 after (local classes in function bodies, explicit
  instantiations, a `{` in a trailing return type, a macro body). Also: `*_RetVal_*` delegate
  names; `X_Implementation` / `X_Validate` paired with the `UFUNCTION` `X`; `= default` /
  `= delete` members (never paired with a definition); conversion operators as members;
  `<...>` includes followed under the project's include folders (`impact` names `<...>`
  includes of the same file name it cannot follow); Python `SyntaxWarning`s from parsing
  repository files are silenced in `calls` and `explore`.
- **Review fix round 2.** Tails after a parameter list match each macro word whole (`\b`), so
  runs of `ABSL_...` or `ENGINE_DEPRECATED(...)` words no longer backtrack exponentially
  (`__attribute__((...))` and `__declspec(...)` accepted; template brackets matched three levels
  deep without overlap); timing tests pin it. Names hold no line breaks (multi-line template
  arguments are taken off before qualifying). Unreal include roots add the module folder, its
  parent and the `Build.cs` `PublicIncludePaths` / `PrivateIncludePaths` literals; an unresolved
  include whose path ends exactly one tracked file's path is a `possibly imported by` note on
  `impact` and `query` (never an importer), and the page counts such includes apart from
  engine, system and generated headers. A declaration pairs only with definitions as qualified
  or more, the nearest scope first, overloads by parameter count; an RPC declaration names its
  bodies. When braces don't balance, the scan that read further is kept; a stopped scan is
  marked on the page and in `explore` (`scan stopped at line N`). C++ names are echoed as typed
  (`A::b`).
- **Review fix round 3 (scaling).** Declaration pairing indexes declarations by name and
  enclosing scope and classes by last name part (was definitions x classes and x same-name
  declarations); includes are resolved once per (folder, form, path) through a path-suffix
  index, the nearest root winning and equally near different files left unresolved; one
  blanking pass with a first-character check, no per-line `#if` recomputation, regex-driven
  bracket scans. An open-source game engine (8,347 C/C++ files, 154 MB): about 25 s per
  action, was 2 to 2.5 min; the synthetic 100-module Unreal project 3.4 s, was 73 s. Also: an
  `=` inside parentheses (a default argument) no longer makes a block an initializer, C++20
  `requires` clauses and underscore-led tail macros (`__THROW`, `__wur`) are read, a chain of
  brace initializers is linear, a definition inside a class body pairs only with its own class,
  `explore`/`calls` take `~X`, `X::~X` and `operator==`, `calls` on a C/C++-only name uses
  C/C++ wording, and `<Lib/x.h>` resolves from the repository root when `Lib/` is a top-level
  header folder.
  No on-disk cache: repositories that size stay over 10 s per action (owner's decision).
- **Review fix round 4.** Includes starting with `..`, and `changed` after a diff that deletes
  files, no longer try every include root per include (files x modules): a `..` path is looked
  up by its remaining path ending, then the roots that many folders below the match; deleted
  paths get their own small path-ending index (not the tracked files plus the deleted ones).
  A synthetic Unreal project of 200 modules and 12,200 files: `changed` after deleting a header
  24.5 s -> 3.9 s, same output; 800 modules of `..` includes: 11.8 s -> 0.8 s; scale tests pin
  both (fastest of 3 runs for every ratio). `thirdparty`, `ThirdParty` and `3rdparty` join
  `third_party` as skipped folders (exact names, every language, also when walking a folder
  without git). **Changed on purpose:** a repository with vendored folders gets a `Not scanned:
  vendored folders (<n> tracked files: <folders>)` line on the map page (in the Unreal Engine
  section when there is one); in an Unreal project, `ThirdParty` `Build.cs` modules then drop
  off the Modules list and includes into them count as not found. Without such folders the
  page is byte-identical. Also: hidden friends (`friend ... f(...) {...}` in a class) are
  namespace functions paired with a namespace declaration; an upper-case macro call between
  the return type and the name is not the name; a `\` ending a line inside a comment keeps a
  `#define` going; `explore` and `calls` name a file whose scan stopped before a line naming
  the target; `calls` on an operator, destructor or constructor says implicit calls are not
  seen (also on `possible: none found`); suggested commands quote names with spaces, `~` or
  brackets and grep them with `-F`; `named without a call` replaces `passed or stored` for
  C/C++-only names. `references/cpp.md` adds a speed note: time one `build` before offering
  the pre-commit hook on a large repository.
- **Known misses.** Macros are not expanded (macro-made declarations, X-macros, a macro opening
  a brace); K&R C definitions; overloads and specialisations are separate entries; compiler
  include paths (CMake, `-I`) are not read; `Build.cs` conditions are not evaluated.
- **Follow-ups in 0.9.29** (review notes). An asm label after the parameters (`__asm__("x")`,
  `__asm(...)`, `asm(...)`) and a SAL annotation (`_Requires_lock_held_(cs)`, `_In_`, any
  `_Upper..._`) are tails, so an all-caps name before them (`MD5`, `DOIT`) stays the name;
  `inline friend`, `constexpr friend` (specifiers in any order) are hidden friends; `calls` on
  an operator does not match where the next character continues the operator token
  (`operator=` not in `operator==`, `operator<` not in `operator<<`; `operator==<T>` still
  matches); a vendored folder inside another skipped folder (`dist/vendor/`) is not listed or
  counted; outside git the `Not scanned: vendored folders` line now appears, its files counted
  on disk without reading them (a 50,000-file folder: about 0.03 s). Checked on 12 real C/C++
  repositories and two synthetic Unreal projects: symbol dumps identical except 7 hidden
  friends that were members; map pages identical except one page where three files list those
  friends; `calls` output changed only for `operator=` / `operator==`. Python, JavaScript and
  TypeScript pages and actions byte-identical (this repository, two TypeScript libraries and a
  Python one).

### 46. Code map parse cache (deferred)

Why: every action rescans every C/C++ file, about 6 to 8 MB of source a second on one core.

- **Trigger.** The owner's real project `build` takes more than about 5 s, or the pre-commit
  hook is used on a large C/C++ repository.
- **Key.** sha1 of the decoded text plus a parser fingerprint (a hash of `codemap.py`'s bytes);
  never git blob ids or mtimes.
- **Contents.** Per file: the symbols before linking, includes, counts, `stopped` and `clean`.
  `cpp_link` runs fresh on every run. Blanking stays lazy, done only for `calls` and `explore`.
- **Storage.** Under `git rev-parse --git-common-dir`; nothing outside git (no cache without
  it). JSON only, fail open (a bad or missing cache is a cold run), atomic replace; a Windows
  `PermissionError` on replace is ignored.
- **Tests.** A cold and a warm run give identical output.
- **Rejected.** Multiprocessing; per-action prefilters (they trip on RPC `_Implementation`
  linking, class detection and the near-match fallback).
- **Measured.** In an open-source game engine, its vendored folder is 4,597 of 8,371 C/C++
  files; with it skipped, `query` goes from 27.3 s to about 10 s.

### 47. Agent continuity and text accuracy (plugin 0.9.30)

Why (measured in real sessions): subagents write only the 5-minute prompt cache, so a resume of a
large agent after more than 5 minutes re-writes its whole context (one implementer was resumed at
159k after 16 minutes); hundreds of re-reads of unchanged files, mostly through Bash, cost more
than the code map saved; an accidental stop cancelled background workers for good and another
ended `completed` with no hand-back; 11 of 18 CHANGES REQUIRED phases in 0.9.x records were about
written text, not code, and owner words from a brief's `Rulings` leaked into plan decisions.

- **Agents.** worker, researcher, reviewer and fallback: `query` / `explore` / `calls` before
  grep, read by line range, never re-read an unchanged file. worker: long commands in the
  background with a log and an exact end marker, no polling, every wait loop with a timeout; WIP
  commits at milestones on its own branch, naming the next step; a named brief file read first.
  worker's and researcher's descriptions ask for the brief as a file path.
- **No report.** `references/no-report.md` names a resume refused because the agent "was stopped
  and won't be resumed" and a `completed` agent with no hand-back and an empty output file; after
  an interrupted orchestrator turn, check which agents are alive and tell the owner first.
- **Implementer brief** (ceiling 1357 -> 1467 words, owner-approved): step 5 searches the plan,
  vault and rules-named docs for an old statement the diff changes and checks each new statement
  against its source; a `Claims checked` report field; owner words in `Rulings` are quoted only in
  the phase's own row (`owner-decisions.md`: a quoted answer's Decided move goes in that
  dispatch's `Plan records`); the `Fix round` field carries `earlier:` rounds from the review
  ledger and the PR's commits (one clause in dispatch.md's Rotation); a long validation runs in
  the background and is waited for once, never polled, and multi-line scripts are written to a
  file and run, not inlined as a heredoc (one implementer spent about 3,000 s in poll loops).
- **Resume nudge** (default on, `MANAGER_RESUME_NUDGE=off`): a PreToolUse hook on SendMessage
  blocks once per session and target a message to an agent that ended its turn at 150k or more,
  or above 100k with a return over 5 minutes old (the Rotation numbers); a `Handoff:` message
  always passes. The input fields (`tool_input.to`, the `subagents/agent-<id>.jsonl` layout) were
  measured on real sessions, not documented.
- **usage.py.** The `map` line counts a word naming `codemap.py` through a variable assigned
  earlier in the same command, whatever reads it (a call, a `grep` or `sed` of the script, an
  `echo` too; corrected in 0.9.31: not only calls); an assignment word alone is no call; one Bash
  call is one map call at most, judged at its first `codemap.py` word. The `reads` line gets a
  trailing `bash re-reads unchanged` field. Review notes from 0.9.29: `pytest | tee out.txt` is its
  own green; an echoed test word (`echo "import pytest" > test_x.py`) is no test run; `/c/temp/` is
  temp; `env -u X` and `xargs -I {}` option values are no commands; `perl -V:i` is no `-i`; variable
  expansion is capped (256 variables, 4,096 characters each) and leading assignments are walked
  linearly. On this repository's own transcripts (one session, 122 agents): output without flags
  byte-identical; with every flag, every line but `map` and `reads` identical; every `reads` line is
  the old one plus the new field; 24 of 122 `map` lines changed, all from calls through a
  variable (`S=.../codemap.py; python3 $S build`) now counted, and assignment words or
  here-document script text naming `codemap.py` no longer counted.
- **Code map.** `operator new` and `operator delete` no longer match `operator new[]` /
  `operator delete[]`; outside git the vendored and Unreal counts say `files`, not `tracked
  files`. The rules block is `v3`: `explore` and `calls`, reads by range, a brief file for long
  work and a fresh agent over a large resume; the start hook names the `rules-hint` update.
  Old against new `build`/`query`/`explore`/`calls` output on seven local trees: five
  identical (one outside git, without vendored folders, so the `files` wording is not shown
  there; a test covers it); this repository and a 14k-file C++ tree differ only in `operator
  new`/`delete` occurrence counts and one possible line (5 and 2 diff lines).
- **Known misses.** usage.py follows no variable across Bash calls (a call's shell starts without
  them), counts a `sed -n` of `codemap.py` itself as a map call, and matches Bash re-reads by
  exact command text; the resume nudge cannot see a message's cost when the target transcript
  sits elsewhere, and a target interrupted mid-tool reads as running.

### 48. Planned for 0.9.31 (done in 0.9.31, item 49, except where noted)

- Done: a standard-library run-record format checker, run at run close through
  `final-report.md`, checking only the existing `run-record.md` rules.
- Done: that checker also flags review-ledger comments not in the `review-ledger <run-id> round
  <k>:` form, for lines that start with the ledger's name (a comment whose first words are
  something else is not seen).
- Done: rules from the cost analysis of long implementers (item 49: request economy, one full
  validation at the end, exclusive resources).
- Decision pending: a re-read nudge hook, decided only after the 0.9.30 Bash re-read numbers
  (`reads` line, last field) exist from real runs. A review of 0.9.30 found that matching Bash
  re-reads by exact command text under-detects modestly (the same range read through another
  command text is not matched), so those numbers are a lower bound.
- Done: usage.py's error signature no longer treats every failing Bash call's `Exit code N` as
  one failure.
- Done: batching independent reads and searches into one turn.
- Done: running the full test suite once at the end, not after every change.
- Measured, not changed: the implementer's `autoCompactWindow` (300000). In two long
  implementers the mean context was about 160k, peaks about 268k before auto-compaction, three
  compactions each, and every compaction was followed by re-orientation requests (re-reading the
  plan, the brief and the files in work). A smaller window compacts more often and pays that
  re-orientation more often; a larger one re-reads a larger context on every request. No change
  is made without a measured comparison of the two on the same kind of work.
- Done: a late integration gets targeted tests plus one full run, not repeated full runs.

### 49. Request economy, reviewer validation, record checks (plugin 0.9.31)

Why (measured in real sessions): long implementers made about one tool call per request, and
most requests returned under 2k characters while re-reading a 150-165k context; expensive reviews
spent most of their cache reads after the first validation request, in a serial install, suite and
static-analysis chain with log polls between; one non-code worker polled a shared Docker lock held
by another; 0.9.30 run records broke their own format.

- **Request economy.** worker, researcher, reviewer, fallback, the implementer brief and the
  code-map rules block (`v4`): plan reads first, batch independent reads and searches into one
  command or one turn of parallel tool calls, cap output, edit with Edit or small patches; the
  re-read rule holds again after a compaction. The implementer develops with targeted tests and
  runs the full validation once at the end (and once after an integration). Implementer-brief
  ceiling 1467 -> 1534 words (owner-approved, this text and the resource rule only).
- **Reviewer validation.** In the place the validation runs, one background script runs every
  required command (in parallel only when they share nothing) into one summary; the diff is
  read `--stat` first, then every hunk by path, with notes outside the repo to resume from after
  a compaction. Every earlier validation rule is kept. The orchestrator settles
  environment-gated validation before the dispatch (`Validation env` field). Reviewer-brief
  ceiling 1377 -> 1435 words (owner-approved, about +60).
- **Orchestrator.** Agents needing the same exclusive resource run one at a time, and worker and
  implementer hand back at once naming the holder; an integration gets targeted tests plus one
  full run; a validation-only re-review of a large or cold reviewer goes to a new reviewer.
- **usage.py.** A bare `Exit code N` first line is no error signature (the command's first word
  and the next non-blank line are); Bash re-reads see a read's own later change in the same
  command, `../` paths after an Edit and `cd x && cat f` as a read in `x`. On the local
  transcripts (one session, 124 agents), with every flag, every line but `errors` is
  byte-identical to 0.9.30; 36 of 124 `errors` lines changed, each with the same error count and
  1 to 4 more distinct signatures and as many fewer repeats (53 repeats in all).
- **record_check.py.** Flags run-record lines that break `run-record.md`'s rules, agents of a
  `usage.py` output missing from the record and, with `--ledger`, drifted ledger comments; run at
  run close from `final-report.md`.
- **Review notes from 0.9.30.** The resume nudge keeps its record out of the repository and the
  cwds, as the search nudge does; usage.py's docstring and item 47 say any word naming
  `codemap.py` through a variable counts, not only calls.

### 50. record_check.py: spaced `+` in `impl context` (plugin 0.9.32)

Why (measured on a real corrected 0.9.29 record): every rotated phase writes `impl context` as
`193242 + 47062`; 0.9.31 split that field on a bare `+`, so the spaces made each part a non-integer
and all 7 rotated phases were flagged `integer` (exit 1) on a record with no violation.

- `impl context` is now split on `+` with any spaces around it, like `review context`; a bad part
  (`150000 + 90k`) is still flagged. On that record: 0.9.31 7 lines, exit 1; 0.9.32 silent, exit 0.

### 51. Traceback signatures, reviewer validation start (plugin 0.9.33)

Why: 0.9.32's review notes. A failed Python script's output opens with `Traceback (most recent
call last):`, so 0.9.31's error signature still merged unrelated Python failures (on the local
transcripts, 2 of the 3 remaining repeats); trimming the reviewer brief in 0.9.31 dropped when its
validation script starts.

- usage.py: when the line after a bare `Exit code N` only opens a traceback, the output's last
  non-blank line (usually the exception) signs the error. On the local transcripts (one session, 128
  agents) only those 2 `errors` lines change, each with one more distinct signature and no repeat;
  every other line, with and without flags, is byte-identical to 0.9.32.
- reviewer-brief.md: the background validation script starts before the diff is read. Ceiling
  1435 -> 1436 words, the end of the owner-approved +60 over 0.9.30.
- Still open (from the same reviews, low impact): the `Validation env` field's values
  (`available`, `not here`, `none`) are not defined in review-round.md; a read's own `> out` or
  `| tee` counts as a change of the file it reads (re-reads under-counted); a PR comment whose
  prose starts with "review ledger" is flagged; `numbers()` accepts a dangling or doubled `+`.

### 52. Reviewer `(when:)` triggers before the validation script (plugin 0.9.34)

Why: 0.9.33's review note. The reviewer starts its validation script before reading the diff,
but a `(when: <trigger>)` command is required only if the diff matches the trigger.

- reviewer-brief.md: the trigger is judged from the diff's `--stat` before the script starts;
  still run it when in doubt, and run it later if a hunk read afterwards matches. Ceiling
  1436 -> 1451 words (owner approved +20 for this).
- Not changed: leaving the shared checkout detached. reviewer-brief.md already says never to move
  the checkout; the case seen came from a hand-written review dispatch that asked for
  `git checkout --detach`, not from the plugin's brief.
- Still open: usage.py signs a traceback by the output's last line, which is not the exception
  when output follows the traceback or the message spans lines (a real repeat can be missed);
  the last unindented line after the final `File` frame would be exact.

### 53. Researcher brief and dispatch fit check (plugin 0.9.35)

Why: a session sent a researcher an inline prompt asking for more than one report could hold,
about a question only a measurement of the project's own data could answer; neither the session
nor the researcher said so before the work started.

- researcher.md description: beyond a one-line lookup, the brief goes to a file with one main
  question, the decision it feeds, what is known or ruled out, and a scope one report can hold;
  first check that research can answer it (what needs code execution or a computation beyond
  read-only commands goes to a worker). The fields sit in the description, not in a
  reference file: the manager loop doesn't dispatch the researcher, and the sessions that do
  never read the manager's references.
- researcher.md body: when research can't answer the main question or the questions won't fit one
  report, the report's first line says so, then the main question is answered first.
- dispatch.md: **Dispatch fit check** (named apart from review-round.md's pre-dispatch
  checkout) before a dispatch outside the loop's own (the loop's implementer and reviewer
  dispatches are never replaced or skipped): right agent type, a cheaper or more decisive path,
  dependent work after the measurement it needs, facts found by a command or an agent instead of
  asked, only decisions put to the owner. An owner-asked dispatch judged unnecessary is held
  (one working-notes line) behind one line with the reason and the alternative, worded so `yes`
  takes the recommendation and `no` sends it as asked; the question blocks only that dispatch
  (no stop, other ready phases keep running), and unanswered at run close it is listed in the
  final report's owner decisions without a `D<n>` number. The question ordering and the "facts
  are the agent's, decisions the owner's" split follow the ideas of Matt Pocock's MIT `grilling`
  skill; no text is copied.
- Cost: the researcher description grows by 50 words, loaded in every session with the
  plugin enabled.

### 54. Owner-asked dispatch pushback outside manager runs (plugin 0.9.36)

Why: 0.9.35's **Dispatch fit check** is read only in manager runs, but the plugin's agents are
sent in plan-less sessions all the time; there the main session sees only agent descriptions.
The owner approved the extra default cost.

- worker.md and researcher.md descriptions: one shared sentence; a dispatch the user asked for
  and the session judges unnecessary (or sees a cheaper path for) gets one line first, worded so
  yes takes the alternative, then a wait. Cost: +41 words (worker) and +35 (researcher), loaded
  in every session with the plugin enabled.
- worker.md description and the general-purpose hook message: the worker also takes a task that
  runs code to measure something (0.9.35 sends such measurements to it).
- 0.9.35 review notes: dispatch.md's held dispatch is listed in the final report's batch (no
  longer "at run close", which the batch itself keeps open) and asked so a plain yes in the
  owner's language takes the recommendation; final-report.md names held dispatches in that batch;
  the researcher answers what research can when it can't answer the main question.

### 55. Owner questions in rounds (plugin 0.9.37)

Why: the owner asked to take the rest of what applies from Matt Pocock's MIT `grilling` skill
(ideas only, no text copied); 0.9.35 took the measure-first ordering, facts-vs-decisions and the
yes-takes-the-recommendation wording.

- owner-decisions.md **Asking the batch**: a decision whose options depend on another one still
  open in the batch waits for the next batch or is asked as conditional on the recommendation; a
  bare yes (`evet`) accepts every recommendation, and the template says so.
- living-plan SKILL.md step 1: each best guess is worded so a yes confirms it; a question that
  depends on another open one waits for the next round or is conditional; a fact still being
  looked up holds only the questions that need it.
- Not taken: exhaustive interviewing until every branch of the design is visited; living-plan
  already ends in the owner's review, and a manager run is autonomous.
- PR #90 review notes: the agents' pushback sentence ends "hold that dispatch until answered"
  (not "wait", which in a manager run would read as a stop; +4 words each in the default
  descriptions); the worker's examples in README and the hook message sit next to "changes files".
  "the user" in that sentence is kept on purpose: a plan-less session has a user, not an owner.
- Done in 0.9.43 (item 61): the code-map rules block (`references/setup.md` and its copy in
  `codemap.py`) said the worker is "for work that changes files"; the v5 block adds measurement.

### 56. Long jobs across a hand-back, review line, resume nudge per return (plugin 0.9.38)

Why: a retro of a worker-heavy project showed workers still polling after 0.9.30 and many cold
wakes from their own background jobs, most of them waiting on jobs longer than 5 minutes; the
resume nudge's one block per session and target let a later, larger resume through.

Measured first (Claude Code 2.1.333, Linux; the detached path, `Start-Process` included, was
verified on Windows in 0.9.46, see 64):
- a synchronously dispatched worker's `run_in_background` job is killed when the worker hands back
  or ends its turn (the Bash result says so), and the hand-back reaches the caller at once;
- dispatched asynchronously, the job survives and its notification wakes the worker again later;
- a job started with `nohup` or `setsid ... &` survives the hand-back and wakes no one;
- this harness already refuses a foreground `sleep` of about 30 s or more.

Changes:
- worker.md: a job of about 5 minutes or less runs in the foreground with the Bash tool's
  `timeout` set (default 2 min, max 10 min); a longer one is detached, writes a log ending in an
  end-marker line, and the worker hands back with the log path, the marker, a check command and
  the remaining steps; no wait-only background job, no timed chunks, no turn that ends on
  "waiting"; the hand-back tells the caller how to check and when to resume vs send a fresh worker.
- researcher.md: the same rule in one bullet. Descriptions unchanged.
- worker.md final message: a `Review: not needed (...)` / `Review: recommended (...)` line from a
  mechanical gate (<= 20 changed lines, light files only, no test deleted, validation green).
- implementer-brief.md and reviewer-brief.md: never end the turn while an own background job runs;
  when only waiting is left, one foreground wait per call (at most 540 s). The implementer brief
  sets the Bash `timeout` parameter here; the reviewer brief's wait still ended on a non-empty
  summary and named no Bash `timeout` parameter: both landed in 0.9.39 (item 57). Owner-approved
  ceilings: 1534 -> 1567 and 1451 -> 1481 words (counted with Python `split()`, as the test does;
  an earlier `wc -w` count understated both).
- resume_nudge.py: the block is keyed on the target's last return (its message id), so each new
  return over the thresholds asks once again; the resend escape is kept.

Next: 0.9.39's polling hint must not flag the briefs' foreground marker wait (one loop, foreground,
`timeout` <= 600, sleep >= 10, waiting on a marker or summary file); 0.9.41's `waits` line counts
those waits apart from polling.

### 57. Polling hint hook (plugin 0.9.39)

Why: polling persisted after 0.9.30's rules: a retro still found foreground poll loops in most
workers, and background jobs that only wait (each wakes its agent again later) grew. A rule in the
agents' text was not enough; a hook sees the command itself.

Change: `hooks/poll-hint.sh` (PreToolUse on Bash and PowerShell, every session) with
`skills/manager/scripts/poll_hint.py`. It blocks once per agent (session, agent id, transcript; a
marker in the search nudge's state folder) a command that polls: a foreground `until`/`while` loop
that sleeps, a `for` loop that sleeps and tests a file or log (not a download or push retry), two
such loops in one command, a PowerShell loop with `Start-Sleep` (no PowerShell form is allowed), and
a `run_in_background` command that is only a wait loop at any timeout (a job doing real work
passes). The line says to run the job in the foreground with the Bash tool's timeout set, else to
detach it with an end-marker log and hand back, or, in a manager brief, one foreground marker wait
per call; repeating the command runs it. It fails open; `MANAGER_POLL_HINT=off` turns it off and no
agent-visible message names it (`test_hook_silence.py`).

Exemptions (owner decision), foreground only:
- a marker wait: one loop inside `timeout N`, N <= 600 s, every sleep >= 3 s (10 s until 1.0.60,
  entry 180), testing a marker or summary file (grep, test, `[ -s`/`[ -f`, ls, cat, tail): the
  briefs' `timeout 540 sh -c 'until grep -qx <marker> <log>; do sleep 15; done'`;
- a service readiness wait: one loop inside `timeout N`, N <= 300 s, every sleep <= 5 s, probing
  curl, wget, nc, pg_isready, `redis-cli ping` or docker health/inspect.

Not taken: a flag on a plain foreground `sleep N`: the harness already refuses a long one
(measured in 0.9.38). Outdated, 2026-12-23: since Claude Code 2.1.349 a long one runs and moves to
the background at its timeout. Still no flag, it is no poll loop; reopen when a retro shows long
plain sleeps.

0.9.38 review notes fixed: the reviewer brief's wait is now `until grep -qx <marker> <summary>`
on a summary that ends in an end-marker line (a non-empty summary may be partial), with the Bash
tool's `timeout` parameter at 600000 ms, and "never poll" right after a poll loop became "no other
wait". Its 1481-word ceiling is kept by rewording the same paragraph. Item 56 now says which brief
set the Bash `timeout` parameter when.

Review fixes before merge: quoted strings (commit messages, PR bodies, `echo`) and here-document
bodies are data, except the script of `sh -c`/`bash -c`/`zsh -c`/`dash -c`/`pwsh -Command`, parsed
as code; only a lone `&` right after the loop's own command detaches it (an `&` in a URL or after
another command doesn't); a `for` loop is a poll only when it tests a file or log, so a
`curl`/`git push` retry passes.

Not verified: PowerShell at runtime and Windows (the tests are POSIX sh); the parse is a light
tokenizer, not a shell.

### 58. Context-cost doc and owner-question wording (plugin 0.9.40)

Why: MCP tool schemas were measured as a large share of an empty desktop-app session (42.4k of
113.2k tokens, about 37%), which a user setting removes, and the 0.9.37 review left five notes
(17-21) on the owner-question rounds.

Change:
- `docs/context-cost.md` (with a README paragraph linking it): the measurement (one desktop-app
  setup, 2026-12-01: empty session 113.2k to 85k tokens, MCP tools 42.4k to 11.8k after a
  project-level deny of `claude-code-remote` and `Claude_Browser`), where to deny (browser per
  project in a git-ignored `.claude/settings.local.json`, the remote server at user level, since a
  user-level deny cannot be re-allowed per project), what the remote deny loses, that the plugin's
  agents already exclude both servers, a paste-ready prompt and how to undo it.
- Note 17: `SKILL.md` step 2 now batches only unresolved decisions once no ready phase is left,
  and one hinging on an open one waits a round or is conditional (17,599 of 17,600 characters);
  **Asking the batch** opens with one batch per round. The living-plan skill asks "in batches",
  one per round.
- Note 18: `owner-decisions.md` **Asking the batch**: a deferred decision stays visible as its own
  line (`D4 sonraki turda (D3'e bağlı)`), also in the template.
- Note 19: a conditional names its condition by item number and D id (`1/D3 = A ise: ...`) and
  lapses to the next batch when the answer fails it; answers may use the item number or the D id.
- Note 20: a re-asked unresolved or conflicting Decided entry goes in with a recommendation, so a
  bare `evet` covers it.
- Note 21: the README's three "one batch" lines now say batches, a later round for dependent ones,
  and that a bare `evet` accepts every recommendation.

Tests: `hooks/test_text_rules.py` pins the new texts, the README wording and the doc (prompt fence,
undo line, no personal paths or emails).

Left: the context-cost numbers come from one setup; whether `SendMessage` still delivers with the
remote server denied is untested.

### 59. usage.py waits, after-green, error signatures, record_check header (plugin 0.9.41)

Why: measuring how agents wait (notification wakes, poll loops, resume-nudge blocks) needed a
line of its own, and the after-green, error-signature and record-check heuristics had known false
results: report and scratchpad writes counted as edits, background launches and `| tail` runs as
green, and every missing file shared one error signature.

Change (`skills/manager/scripts`):
- `usage.py --tools`: a `waits` line per agent, after `map`: notification wakes, wake-only
  requests (episodes of at most 3 requests after a wake with no edit, no hand-back and waiting
  text), foreground poll commands, foreground marker waits (counted apart), background poll-loop
  commands, and on the sender's line resume-nudge blocks, resends of the same message within 60 s
  and blocks followed by a fresh Agent dispatch. The command counts use `poll_hint.classify` (new;
  `flagged` now calls it), so the hook and the measurement agree; a readiness wait counts in none.
  The nudge is recognised by `resume_nudge.LINE`'s fixed parts.
- `--after-green`: a write outside the call record's `cwd` (taken as the repository) is no change;
  a `run_in_background` launch is never green; a test piped into `tail`/`head` or followed by more
  commands after `;`, a newline or `&` is green only with a pass summary (pytest, unittest, cargo,
  go) in the result's last 20 non-blank lines; a Read or bash read of a log with a pass summary is
  green; wrapper scripts named `*test*`/`*valid*` (`.sh`, `.ps1`, `.py`) run by sh, bash, pwsh,
  powershell or Python are test runs. The `echo $?` log form is unchanged.
- `errors`: an `Exit code N` signature uses the output's last non-blank line; a traceback uses the
  last unindented line after the final `File` frame; Read `File does not exist` / `File content (N
  tokens) exceeds` and `ls: cannot access` keep the file's basename.
- `record_check.py`: `check_usage` skips the `usage | agent | role | ...` column line; `numbers()`
  flags empty parts (`150000 +`, `++`) in both context fields.
- `poll_hint.py` (0.9.39 review notes): the rest of a detached `sh -c` script after the loop no
  longer makes it a foreground wait; `${#a}` is code, not a comment.

Not done: the `tools()` re-read rule's `elif` for a read's own redirect/tee (a read piped into
`tee` still drops its own entry; left as is).

Review round 1: `masked` judges every test run, not only the last (`pytest a; pytest b`), and a
result whose shown text holds a failure summary anywhere is never green (the `echo $?` log form
aside); a log read is green only for a `.log`, `.out` or `.txt` file; the `Exit code N` signature
takes the last line after a trailing system reminder is dropped; a wake that calls Agent, Task or
SendMessage acts; a fresh dispatch counts only within 10 minutes after the block. Documented: the
repository root is the record's `cwd` (after a `cd` into a subfolder, or for a worktree outside
it, writes are judged against that `cwd`).

Tests: `test_usage.py` (`Release0941Test`, `FixRound0941Test`), `test_record_check.py`,
`hooks/test_poll_hint.py`, on synthetic transcripts and commands.

### 60. Light review tier (plugin 0.9.42)

Why: owner decision D1 = A, review where it is worth it. A tiny change (copy, markup, a one-line
fix) paid the full fixed cost of a phase: two fresh subagents and two full validation runs. Kept:
never one verdict for several PRs (`references/dispatch.md`), no batch PR review.

Change, per item of the handoff:
1. Batched phases: `living-plan` SKILL.md **Phases**: tiny changes are never their own phase
   (fold into the next phase in the same area, or one batched phase). `references/dispatch.md`
   **Batched phase**: during a run, at most 3 not-started, consecutive (from the lowest-numbered
   ready phase), independent phases, expected small, same area and `Risk:` level, merged into one
   PR; no plan-only PR and no new id; `Living plan: <path>, phases <a>, <b>, <c> (read each listed
   phase)` to both agents; the PR marks all done with one change-log line naming the merge; one
   clause on how it differs from series mode. The briefs had no words for it, so the dispatch
   line itself says "read each listed phase".
2. Gate (`references/review-round.md` **Light check**): small change, light files only (the list
   `agents/worker.md` keeps, asserted equal by a test), no test file deleted, validation green at
   the candidate (implementer's `Validation`, plus CI check-runs where the project has CI, named
   in the comment beside the ledger line), `Risk: standard`; any miss or doubt → normal review.
3. SKILL.md: the light gate is the one exception to "every candidate SHA a fresh reviewer" and to
   "you do not review"; step 3 reads the gate in `review-round.md`.
4. SKILL.md step 3: "A light check's ledger entry `PASS (light check)` is your own, and lands only
   through the gate." The pinned invariants are unchanged; the test only gained entries.
5. The manager description is unchanged (no default-cost change).
6. `references/brief-light-range.md` (new, triggered by the `Light-checked since last full
   review: <base>..<end> (PRs #a, #b) | none` field): the reviewer notes the range unless it holds
   a real defect (a `light range:` note, a fix phase, never a blocker of the PR under review); a
   validation failure caused there is `fail, light range: <tests>` and doesn't count against the
   current diff. Base and end are default-branch heads before the first and after the last light
   landing (never a squash commit); the base is written in the PR comment beside the light ledger
   line.
7. Run-end audit (`review-round.md` **Run-end audit**, pointed to from `final-report.md`): one
   fresh reviewer when a run ends with light-checked changes and no full review after them; PR =
   the last light PR with head branch = the default branch and no `gh pr diff` fallback; Living
   plan = `phase run-end audit (phases <a>, <b>)` with each merged id; lands nothing, gives no PR
   a verdict; ledger line on the last light PR; a defect becomes a fix phase.
8. `run-record.md` (owner-approved exception to the run-record rules): a light row has rounds
   `0`, verdicts `PASS (light check)`, review context `0`, model rev `none`; a batched phase is
   one line `<a>+<b>+<c>` counted as 1; the audit gets a `usage` line only, and the summary's
   review total includes its context.
9. Ledger: `review-ledger <run-id> round <k>: PASS (light check) at <sha>; blockers: none`, `<k>`
   counted as before (normally 1; never `round 0`). `record_check.py`'s LEDGER regex accepts that
   verdict text and nothing else new; the shape is unchanged.
10. Ceilings, measured with `len(text)` and `len(text.split())`: SKILL.md 17,599 → 17,591 of
    17,600; reviewer-brief 1481 → 1479 of 1481; implementer-brief 1567 (unchanged). No raise.
    Space freed by rewording (no rule dropped) is listed in the PR.

Tests: `hooks/test_manager_compaction.py` (`LightReviewTierTest`, two added invariants, eight
`brief-*.md` files), `skills/manager/scripts/test_record_check.py` (light row and ledger form).

Fix round 1 (review of PR #96):
- B1: the batched phase's other `done` status lines and its change-log line go in the dispatch's
  `Plan records` (`dispatch.md`), so the briefs allow and check them without new words.
- B2: a gate condition: `Plan change` and `Setup` were `none`, and `Plan records` `none` or only
  a batched phase's own status and change-log lines; a plan-only or setup PR, or one carrying an
  owner record, never takes the light gate (`review-round.md`, `owner-decisions.md`).
- N1: a failure blamed on the light range counts so only when the same test also fails at
  `<end>`, with that evidence; otherwise it counts against the current diff
  (`review-round.md`, `brief-light-range.md`).
- N2: the orchestrator adds a fix phase through `plan-only-pr.md`; one the run cannot reach, and
  an audit whose validation is `not run`, are reported as such in the final report
  (`review-round.md` **Fix phase**, `final-report.md`). `CLAUDE.md`, `AGENTS.md` and anything
  under `.claude/` are never light files (`agents/worker.md` and its copy in `review-round.md`).

Fix round 2: the batched status lines read `done (PR #<this PR>)`, the implementer fills in the
number and the reviewer accepts exactly that substitution (`dispatch.md`); a gate bullet: the
diff's living-plan edits are only this phase's status line and the `Plan records` lines
(`review-round.md`); the `<end>` evidence comes from a second worktree `<worktree-dir>-end`, only
when a Worktree dir is given, else the failure counts against the current diff
(`brief-light-range.md`).

Fix round 3: a gate bullet: the phase had no earlier review round (no ledger line but
`INTEGRATE`), so the light check never replaces a re-review (`review-round.md`); reviewer-brief's
Plan records rule reads "exactly (placeholders filled)" (1479 -> 1481 of 1481 words); each merged
phase of a batch must be ready (`dispatch.md`); README lists the plan-edit and no-earlier-round
conditions.

Fix round 4: `establish-state.md` item 5 restores an open light range in a new session (a
`PASS (light check)` ledger line with no reviewer verdict after it; base from its `Light check:`
line); the final report names an open range not yet reviewed and an audit that ended **no
review** twice; manager-retro counts light rows apart from reviewed phases (a batched row is one
row, the audit's usage line has no phase); series mode: "own fresh reviewer (or the light gate)";
README: a batch lands on one review or the light gate, every merged phase ready.

Not verified at runtime: no manager run has used the light tier, the batch or the audit yet.

### 61. Code-map rules block v5: worker scope (plugin 0.9.43)

Why: note 22 of the 0.9.37 review (item 55 "Still open"): the rules block said the worker is
"for work that changes files", while the worker's description also covers running code to measure
something.

- `codemap.py` `RULES_BLOCK`: "`manager-plugin:worker` for work that changes files or runs code to
  measure something" (the clause wraps to one more line: 17 lines); `RULES_VERSION` 4 -> 5.
- The template in `skills/code-map/references/setup.md` and the marker in the manager's
  `references/code-map-check.md` move to v5.
- Tests: `test_block_v5_lines` (the worker clause, 17 lines) and
  `test_rules_hint_upgrades_a_v4_block` (a v4 block is version 4, below the template, and
  `rules-hint` rewrites it to v5).
- Owner cost: every project with a v4 block gets the SessionStart "rules block ... older" line
  once per session until the owner runs `codemap.py rules-hint` there (README says so). The line's
  text and length are unchanged (it names neither version).

### 62. Light-range safety, after-green leftovers, manager description (plugin 0.9.44)

Why: notes N1-N3 of the 0.9.42 round-5 review (a run-end audit whose validation was not run read
as closing the range in a new session; a crash between landing a light PR and posting its ledger
line lost the range; the open-range scan had no lower bound), notes 1-3 of the 0.9.41 round-2
review (after-green false greens), and the owner's wording for the manager description.

- Description (owner approved): the manager skill's "gated by a fresh, independent exact-SHA
  reviewer subagent" -> "gated by fresh exact-SHA reviewers or light checks" (74 words both);
  `plugin.json`'s "with fresh implementer and independent exact-SHA reviewer subagents" -> "with
  fresh implementers, exact-SHA reviewers or light checks" (272 words both). No test pinned the
  old wording. Fix round 1: `marketplace.json`'s two copies (out of sync since 0.9.6) got the same
  change (17 and 238 words, before and after).
- `review-round.md` **Unrun audit** (run-end owner rules changed, owner approved): an audit whose
  validation stays `not run` posts `<verdict> (validation not run)`, never a plain `PASS`, and
  does not close the range (the notes line stays; the next full review or the next run end's
  audit covers it). A verdict clears the range only with its validation run. `final-report.md`
  names such a range open, not reviewed. `record_check.py` LEDGER accepts the suffix on `PASS`,
  `PASS WITH NOTES` and `CHANGES REQUIRED` only.
- `review-round.md` **Light check**: the ledger line and its `Light check: ...; light range base`
  line go on the PR before it lands (only the base is needed); a failed landing leaves a harmless
  line on an unmerged PR, as the scan reads merged PRs only.
- `establish-state.md` open light range: only a verdict whose validation ran closes it; the scan
  walks merged PRs newest first, skips those without a `review-ledger` line (fix round 1, the
  orchestrator's ruling: a PR merged by hand or by a bot stopped the scan and dropped an open
  range), and stops at the first PR whose ledger holds a closing verdict (a landing review or a
  run-end audit line whose validation ran) or after the 50 most recent merged PRs (a fixed
  bound); within one session the working-notes line wins.
- `usage.py --after-green`: `filtered()` (a test run piped, through any `tee`, into another
  command, or followed by `||`) needs a pass summary as `masked()` does; `log_read()` judges every
  command of a Bash log read (a `cd`, and `tail`/`head` reading the pipe, aside); `unreminded()`
  cuts only a trailing system-reminder block (from the last line that starts with the tag, when
  the block runs to the end), so a tag a test prints hides no later failure. Fix round 1:
  `pieces()` ends a subshell's last command with the operator after its `)`, so `(cd sub &&
  pytest -q) || true`, `(pytest -q) | wc -l` and `(cd sub && pytest -q) | tail -1` need a pass
  summary as their bare forms do.
- Tests: `test_an_unrun_audit_never_closes_the_range`,
  `test_the_light_ledger_line_comes_before_landing`, `test_unrun_audit_ledger_form`,
  `Release0944Test` (three tests); fix round 1: `test_the_scan_skips_ledger_less_prs`,
  `test_marketplace_mirrors_the_plugin_description`,
  `test_a_test_run_in_a_subshell_counts_like_a_bare_one`. No existing assertion changed (fix
  round 1 replaced the scan sentence's pin, added in this release).

Still open: review note N2(b) of 0.9.42 (an audit's CHANGES REQUIRED posted before its fix
phase's plan-only PR is opened; a session ending in between keeps the blockers only as titles).
An unclosed `<system-reminder>` line followed by output still cuts that output (kept for the
0.9.41 assertion; the harness always closes the tag).

### 63. Rules-version hint offers the update (plugin 0.9.45)

Why: the owner asked that the SessionStart line about an outdated code-map rules block offer the
update instead of only naming it (owner-approved SessionStart output increase), and notes N1-N3
of the 0.9.44 review (PR #98).

- `codemap.py` `session_hook` (hook `codemap-rules-version.sh`): the line now tells the session,
  unless a manager run is starting (its setup PR does this), to ask the user once, in their
  language, whether to run the named `rules-hint` command and commit the change, and to run it
  only on a yes. Still printed only for an outdated block, one line, no env switch, nothing
  written, fail open. Length with synthetic inputs (script `/p/codemap.py`, top `/r`, an outdated
  `AGENTS.md`): 193 -> 297 characters with `--root`, 212 -> 316 without (a top folder that
  cannot be quoted). The docstring, the hook header, `references/setup.md` and the README
  describe the offer; the 0.9.43 upgrade paragraph says the session now offers it.
- N1, `usage.py` `pieces()`: a `)` merged with the operator after it (`)|`, `)||`, `)` and a
  newline) is split into `)` and the operator, and a redirection after a subshell's `)`
  (`2>&1`, `> o.log`) joins its last command, so `(cd sub && pytest -q)|tail -1`,
  `)||true`, `) 2>&1 | tail -1`, `) 2>&1 | grep -c passed` and `)` + newline + `echo done` need
  a pass summary as their bare forms do; `(cd a && pytest) && echo ok`, `| tee o.txt` and a bare
  subshell stay green.
- N2, `usage.py` `test_run()`: a simple command that is only a redirection (no words before it)
  is no test run, so `--after-green` no longer crashes (IndexError in `wrapper_test([])`).
- N3, `establish-state.md` item 5 and README: a scan that reaches the 50-PR bound without a
  closing verdict tells the owner the light-range check stopped at the bound.
- Tests: `RulesVersionHookTest` `test_old_unversioned_block_prints_one_line_with_the_command`
  (its exact-text assertion changed to the new line, and its "information, not an order" check
  removed, both allowed by the brief) and new
  `test_the_line_offers_the_update_once_and_not_in_a_manager_run`; `test_hook_silence.py` checks
  the line is among the scanned hook messages; `Release0945Test` (two tests: merged and
  redirected subshells, a redirection-only piece in `--after-green`);
  `test_the_owner_hears_when_the_scan_hits_its_bound`.
- Fix round 1: after a `)`, `pieces()` joins only redirections (an operator starting with `<`,
  `>` or `&>`, a descriptor digit before one, and the operator's target) to the subshell's last
  command; any other word starts a command as in 0.9.44 (`case $x in a) sed -i ... ;; esac` is an
  edit again, `echo $(date) cp a.py b.py` splits as before). `test_run()` skips redirections
  before the command word (`> o.log pytest -q` is a test run). Two lines over 100 characters
  (the hook header, a README line) rewrapped. Tests: `test_only_a_redirection_joins_a_subshell`,
  `test_a_leading_redirection_is_skipped`.

### 64. Cheap ignored-data guard; Windows findings (plugin 0.9.46)

Why: a run on Windows 11 with a checkout holding large dependency folders took about 45 minutes
per **Ignored-data guard** measurement (`du -sk` over 135 top-level ignored entries, about
3.1 GB), so the baseline had not finished before the first dispatches and the rule was in effect
skipped (owner-approved narrowing; it stays a stop rule).

- `references/dispatch.md`: the guard no longer walks directories. From the same
  `git ls-files --others --ignored --exclude-standard --directory` call it records, per top-level
  entry, a file's byte size (`wc -c <`) or whether a directory is non-empty (`ls -A`, first entry
  only), writes the sorted list to
  `~/.claude/manager-runs/notes/<session>-ignored-<id>-before.tsv` (`-after.tsv` after the
  dispatch; one pair per dispatch, removed only when nothing calls for a stop) and prints one line:
  entries, file KiB, non-empty directories. After the dispatch
  `LC_ALL=C comm -23 <before> <after>` names each entry that vanished or changed; an unexplained
  vanished entry, shrunk file or emptied directory is a stop. It states that a deletion inside a
  directory that leaves it non-empty is no longer seen. Same
  failed-measurement rule (a git error, or `0 ...` where the checkout holds ignored data).
- SKILL.md: "(fork mode may still run it in the background)" -> "(it may still run in the
  background)": an Agent call can come back as launched in the background in any mode (seen on
  Linux and Windows). No test pinned the old phrase.
- Tests: `IgnoredDataGuardTest` pins the new command's shape (no `du`, no `find`, `ls -A ... |
  head -n 1`, `wc -c <`, sorted list file), checks the list and summary with spaced and
  dash-led names, runs it before and after shrinking a file, emptying a directory, deleting a
  file and an empty directory, and checks that a deletion inside a non-empty directory is not
  reported; outside a repository it fails and writes no list.
- `test_moved_rules_exist_exactly_once`: its pinned phrase "A drop the dispatch can't explain"
  became "an emptied directory the dispatch can't explain" (allowed change).
- Fix round 1 (review of PR #100): one list pair per dispatch, so parallel dispatches no longer
  overwrite each other's baseline (`test_parallel_dispatches_keep_their_own_baselines`: A before,
  a loss, B before, A after names the loss); names git quotes are counted but not measured (`f ?`;
  a directory with such a name is never seen emptied;
  `test_a_quoted_name_is_counted_but_not_measured`);
  an entry that vanished because the subagent's own untracked output made git list a directory's
  files instead falls under the existing exemption; `comm -23` also lists grown files, no stop;
  the list path is absolute or an unquoted `~`, never single-quoted.
- Fix round 2: the pair is removed only when nothing calls for a stop; on a stop both lists stay
  and the report names both paths. A missing before or after list is a failed measurement.
  `<id>` is the phase id, else a label unique among running dispatches (`<role>-<n>`).

Windows findings from that run (Claude Code 2.1.330):
- The detached path works there: `nohup sh -c ... &` from Git Bash and
  `Start-Process -WindowStyle Hidden powershell ...` both survive and neither wakes the agent.
- Agent calls always returned as launched in the background (no synchronous dispatch). A worker
  that hands back with a live `run_in_background` job is woken when the job ends; its second
  hand-back is refused and the parent gets a second notification.
- The worker has no PowerShell tool (PowerShell only through `powershell.exe` from Bash); a
  foreground `sleep 35` was not refused (expected: not a loop).
- Not verified on Windows: the plugin's unit tests (the auto-mode classifier refused the run) and
  the rules-version SessionStart line (not seen in that session; cause unknown). Both checked
  later; see 65.
- Misfit: a plan whose phases are table rows, not sections; `plan.py phase` does not apply.
- Cost: the orchestrator was about two thirds of the run's cache reads (one session that also ran
  the guard measurements; not separated).

### 65. Windows test portability; setup-branch and branch-name rules (plugin 0.9.47)

Why: the six unit-test suites were run on Windows 11 (`py -3`) from Git Bash and from PowerShell.
Git Bash: 9 non-passing tests in 4 causes; PowerShell (no `sh` on PATH): 133 more errors. The hooks,
the guard and the SessionStart lines themselves worked. A real run's retro found two rule gaps.

- `codemap.py` `main()`: on Windows a write or flush to a pipe its reader closed raises
  `OSError` with `EINVAL`, not `BrokenPipeError`. During an action `sys.stdout` is wrapped
  (`PipeStdout`): `EPIPE` or `EINVAL` from a stdout write or flush becomes `BrokenPipeError` and
  ends quietly (stdout to devnull, exit 0); the same errors from anywhere else, and any other
  `OSError`, still propagate. Tests fake each case (`PipeTest`), so Linux covers the Windows one.
- Tests, Git Bash: the ignored-data guard tests pass the list path with `/` separators (the
  guard's `${f%/*}` finds no `/` in `C:\...`; `dispatch.md` now says `<list>` uses `/`);
  `test_record_check` reads a finding's line number with `:(\d+):`, not `split(":")[1]` (a drive
  letter holds `:`); `test_calls` renames its `nul.py` fixture to `zero.py` (`nul` is a reserved
  device name on Windows; `git add` failed).
- Tests, no `sh` on PATH: every test or class that runs `sh` skips (`needs_sh`, or `sh` added to
  an existing tool guard) instead of erroring; the clean-filter test of `test_codemap` skips
  without `tr`. Checked on Linux with a PATH holding only `python3`, `git`, `cat` and `grep`, and
  with a PATH of every tool but `sh`: no errors, only skips. All six suites are now meant to
  pass under Git Bash on Windows and to skip, not error, without `sh` [not re-run on Windows].
- `references/code-map-check.md`: a remote `setup/code-map` branch without an open PR (its PR
  merged, closed or none) is never reused: report it and use `setup/code-map-<run-id>` (a run
  read the old wording as not covering a merged PR and reused the merged branch).
- `references/dispatch.md`: branch name = the designated branch if any; else the branch the
  phase's plan row names, if it names one that is not the default branch and has no merged or
  closed-unmerged PR; else `phase/<id>-<slug>`, and the phase PR updates the row's branch column
  (a plan-only PR had written branch names into a table plan's branch column, the orchestrator
  dispatched another slug and the phase PR had to rewrite the column). `establish-state.md`'s
  resume check also looks at a branch a plan row names, and a new attempt after an abandoned
  branch names the same fallback. `implementer-brief.md` unchanged (its slot is filled from this
  rule).

Verified on Windows (the same machine):
- The rules-version and the scripts-path SessionStart lines reach the model in the CLI and in
  Claude Desktop.
- The poll hint blocks once per agent for a Bash and for a PowerShell wait loop.
- The 0.9.46 ignored-data guard took about 0.7 s over 20,000 ignored files.
- Claude Desktop loads its own copy of the plugin, synced from claude.ai (not the CLI's plugin
  cache); it refreshed to a new version on its own within minutes.

### 66. Git Bash note, fallback deny list, validate step, review follow-ups (plugin 0.9.48)

Why: a scan of the Claude Code changelog and docs for 2.1.326-2.1.333 found nothing breaking and a
few small openings; the 0.9.47 review left non-blocking notes.

- README, Install: on Windows the hooks need Git for Windows (Git Bash). The hooks docs say a
  shell-form hook with no `shell` set runs in PowerShell when Git Bash isn't installed, where it
  can fail; every plugin hook sets `"onFailure": "continue"`, so they fail open (guards and hints
  off, nothing blocked). `CLAUDE_CODE_GIT_BASH_PATH` for a Git Bash Claude Code doesn't find.
- `agents/fallback.md`: `disallowedTools` also drops the built-in tools no brief role uses, each
  confirmed in the docs or the changelog (task, worktree, plan-mode, question, messaging, agent
  list, skill and plugin search tools, `Workflow`, `Monitor`). Names seen in a cloud session but
  not found in the docs or the changelog are not listed. A test checks the list never holds a
  tool the implementer, reviewer or worker agent lists, nor the hand-back tool.
- README, Development: `claude plugin validate plugins/manager-plugin` and `claude plugin
  validate .` after the unit suites; both pass (the missing LICENSE and icon are directory notes).
- `codemap.py` `main()`: stdout is wrapped in `PipeStdout` only when `sys.stdout` is not None
  (pythonw, fd 1 closed); tests for that and for an `EINVAL` raised only by the final flush (the
  path the Windows failure took; the test fails without `PipeStdout.flush`).
- `test_scan_guard`: the no-Python fallback test also skips without `cat` or `grep`.
- `dispatch.md`, `establish-state.md`: the phase PR updates the plan row's branch column only if
  the plan has one.

Claude Code 2.1.326-2.1.333: checked, nothing breaking.

### 67. Start-context check, Bash lines, table rows, env tests, merge approval (plugin 0.9.49)

Why: a real manager run (Windows, Desktop, one model for every role, 10 PRs, one compaction)
recorded usage with `usage.py --tools --prefix`. The orchestrator was 52% of the run's cache reads
(24.0M of 45.9M), over 140 requests, and its `prefix` line showed its first request already held
146,437 tokens: 84.5% of its reads were that starting context, carried on every request. The run
started in a session that had done unrelated work first. A fresh Desktop session's floor is about
85k tokens (system prompt, tools, skills; a CLI session may be lower, untested), so an absolute
threshold is wrong: the check measures growth over the session's own first request.

- Run-start context check: `context_watch.py --start SESSION_ID` prints `start context | first
  <n> | latest <n> | growth <n> | over|under 40000` (input tokens as `--prefix` counts them; the
  constant `GROWTH`); nothing when it can't tell (fails open). `establish-state.md`, **Run start:
  the context check**: at a run's start only (never after a compaction or on resume), before the
  model-strategy gate and any dispatch; `over` → one question to the owner with a recommendation
  (a fresh session, `/compact` first, or continue here), a working-notes line with the numbers
  and the choice. Tests on synthetic transcripts.
- `usage.py --tools`: `bash` lines after the `tools` lines, the agent's Bash calls by program
  (the first word after leading assignments, wrappers, a leading `cd ... &&` and redirections, as
  `pieces` splits the command): calls, result chars, carried chars; the top 10 by carried chars,
  then `other`.
- `plan.py phase ID`: a plan that keeps its phases as table rows (first cell = the id, spaces,
  backticks and `**` stripped) gets the table's header, separator and matching rows with the
  constraints, model-strategy and decision sections, only when no `### <id>.` section matches;
  exit 0 as for a section. `check` is unchanged.
- Environment-blocked tests: a failing test outside the phase's validation list, whose code and
  test file the diff does not touch, failing for a stated host-environment reason, is recorded
  `not run (env): <tests> — <reason>`, never a pass, and listed in the final report's unresolved
  risks (SKILL.md's verdict check, both briefs, `final-report.md`). Anything else stays a
  failure. Both briefs kept their word counts (some redundant text dropped).
- Owner merge approval (`landing.md`, step 2): when the project rules require it, the manager asks
  once after the PASS, lands only on a yes, and records the owner's words in the working notes and
  the plan, never in a PR or ledger comment (a classifier once refused a ledger comment quoting an
  approval beside landing steps).
- `dispatch.md`: the Rulings working-notes line is written verbatim before the first dispatch;
  after a compaction dispatch fields come only from the notes and the brief files.
- `establish-state.md`: a plugin version that changes during a run gets a working-notes line and a
  final-report line (the run record's format is unchanged).
- `final-report.md`: rules that forbid moving the shared checkout skip the end-of-run switch; the
  report says so and names the steps skipped with it.
- PR #102 review follow-ups: TODO 66 wording; README's Git Bash paragraph (a new session after
  either fix); `codemap.py` `main()` also catches `AttributeError` when stdout was None and a
  broken pipe follows, with a test.

### 68. Relative context budget, phase-boundary compact, state-note fields (plugin 0.9.50)

Why: the paper "You don't need long context" (arXiv 2611.05306) found that resetting an agent's
context from a structured recap once it passes a modest size keeps its accuracy, and that the best
recap was a brief for further execution, not a narrative. Our measured cost driver is the same
shape: the orchestrator re-reads its whole context on every request (52% of one run's cache
reads, item 67).

Adopted:
- The context hook's budget is relative: the input tokens of the first request after the
  transcript's last `compact_boundary` (none: its first request), as `--start` counts them, +
  `GROWTH_RUN` (100,000 tokens) in `context_watch.py`. `MANAGER_CONTEXT_BUDGET` still sets an
  absolute budget, which wins. Still once per crossing, stateless and fail-open; finding the floor
  reads the whole transcript line by line (only lines naming a usage or a compaction are parsed).
- The hook's line and `establish-state.md`, **Context hook**: act at the next phase boundary
  (after a landing or a blocked phase, before the next dispatch), never mid-phase: bring the notes
  file current, then stop and ask the owner once to run `/compact` and send the same request
  again, or say "continue" (no new ask until the next crossing). Before, the line suggested
  `/compact` "at the next stop", which in an autonomous run could come much later.
- From the paper's recap format, the fields our notes lacked: working-notes lines `Next:` (the
  exact next action and its completion condition) and `Dead ends:` (approaches tried and rejected
  this run, one clause each, with their source PR or comment), `establish-state.md`, **State
  lines**. The implementer's rotation handoff note keeps facts from git and GitHub apart from an
  `Unverified:` line and lists `Dead ends:`; the brief kept its word count (the fix round no longer
  repeats the push branch and the Candidate SHA, which step 3 and the report already require).

Not adopted:
- A fresh orchestrator per step: it needs an outside driver that starts each session, which a
  plugin inside one session doesn't have.
- The paper's cost savings assume cheaper short-context pricing; ours is cache-read pricing, so
  the gain here is only fewer tokens re-read per request.

To measure: the gain is unproven here; measure it on the next real run with
`usage.py --tools --prefix` (the orchestrator's share of cache reads and its per-request prefix,
against item 67's numbers).
- 0.9.51: the floor is the first request after the boundary that called the Agent or Task tool
  (none yet: silent), since the re-reads before the first dispatch spent part of the 100,000 at
  once; and the manager no longer stops for the line: notes first, then one line telling the
  owner they may interrupt, `/compact` and say "continue", and it dispatches on.

### 69. Compaction instructions for delegation sessions without a manager run (plugin 0.9.52)

Why: a session that writes briefs, dispatches `manager-plugin:worker`, `researcher` or
`reviewer`, merges PRs and reports to the owner, without a manager run (no marker, no living
plan), got no compaction instructions: the summary could paraphrase owner decisions or drop agent
ids, SHAs and brief paths that the next step needs.

Adopted:
- `manager-run-compact.sh`, PreCompact without a marker: when the hook input's `transcript_path`
  is a readable file with a `"subagent_type"` field whose value starts with `manager-plugin:`
  (plain `grep -q`, whitespace allowed around the colon; a JSON-escaped quote in a message is not
  a field), it prints instructions under a "Delegation notes" heading: the owner's decisions and
  standing instructions verbatim, unacted subagents (id, role, task, brief path, state, findings
  not yet sent to a fix round), the work in flight (repository, branch, PR, base and head SHAs,
  review round and verdict), working-file paths, uncommitted work, open questions; no code, file
  contents, diffs or brief or skill text; end with re-reading the brief and report files the next
  step needs. The manager path is byte-for-byte unchanged; SessionStart stays manager-only; the
  agent-id, session-id, HOME and grep/sed exits stay.
- Cost: `grep -q` stops at the first match; a 200 MB transcript without one took about 0.1 s.

Not adopted:
- A SessionStart line after such a compaction: without a notes file there is nothing to print
  back, and the summary's own last line already asks for the re-reads.

### 70. Landing offer, parallel phases, thin coordinator, owner questions batched (plugin 0.9.53)

Why: in one run a fast-forward-only rule with force-push refused turned every rebase into a new
branch, a new PR and a closed old one (16 closed PRs); owner-ordered parallel phases went stale at
each landing; the coordinator ran validation and integrations itself (about 173k context per
request over 1025 requests, about 631k characters of Bash output); phases went to the worker
instead of the implementer; a worker emptied the shared local development database with framework
commands; and the coordinator extended the owner's light-check list on its own judgment.

Adopted:
- `landing.md` **Landing-method offer**: where no integration is permitted, or a rebase or
  fast-forward landing meets a forbidden or refused force-push, and squash merges are allowed, ask
  the owner once (joins the model-strategy gate at step 0 through a landing line in
  `model-strategy.md` **Asking**, else blocks only that landing): squash for this run, a stale
  candidate integrated by merge in the same PR. Never offered where an explicit rule (not a
  fast-forward-only rule alone) forbids squash merges or merge commits on PR branches; `Landing
  method:` notes line; the project's rule files stay unedited. SKILL.md's merge-method ban names the
  owner's yes as the exception; `refused-landing.md` points to the offer. `establish-state.md` now
  counts twelve `brief-*.md` files.
- `dispatch.md` **Parallel phases** (owner-ordered, after a one-line cost note; needs a permitted
  integration and no single designated push branch; until the owner answers the cost note, the
  sequential order continues): at most 3 ready phases, own clone or worktree, non-overlapping path
  lists in `Rulings`, `Parallel: yes` on both dispatches (new `brief-parallel.md`: no plan edits,
  plan-row text in the report, one `git merge --no-ff --no-commit` commit per `Integrate ... by
  merge` (rebase integrations follow `brief-integration.md`), a `conflicts:` line, `<code map>
  check` after it). A merged phase counts as done for scheduling; its plan rows go into one
  plan-only PR per wave. Land order: least path overlap, then smallest diff. **Clean integration**
  (merge integrations only): one merge commit on the reviewed head (`git rev-list --first-parent
  --count <reviewed>..<new>` = 1) with the integrated default head as second parent, its tree equal
  to `git merge-tree --write-tree` (git 2.38+; generated code-map pages excluded, a conflict only
  there allowed), validation green at the new head → the coordinator's own check replaces the fresh
  review; ledger `PASS (clean integration) at <new>; reviewed <old>` plus the `Light check: ...;
  light range base <sha>` line; landing pinned to `<new>`; the landing joins the light range, and
  the resume scan in `establish-state.md` treats `PASS (clean integration)` like `PASS (light
  check)`. `scripts/record_check.py` accepts the new ledger line; `run-record.md` says what such a
  phase row's `rounds` and `verdicts` hold.
- `dispatch.md` **Thin coordinator**: the loop's own checks stay with the coordinator; validation,
  test runs, integrations, debugging and investigation always go to an agent; capped output;
  researcher for side questions; one holder at a time for a stack only the owner or coordinator
  may start; agents report once, at the end; each completion notification handled in one turn of
  batched checks, the required per-return checks never skipped. SKILL.md **Lean context** points
  there.
- Shared-service safety in the implementer brief, the reviewer brief and `worker.md`: no writes,
  migrations, seeds, resets or drops on a database, cache or service the agent did not create,
  except the project's documented validation and test commands against the test database or stack
  they name.
- `review-round.md`: an owner-ordered `Light checks: <scope>` line; a light check outside it and
  outside the gate is an owner question.
- SKILL.md: `run_in_background: false` holds where Agent calls always run in the background.
- `establish-state.md`: the `Plugin version` line appends each change, never rewriting earlier
  values; it now also holds the **Run marker** detail moved out of SKILL.md.
- Owner questions batched (`owner-decisions.md`, new `brief-owner-choice.md`, `worker.md`,
  `final-report.md`): undecided owner-level choices asked in one message before dispatch; a
  reversible, plan-consistent choice met mid-phase is taken provisionally and reported under
  `Assumed:` (new report line), copied into the reviewer's `Rulings`, kept as a notes line and
  asked in one batch at the end of the wave or run (A = keep, B = alternative → a follow-up
  phase). Irreversible, spending, credential, security, legal, Open-decision and
  production-facing design or copy choices still stop with `NEEDS_OWNER_DECISION`. A provisional
  pick is never an owner decision.

Ceiling room: SKILL.md's **Run marker** detail moved to `establish-state.md`; "Subagents must not
spawn further subagents" moved to `dispatch.md` **Agent types**; "Dispatch fields are never
rebuilt from the transcript" and "the plugin's tool-restricted subagents" dropped as duplicates of
`dispatch.md`. Both briefs: the no-Python `awk` read and the missing-section fallbacks moved to
`brief-plan-read.md`; the implementer's **Handoff** template moved to `brief-handoff.md`; the
reviewer's map-path wording shortened.

Decided (owner): generated code-map pages stay in the parallel phase PRs: each phase rebuilds
them (as the reviewer's `<code map> check` and the commit check require), and a map-only conflict
is handled by the Clean-integration exclusion.

### 71. Run-record helper, guard timing, prior-art step, parallel fix commit (plugin 0.9.54)

Why: in one run with parallel phases and repeated integrations the coordinator wrote no run-record
line for 9 phases, the plan-only PRs and the light checks; only the PR ledger comments held the
facts. The ignored-data guard took about 45 minutes on a Windows checkout with 3.1 GB of ignored
`node_modules` and `vendor` (135 top-level entries); that run started on 0.9.45, whose guard still
walked directories with `du`. After the run the owner wished prior-art research had been done at
project start (it later produced several backlog phases and changed an admin-UI phase).

Adopted:
- `scripts/record_row.py` (standard library): builds a phase row from the phase PR's ledger lines
  (rounds and verdicts of this run's id; `INTEGRATE` left out; a light check gets rounds `0`,
  review context `0` and model rev `none`; a clean integration follows its reviewers' verdicts)
  and options for what the ledger lacks (risk, models, contexts, blocker classes, skipped,
  fallback). It refuses (exit 1, nothing written) a drifted ledger line, a landed outcome whose
  last verdict is not a pass, and any row `record_check.py`'s own rules would flag. A phase and
  outcome already recorded (outcome `blocked` when the verdicts end with `blocked`, else landed; a
  batched `<a>+<b>` row holds each part) is not written twice, whatever its other fields, and this
  lookup runs before any field check, so the no-option reconcile and a row written by `printf`
  are safe. The run-end audit's round line (holding `Run-end audit of`, or followed by a line
  starting with it) is no phase's verdict and is left out. Lookup and append run under a lock
  file (`<record>.lock`, created exclusively, stale after 120 s: renamed to a unique name before
  removal, put back when it is not the file judged stale) as one `O_APPEND` write. Exit 1:
  refused; 2: usage (argparse); 3: a file error or a held lock. A light row without `--models`
  gets `unknown/none`. A blocked row takes only the rounds between the previous `blocked:` line
  (or the start) and its last one, so a reconcile after the later landing rounds stays right; a
  phase id `phase` is not mistaken for the column line. New format points: a blocked
  phase's verdicts end with `blocked` (a blocked row and a later landed one of the same phase
  then never look alike), and a plan-only PR's row has the id `plan-<PR number>`.
  `run-record.md`, `dispatch.md` (**Parallel phases**) and SKILL.md step 5 point to it;
  `final-report.md` reconciles at run close: the helper runs for every landed or blocked phase PR
  in the ledger before the last `summary:` line, adding only missing rows. Tests:
  `test_record_row.py` (round trip through `record_check`, light, clean-integration, blocked then
  landed and plan-only rows, idempotency per phase and outcome, refusals, the note after a
  `summary:` line, 40 concurrent appends, both run-end audit verdicts, exit codes, a stale lock).
- Parallel phases: after an integration by merge, fix commits are allowed when the full validation
  on the integrated tree fails (`brief-parallel.md`); they forfeit the **Clean integration**
  (`dispatch.md`: the first-parent count check fails, so a fresh review).
- living-plan **Prior art**: before a new plan (never an update) the owner is offered once an
  optional `manager-plugin:researcher` step (`references/prior-art.md`: open-source projects,
  products or reference UIs for the same goal; reuse, copy as reference, avoid; licence notes; at
  most 5 candidates). Its summary shapes scope, questions, decisions and phases; a dependency,
  service or copied code is always an owner question.

Measured, not changed: the current **Ignored-data guard** command (`dispatch.md`), run with `time`
on a synthetic git checkout (Linux container, `dash` and `bash`): ignored `node_modules` and
`vendor` holding 148,800 small files in nested directories (about 590 MB), plus `.env`, two `.log`
files, an ignored non-empty and an ignored empty directory. 7 top-level ignored entries: 0.017 s
(warm), 0.034 s (after dropping the page cache). With 128 more top-level ignored files (135
entries, as in the retro): 0.24 to 0.27 s, the same under `bash`. `git ls-files --directory` stops
at an ignored directory, so the file count inside does not matter; the cost is a few processes per
top-level entry. Well under the 10 s threshold, so the guard stays as it is. Open: on Windows each
process start costs far more (an estimate, not measured: a few seconds to tens of seconds for 135
entries); measure there before changing anything.

Ceiling room: SKILL.md step 5's "Append the phase to the run record" became "Run-record row:
`record_row.py`" (17,596 -> 17,593 characters); the briefs are unchanged.

### 72. Start line above the repository, migration guard, JS/TS calls, silent runs (plugin 0.9.55)

Why: a Desktop session opened in the folder above its repository got no start line (the hook
looks only upward) and listed folders to find the plugin scripts. `skilltrain.py check --migrate`
on three mature skills (93 lessons) turned 77 evidence notes into problems. In a Node repository
`calls formatPrice` printed `definitions: none found` for a function the map lists. During a
manager run the owner asked the coordinator to stop per-phase and progress messages.

Adopted:
- Start line above the repository: when no repository is found upward from the cwd, `scan_guard.py
  start` (the `agent-paths` SessionStart and SubagentStart hook) looks exactly one level down
  (`search_nudge.repos_below`: non-hidden folders holding `.git`, symlinks and folders whose path
  can't be quoted on one line skipped, no recursion; the whole scan is bounded: at most 2,000
  entries listed, 200 folders examined, nothing after 3 s, each folder's marker check and commands
  included). One repository that uses the plugin: its usual line; several: one line naming at most 3
  with their commands, then `and <n> more`, and to cd into the one in use.
  `codemap-rules-version.sh` (`codemap.py session-hook`, SessionStart) shares the same upward-only
  lookup and now looks down the same way (one repository: its usual offer; several: one line listing
  the `rules-hint` commands; an unreadable `AGENTS.md` or `CLAUDE.md` in one repository below is
  skipped, never silencing the others). The search nudge (PreToolUse) and the scan-guard hint also
  look upward only but decide no SessionStart output; unchanged. Measured (Linux container, `sh`,
  warm cache): the `agent-paths` hook above 200 marked folders about 0.045 s, above 200 unmarked
  repositories 0.06 to 0.07 s, in an empty folder 0.04 s; `codemap-rules-version.sh` above 200
  repositories 0.112 s against 0.107 s in an empty folder.
- Lessons migration guard: `check --migrate` first checks the old table as it is and, when any of
  its evidence notes would become a problem after migrating, writes nothing and prints how many and
  which lessons (exit 1); `--force` migrates anyway (`--force` without `--migrate` is a usage
  error). SKILL.md and `lessons-format.md`: migrate at the skill's own next training, never as a
  bulk step; a lesson only a decision record or handoff backs is re-confirmed one at a time, the
  owner's words as `owner: "<words>", <YYYY-MM-DD>` in a superseding row; a decision record counts
  only with the owner's verbatim, dated words. Decided in entry 181: the rule stays.
- `calls` for JavaScript, TypeScript and the other line-pattern languages (small part):
  definitions from the map's line patterns as `path:line kind name`, `callers: not resolved for
  <languages>; grep -n -w <name>`, the whole-word lines of the same pattern group under
  `possible:` tagged `import`, `call`, `member call`, `reference` or `other definition`, the
  reason on the `text:` line and a coverage line (`PATTERN_COVERAGE`); only for a name with no
  Python or C/C++ definition, whose results stay as before. Import-based callers stay
  open (Watching).
- Silent manager runs (replaced by one-line waits in 0.9.56, ### 73): SKILL.md **Talking to the
  owner**: one report at the end (final report, decision batch); no narration, progress or
  per-phase lines unless the owner asks; mid-run only a blocker that needs the owner now, an
  approval a rule requires, the owner's question or the context-watch hook's `/compact` line; a
  message never ends the turn (**Stop conditions** stays the only reason). `final-report.md`
  accounts for every phase; `dispatch.md` (merge named in the final report) and `plan-only-pr.md`
  (phases listed in the final report; asks mid-run only when the split changes scope or approved
  design) no longer post per-phase lines. The context-watch hook's one-line `/compact` offer
  stays: only the owner can compact, and it is no per-phase line.
- Delegation chains outside a manager run (owner-approved extension): the code-map rules block
  (`v6`, `codemap.py` `RULES_BLOCK` and `references/setup.md`) says a session that chains
  delegated agents for one piece of work (worker, review, fix round, merge) sends no interim
  messages between steps, gives one report when the chain ends (earlier only for a decision the
  owner must make), answers the owner's own questions at once and gives per-step lines only if
  asked. Projects with a `v5` block get the `rules-hint` offer at the next session start.

Ceiling room: manager SKILL.md 17,593 -> 17,588 characters (the `/compact` hook line in
**Talking to the owner** paid for in the same paragraph: "Turkish unless they say otherwise",
"Mid-run only:" with a list). Paid for by moving out text the
references already hold: "(an error, crash, stop or usage limit)" from step 2's no-report line
(already in `no-report.md`), "fields, the fallback agent, the" from the `dispatch.md` read list
(already in its header), "maps each `gh` command to MCP" from the GitHub backend line (already in
`github-backends.md`, its command table). self-training SKILL.md 12,927 -> 13,171 (+244);
code-map SKILL.md 9,498 -> 9,615 (+117, its size test's limit 9,500 -> 9,615); the briefs are
unchanged (reviewer 1481, implementer 1560 words).

### 73. Short reviewer return, usage.py output and gap stats, one-line waits (plugin 0.9.56)

Why: a reviewer's full answer sat in the orchestrator's context for the rest of the run; the
owner asked for a short line while a run waits instead of silence; caching and spill-hook choices
needed data `usage.py` did not print.

Adopted:
- Short reviewer return: a `Review file` dispatch field
  (`~/.claude/manager-runs/notes/<run-id>-<phase>-r<k>-<sha7>-review.md`, kept as a working-notes
  line). The reviewer writes the full review there (form: `brief-review-format.md`) and answers
  only the verdict, both SHAs, each validation command with its exit code, `Checkout untouched`,
  a one-line `Not checked`, the blocker titles and the path; the write fails or no field → the
  full review (the reviewer-calibration eval sends none). Fix rounds read the blockers from the
  file; later reviewers get titles only and open no other review file; `agents/reviewer.md`:
  manual reviews the same way unless the dispatch names its own answer form. The file is written
  by a quoted heredoc (`<<'EOF'`) so backticks and `$()` in the review never expand.
- `usage.py`, a transcript that can't be read: `--gaps` prints only the summary line, each count
  `unknown` (also for one without timestamps); `--tools` prints `large` with `unknown` values.
- `usage.py`: a `large` line (results over 8,000 characters per tool, Bash results of
  12,000-30,000 characters) on the whole-session report or with `--tools` (not with named agents,
  so the run record's `usage` lines are unchanged); `--gaps MIN` prints one `gap` line per pause
  in the main conversation and a `gaps over 3600` line by context band.
- One-line waits: SKILL.md **Talking to the owner** and the code-map rules block (`v7`): a turn
  that ends while waiting carries at most one short line (what finished, what started); the
  `/compact` hook line stays. `no-report.md` and `establish-state.md` follow SKILL.md's exceptions.
- PR #113 follow-ups: `calls` keeps `PATTERN_COVERAGE` for a line-pattern name with C/C++ call
  sites only; `scan_guard.start_line` takes the scan clock (the test no longer patches
  `time.monotonic` process-wide).
- README: cache lifetimes for owners (orchestrator one hour; `promptCacheTtl`, opt-in
  `subagentPromptCacheTtl`, idle compaction). No agent frontmatter change (changed in 0.9.67:
  item 84 gives the worker and implementer `experimental.cacheTtl: 1h`).

Deferred or rejected:
- Bash `updatedToolOutput` spill hook: deferred until the `large` line's data (since 0.9.57, ### 74:
  the run record's `usage` columns `large results` and `bash 12k-30k`, summed by the retro, and
  `usage.py --all`'s `large all` lines for sessions outside manager runs). Design if built:
  Bash only, about a 12,000-character threshold, stdout only, skip images and large stderr; for
  the orchestrator, implementer and worker, not the reviewer or researcher; a Desktop hand test.
  Deciding numbers (since 0.9.58, ### 75): `usage.py --all`'s `large bash` lines (the command
  kinds of the Bash results over 8,000 characters and how many fall in 12,000-30,000, per
  group): build only if allowlisted kinds a hook can shorten safely (`test`, `git-diff`,
  `git-log`, `cat`, `grep`) hold most in-band characters for the orchestrator, implementer or
  worker; `other` or reads (`large read`) holding most → no Bash hook.
- PostToolBatch for the context-watch dedupe: rejected. No token gain; the event exists only in
  newer versions, so the old path would stay as a fallback (two paths). Reopen if the dedupe breaks.
- A workflow chain for implement → review → fix: not now. The script has no shell or filesystem,
  so facts cannot beat claims; no resume of the same implementer; a restart leaves dirty files;
  it halts on an owner decision; 5-minute cache. At most a later opt-in pilot that stops at
  "PASS at SHA X".
- Keep-warm (cache keep-alive during long background jobs; data source since 0.9.57, ### 74:
  `usage.py --gaps 3600 --all`, run by the owner, since the sessions it targets have no run
  record): only if the `--gaps` data shows real
  savings for contexts from 40,000 tokens to the idle-compaction threshold on 1-8 h waits. Then a
  small skill using Monitor (`while sleep 3000; do check || exit; done`; a bare background sleep
  is blocked by the poll hint): check-only, a one-word line, stop at the job's end, after 8 pings
  or at a usage limit; never in manager runs.
  Deciding numbers (since 0.9.58, ### 75): `gap cell` lines with ender `task-notification` (a
  background job's end, the case keep-warm targets) and no compaction, by length, with their
  cold resumes and rewrite tokens; the same gaps by `gap band` (40,000 tokens up) and by `gap
  version` (idle compaction before 2.1.332 vs after); and the `subagent gaps` lines of 5-60
  minutes (a subagent's 5-minute cache: a keep-warm for subagents only if those are many and
  cold). Gaps with a compaction (`compactions over 3600`) are not savings.

Ceiling room: manager SKILL.md 17,588 -> 17,597 characters. Paid for by: the full-review blocker
detail moved to `review-round.md` (**The verdict**); "(a plan or project limit on review attempts
wins)" → "(limits as above)" (the fix-rounds bullet holds it); "independently" dropped from the CI
line (step 3 holds it); the brakes' reset sentence and the landing check reworded. **Talking to
the owner** grew (407 -> 518 characters) for the one-line-wait rule. Reviewer brief 1481 ->
1438 words (its full answer form moved to `brief-review-format.md`); implementer brief 1560 ->
1566 words; self-training and code-map SKILL.md unchanged.

### 74. Large-output counts in run records, all-sessions gap scan (plugin 0.9.57)

Why: the 0.9.56 `large` line was printed only without named agents, so the run record's `usage`
lines (which name their agents) never carried it and the retro never saw it; `--gaps` covered one
session, while keep-warm targets long sessions outside manager runs (renders, local model jobs)
that have no run record. Most sessions dispatch workers, researchers and reviewers outside
manager runs too.

Adopted:
- `usage.py`: two more `usage` columns, `large results` (tool results over 8,000 characters) and
  `bash 12k-30k` (Bash results of 12,000-30,000 characters), from the same `large` code as the
  `large` line, on every `usage` line. `run-record.md` column line and definitions updated;
  `record_check.py` accepts the new 16-field lines and the old 14-field lines and column line
  (a record started before stays valid). The retro sums both per role and run.
- `usage.py --all [--gaps MIN] [--days N]`: one summary over every main-session transcript and
  every subagent transcript changed in the last N days (default 30): `large all` lines for the
  main conversations and per subagent type (worker, implementer, researcher, reviewer, other),
  and with `--gaps` the gaps over an hour by context band with the warm and cold resumes after
  them and the cache rewrite tokens. Counts only (MCP tools as `mcp`); unreadable or odd files
  skipped and counted; `isSidechain` records of a main file skipped.
- `reviewer-brief.md`: "read only what this brief names" → "read no review file this brief does
  not name" (only earlier review files are off-limits; review depth unchanged).

Deferred: the spill hook and keep-warm decisions above, until the owner has pasted the data.

### 75. Gap semantics and breakdowns, context fill from usage lines (plugin 0.9.58)

Why: the owner's `--all --gaps 3600` paste counted Stop-hook feedback and compact summaries as
ends of gaps, and gaps with a compaction in them as cold rewrites; eight warm gaps over an hour
were not explained; the keep-warm and spill-hook decisions need numbers per ender, band, version
and command kind; a run record's context stayed `unknown` while the same agent's `usage` line
had it.

Adopted:
- `usage.py`: an `isMeta` record without an `origin.kind` (hook feedback, reminders) and a
  compact summary start no request (a subagent's hand-back and a message to a subagent are
  `isMeta` with one, and do). Each `gap` line names its ender (`tool-result`, `human`, `peer`,
  `task-notification`, `other`) and the compaction trigger; gaps with a compaction leave the
  band lines for `compactions over 3600` (auto, manual, idle, other). `--gaps` and `--all
  --gaps` share one tally.
- `usage.py --all`: `unreadable` and `out of range` instead of `skipped`; old-layout
  `projects/<p>/agent-*.jsonl` counted as subagents; a warning on standard error for ignored
  flags; `large bash` (command kinds from an allowlist, else `other`), `large read` (whole-file
  reads over 8,000 characters; re-reads unchanged or after an edit, paths hashed in memory) and
  `tokens` lines; with `--gaps`: `gap cell` (length × ender × manager run), `gap band`, `gap
  version` (before 2.1.332, later, unknown), `warm over 3600 check`, `idle never resumed` and
  `subagent gaps` (5-60 minutes and over an hour, tool result or message, per type).
  Review fixes: a re-read counts only when the read lines overlap an earlier Read's (or either
  is whole); a file read in disjoint ranges is `ranged parts`. A manager run is a Skill call of
  `manager` or `<plugin>:manager`, the `/manager` command or the skill's load record, never
  `manager-retro`. `idle never resumed` counts every session left alone over an hour (not only
  those waiting on a background task: not detectable cheaply), as the README says.
- The eight warm gaps over an hour: no counting bug in the warm rule. Warm means the resume
  read at least half the previous prompt from the cache, so a partial hit (much read, much
  written again) counts as warm; on this machine the one such gap read about half its context
  and wrote the rest again. Other causes: a shared system/tools prefix kept cached by another
  session (a read under 40,000), or a request outside the transcript. The `warm over 3600
  check` line sorts them.
- `record_row.py --impl-agent ID --review-agent ID` (retro proposal 3): an `unknown` impl or
  last-round review context takes `context at return` from the record's `usage` line of the
  same agent id; another id's line never fills it. `run-record.md` says so.

Deferred: the spill hook and keep-warm decisions (### 73), until the owner pastes the 0.9.58
breakdowns.

### 76. Usage lines written by record_row, light-range checks, compactions column (plugin 0.9.59)

Why: one run's delta retro reported "rotation skipped" although the implementer had been
rotated: the run record's typed `context at return` summed contexts across rounds and kept a
size from before a compaction, and the dispatch rules still told the manager to note the
context and time at each return. The same run closed with light-checked rows that no run-end
audit covered, and a reviewer dispatch went out without the light-range field.

Adopted:
- `record_row.py --session SID` writes the phase's `usage` lines (from `usage.py`) and the row
  in one write; the contexts come from those lines (a typed value is replaced and the stderr
  note says so). `--impl-agent` / `--review-agent` (one per implementer and per round, the
  last rounds) are required unless `--no-agents <reason>`. Notes on standard error: a record
  header's plugin version older than the running one, a missing transcript, and an open light
  range after a light row.
- `record_check.py`: `open-light-range` for trailing `PASS (light check)` rows not named by a
  ledger `Run-end audit of <base>..<end> (PRs ...; phases ...)` line of the run whose
  validation ran; `--open-range <base>..<end>` accepts a range the owner closed otherwise.
  `final-report.md`: record_check runs before the report and a finding blocks it.
- `prefer-plugin-agents.sh`: in a manager run (session marker), a reviewer dispatch
  (`manager-plugin:reviewer`, or `manager-plugin:fallback` with `Role: reviewer`) naming
  `reviewer-brief.md` without `Light-checked since last full review:` is refused; other agents
  naming the file, and other prompts, pass.
- `usage` lines end with `compactions` (17 fields; 16 and 14 still valid).
- `dispatch.md` Rotation: the resume nudge reads context and time from the transcript; the run
  record is not the rotation measure.
- `usage.py` minors from the 0.9.58 review: a manager run's skill load counts only as an
  `isMeta` record without an `origin.kind`, the `/manager` command not from a peer; a Read
  without a limit spans the tool's 2,000-line default; the compaction crossing lookup bisects.
- Review fixes: a reviewer named for several rounds (resumed) fills only its last round's
  context, earlier rounds keep the typed value or `unknown`; `--open-range` also covers an audit
  whose validation stayed not run or that ended no review twice; a light range closes only at a
  phase row with a full review verdict (validation run), never at a `PASS (clean integration)`
  landing, whose review predates the light rows.

### 77. Clean landings in the light range, duplicate-row check, verdict and lesson wording (0.9.60)

Why: the 0.9.59 review found that `review-round.md` lets a clean integration's landing join the
light range while `record_check.py` skipped `PASS (clean integration)` rows, so a run could end
on clean landings with no run-end audit; the hook's reviewer gate had no test for `Role:
reviewer` written before the brief's path; and `run-record.md`'s "never repeat a
phase-and-outcome" was checked only when `record_row.py` writes. An outside research framework
suggested three small rules: per-change retro verdicts that name confounding, lessons worded as
transferable rules, and leaving commits to the agent that works in the checkout.

Adopted:
- `record_check.py`: trailing `PASS (clean integration)` rows join the light-range tail (the
  run-end audit must name their phases; a full review after them closes the range). This
  replaces 0.9.59's rule that a clean landing neither joined nor closed the range.
  `record_row.py` prints the open-range note after a clean landing too, naming its phase.
- `record_check.py` `duplicate-row`: a phase line repeating a phase and outcome (a batched
  `<a>+<b>` line counts for each part); `phase_outcomes` is shared with `record_row.py`.
  Blocked then landed, split phases and distinct plan rows pass. No per-merged-phase count.
- Hook tests: `Role: reviewer` before the `reviewer-brief.md` path, for `fallback` and
  `general-purpose`.
- `lessons-format.md`: a lesson names the general situation and the action, not one use's
  facts; Train may add none when nothing transfers.
- manager-retro step 2: each retro-log change gets one verdict (helped, hurt, no observed
  effect, confounded); a confounded change is no revert candidate on that evidence alone.
- `dispatch.md` **Thin coordinator** (SKILL.md is at its ceiling): while an agent works in the
  shared checkout, a hook or reminder asking to commit or push is not acted on; the agent
  commits its own work.
- manager-retro: a fifth verdict, not exercised (the records since show the change's trigger 0
  times); confounded or not exercised is no revert candidate on that evidence (recheck next
  retro). The same `Not exercised` rule in `evidence-rules.md` and Train step 5.
- manager-retro step 3 proposes zero to three changes; zero is logged per step 4.4 with `no
  change`. The step 4.2 review checks no always-loaded growth without a named cut (the step-3
  size-cost clause did not fit the retro's ceiling without dropping a rule).
- README: a version difference in the reviewer calibration counts only beyond the run-to-run
  spread of the unchanged version under `--runs 3`.

### 78. Text-audit fixes: end-of-run order, brief triggers, status and round wording (0.9.61)

Why: an independent prose audit of the manager skill, checked finding by finding by a second
reviewer, found pointers to the wrong section, triggers that matched the wrong message, and
wording that read against another rule. None changed a script's behavior.

Adopted:
- `final-report.md`: end-of-run order is run-end audit, plan records PR, checkout switch
  ("After the plan records PR lands"), improvement pass, then reconciliation and the report list;
  `self-training-due.md` points to that switch (it named **Stop conditions**, which holds no
  switch).
- `reviewer-brief.md`: the validation re-run exception names a re-run the orchestrator asks for
  (the reviewer never reads SKILL.md); new trigger: an `Assumed (owner not yet asked)` Ruling →
  `brief-owner-choice.md`. Paid for by dropping two explanations (why the base SHA is read, why
  the map pages are left out of the diff) and shortening the `plan.py` output sentence, shared
  with the implementer brief.
- `implementer-brief.md` and `brief-handoff.md`: the trigger is a `Handoff: write the note to`
  message, so a replacement implementer's `Handoff: <path>` field no longer sends it to write a
  note over its predecessor's. Paid for by the same `plan.py` sentence and "non-blocking" before
  notes in the fix round (notes are non-blocking by definition).
- `manager-run-compact.sh`: the no-notes-file fallback list reads as non-exhaustive and names the
  missing working-notes line kinds.
- SKILL.md: CI is never triggered or awaited, and the light gate reads it once (it said "don't
  wait for or poll CI", against the light gate's CI read). Paid for by dropping the "e.g. a
  secret scan" example from the landing paragraph.
- `improvement-pass.md` points to model-strategy.md **Improvement pass**, not **Applying**.
- `plan-template.md`: `blocked (<reason>)` for brakes, refused landings and environment blocks
  beside `blocked (Dn)`; `verify-candidate.md` and `refused-landing.md` use it.
- `review-round.md`: `<k>` counts every `round` line; the fix-phase paragraph points to
  `final-report.md` for an unrun audit instead of repeating its rule.
- `plan-only-pr.md`: the two "A resumed plan-only PR" sentences merged; `agents/fallback.md`: the
  implementer gets its usual tools plus the GitHub backend's.
- Tests pin the end-of-run order, the handoff trigger and the round-line wording.

Later:
- Cut `run-record.md`'s usage glossary together with the manager-retro SKILL.md pointer to it
  (done in 0.9.63, ### 80).
- A second prose audit, in this order: self-training-skills, manager-retro, code-map,
  create-vault.
- Watch item: a brief that moves instruction text should state the resulting execution order of
  the steps. 0.9.61 lost two review rounds to it (moving the improvement pass, then the checkout
  switch, changed when each runs). One instance so far; if a retro sees it again, make it a rule
  (likely in the implementer brief or the orchestrator's brief-writing guidance).

### 79. Second text audit: create-vault order, branch steps, code-map and retro wording (0.9.62)

Why: a second prose audit (self-training-skills, manager-retro, code-map, create-vault), each
finding checked against the code by a reviewer, found steps that wrote files before the branch
step, wording the scripts contradict, and two thresholds that disagreed. No script behavior changed.

Adopted:
- create-vault: the checkout check (dirty tree or unpushed commits → stop and report), fetch and
  branch now come before any mode writes a page (top of **Modes**, after "The project's rules come
  first", which replaces Landing's "Follow the project's rules first"); on a dispatch's or
  session's designated branch it stays there. **Landing** keeps `build`, `rules-hint`, commit and
  PR. Order: checkout check, fetch, branch, mode pages, map and rules
  block, commit, PR, review, merge on request. The review check names the `code-map` skill's
  `check` (it said `<code map> check`). Paid for by dropping "which the plugin's hook requires"
  (an explanation) from the reviewer fallback and shortening the opening's "so agents read a page
  instead of exploring the code again".
- self-training-skills: Train step 7 starts with the same checkout, fetch and branch step, before
  its edits (a dispatch's or the session's designated branch is kept); Create step 1 does it
  (pointing to step 7) after looking for an existing tool and
  before writing the skill. Train order: stats, resolve rows, read, measure, check effects,
  propose and end the turn, then checkout check, branch, edits, `check`, land. The records path
  names the vault the code-map skill's `detect` prints or project rules name; the tag trigger
  counts only `changes-required`, `owner-bad` and `failed` rows (`BAD_OUTCOMES`); the copy of the
  `disable-model-invocation` rule in Create step 2 is gone (`skill-template.md` keeps it).
- agents: the code-map line says `query` finds a definition or a file and `explore <name>` a
  symbol's source (`explore` takes names only).
- code-map: `impact` follows resolved C and C++ includes too; `setup.md` step 2 counts a vault
  request from create-vault as the owner's yes; `calls.md` says `calls` takes no `--budget`
  (`explore` takes one too); SKILL.md names the skills-first exception to "does nothing
  elsewhere", paid for by moving the block line's command details to `search-nudge.md`.
- manager-retro: the switch step stops below two dated records, as **1. Collect** does (it went
  on with one). Paid for by dropping "as the plugin's hook requires" from step 4.2.
- `final-report.md`: the switch label reads "After the plan records step, landed or not", so it
  also covers a due records PR that cannot be made or is blocked; `self-training-due.md` points
  to it. The end-of-run order is unchanged.
- Tests pin the create-vault and self-training branch order, the retro threshold and the label.

Later:
- Rules block `explore` wording (`setup.md` "The rules block", `codemap.py` `RULES_BLOCK` and its
  test): ship with the next rules-block change (a bump re-prompts every repo and makes the next
  manager run land a setup PR).
- Done in 0.9.63 (### 80): the cuts PR (`cpp.md` pattern lists, `calls.md` coverage copy,
  code-map "In the manager", search-hook detail, self-training "In the living plan and the
  manager", the `run-record.md` usage glossary) and the Train step 1 fetch.

### 80. Prose cuts: cpp parser notes, code-map and self-training duplicates, usage glossary (0.9.63)

Why: the 0.9.62 audit left text that only a maintainer needs, or that repeats a rule read
elsewhere at the same moment, in files read on every use. Cutting it pays for two small fixes the
0.9.62 ceilings could not hold. No script behavior changed; no rule was dropped (each cut text has
a cited surviving copy or moved to a file the reader is pointed to when it needs it).

Adopted (characters before → after):
- `cpp.md` (14,179 → 12,153): the signature forms, skipped prefixes and include-root order moved
  to `docs/cpp-parser.md` (a maintainer note; pointers in `codemap.py`'s C/C++ comment and
  `test_cpp.py`'s docstring, read when changing the parser). `cpp.md` keeps the symbol kinds,
  every miss case (`const_fn` leaving a function unclassified, unread computed `Build.cs` paths,
  a tracked header taken for a system one), unclassified blocks, 40-line heads, `#if` branches,
  "scan stopped", why an include is unresolved (two equally near roots), Unreal and Known misses.
- `calls.md` (10,557 → 9,801): the copy of the `coverage:` line is gone; `calls` prints it live
  (`codemap.py` `CALLS_COVERAGE`) at the moment it is needed. Kept: when it prints and "an empty
  `callers:` means none was resolved, not that none exists".
- code-map `SKILL.md` (9,613 → 7,957): "In the manager" is a pointer to the manager's
  `code-map-check.md`, which holds the yes / not this time / never question and how "never" is
  recorded (**Bir daha sorma**); the reviewer side is in `reviewer-brief.md` and `brief-vault.md`,
  the implementer side in `implementer-brief.md`, map-page conflicts in `brief-integration.md`.
  The search nudge section keeps the one-time block, the allowed repeat, the skills-first
  exception and the `search_nudge` switch; its wiring, the block line's command and the earlier
  `query`/`mentions` exemption moved to `search-nudge.md` (2,567 → 3,839), read on a surprise.
- self-training-skills `SKILL.md` (13,289 → 12,335): the search-hook paragraph moved to
  `search-nudge.md` **Skills branch** (pointer kept under the instruction line, which stays). "In
  the living plan and the manager" is gone: `living-plan` SKILL.md **Recurring work**,
  `brief-skill-records.md` (implementer and reviewer) and `self-training-due.md` (`due` on the
  default branch's state) hold each rule.
- `run-record.md` (11,068 → 10,689): the usage glossary keeps what a figure needs to be judged
  (`!=<model>`, token columns priced apart, warm and cold resumes, `seconds`, large-result bands,
  `compactions`); plain column names point to `usage.py`'s docstring. manager-retro `SKILL.md`
  (9,534 → 9,522) points to **Usage lines** and says `!=<model>` more briefly.
- Fixes paid from the cuts: self-training Train step 1 fetches first and says when the checkout
  is behind the default branch head (### 79 Later); create-vault **Modes** (7,668 → 7,656) and
  Train step 7 both read "On a dispatch's or the session's designated branch, stay on it; else
  fetch and branch from the default branch". Order, both files: checkout check, then the
  designated branch (stay) or fetch and branch, then the edits; nothing runs earlier or later than
  before except Train's new step-1 fetch, which only reads remote refs.
- Tests: `Release0963Test` pins each moved rule at its new place and the branch-step order (a
  mutation restoring the old order fails it); `Release0962Test` pins the new wording;
  `test_usage.py` checks every column in `usage.py`'s docstring and the judged ones in
  `run-record.md`.

### 81. Narrow-audit fixes: C/C++ coverage line, records dedupe, refresh against checkout (0.9.64)

Why: a narrow audit of the files 0.9.63 changed, each finding checked by a reviewer at 0.9.63,
found text that no longer matched the code or the step it describes. No script behavior changed.

Adopted (characters before → after):
- `calls.md` (9,801 → 9,865): "the `coverage:` line is unchanged" was wrong; `calls` prints the
  C/C++ coverage line (`CPP_COVERAGE`) when every name is defined only in C/C++, as `cpp.md`
  says. It now says so.
- code-map `SKILL.md` (7,957 → 7,972): "In the manager" read as if the yes / not this time /
  never question always comes; `code-map-check.md` asks it only with no vault. It now says
  "with no vault".
- self-training-skills `SKILL.md` (12,447 → 12,605): Train step 7 fetches and branches from the
  default branch, whose newer head may already hold some resolved records rows; appending all of
  them would duplicate rows. Step 7 now skips a resolved row whose `phase <id>` has a latest row
  other than `pending-review` on the branch (matched by phase, not by note; the latest row, as
  `stats` reads it, so a reused phase id with an old verdict still gets its new one; a phase with
  no row on the branch, its pending row on an unmerged branch, is still appended), and the
  no-change branch appends the same filtered rows.
  Order: 6 proposes and ends the turn; 7 checks the checkout, stays on a designated branch or
  fetches and branches, skips rows for phases whose latest row there is resolved, then applies the
  owner's choices, `check` and `build`; 8 lands through a reviewed PR.
- manager-retro `SKILL.md` (9,522 → 9,532): the column is `review context per round`
  (`run-record.md`, `record_check.py`), not `review context`.
- `search-nudge.md` (3,843 → 3,797): the block command's description is one bullet; "turns both
  off" folded into "**Off** (both branches)", which the **Skills branch** bullet points to.
- create-vault `SKILL.md` (7,662 → 7,647): Refresh checks pages against the checked-out code, not
  the default branch head: on a designated branch behind the default branch, the `Verified`
  commit must be one on that branch.
- Rejected: cutting `run-record.md`'s "Retro switch" paragraph (pinned in `test_retro.py`).
- Tests: `Release0964Test` pins the calls, code-map, Train, retro and Refresh wording and
  `search-nudge.md`'s pointer to its switch ("Its switch: **Off** below.", "**Off** (both
  branches)"); `Release0962Test`'s step-7 order pin now includes the dedupe sentence.

Later:
- Train step 7 matches resolved rows by `phase <id>` only. Rare case: Train runs from a stale
  checkout whose `phase P3` row is pending, while on the default branch an earlier Train resolved
  P3 and the id was reused with a new pending row; step 7 sees a pending latest row and appends
  the old use's verdict, which then hides the new use. Present before 0.9.64, not a regression.
  Fix: match on context and date (a resolved row keeps its use's date).

### 82. Text-audit fixes: stop questions, plan handover, status compare, plan warnings (0.9.65)

Why: a full text audit at 0.9.64, each finding checked by a reviewer (seven dropped), found text
that disagreed with the step or file it describes. No script behavior changed.

Adopted (characters before → after):
- manager `SKILL.md` (17,597 → 17,592): **Stop conditions** listed only the gate, the vault
  question, the plan's location and a new plan's approval; the start-context `over` question
  (`establish-state.md`) and the Python question (`code-map-check.md`) also end the turn. The
  list now names the start-context question and the code-map questions. The `dispatch.md` read
  names "the whole file, from **Ignored-data guard** to **Series mode**" instead of four sections,
  since the loop uses the rest too. Paid for by dropping ", not the working tree" after the
  `git show origin/<default>:<path>` in step 0 item 3 (the command and "as on the default
  branch" already say it).
- living-plan `SKILL.md` (9,208 → 9,529): the plan is landed before the manager takes over,
  since the manager reads it only from the default branch; any other `plan.py check` warning (a
  placeholder, a piped `Validation` command) is fixed and checked again; the rules-file list
  matches `establish-state.md` (`.claude/CLAUDE.md`, `.claude/rules/*.md`, `@path` imports).
- `establish-state.md` (10,730 → 10,829): the context check runs before `code-map-check.md` is
  read, so it states the Python rule itself (same rule, same result).
- `review-round.md` (11,117 → 11,183): "Note both values" names the two commands, the status one
  with `--untracked-files=no`, as the verdict check in `SKILL.md` compares. The reviewer's
  `Checkout untouched` keeps plain `git status --short`: its untracked lines feed the separate
  untracked-files check.
- `dispatch.md` (17,148 → 17,162): the lowest-numbered-ready order is defined in **Phases and
  scheduling**, not **Series mode**.
- `model-strategy.md` (6,684 → 6,908): the gate template has two optional lines for the
  idle-compaction advice (`session-check.md` (d)): set the variable in `~/.claude/settings.json`'s
  `env` block, from the next session on (one bracket over two lines, each within 100
  characters), and the warning that `idleCompaction: false` or `DISABLE_AUTO_COMPACT` keeps it off.
- `code-map-check.md` (5,037 → 5,055): **The rules block** is cited at
  `code-map/references/setup.md`, where it lives.
- `implementer-brief.md` (1,566 → 1,567 words): "No CI." → "Never trigger or await CI.", paid
  for by "a relevant change" and "exit codes and failure summaries".
- Rejected: cutting `run-record.md`'s "Retro switch"; changing the compaction hook text;
  deduplicating the thin-coordinator or light-file lists; merging the retro "fewer than two"
  lines; adding "then build" to `brief-integration.md`.
- Tests: `Release0965Test` pins the stop-question list, the plan handover, the context check's
  Python rule, the whole-file `dispatch.md` read, the noted status command, the other plan
  warnings, the parallel order's section and the two idle-compaction gate lines.

### 83. Session-handoff skill (0.9.66)

Why: before a big plugin update or a long-context break the owner had to tell each session by
hand what to carry over, and a new session neither loads the old one's conversation nor reads its
`${CLAUDE_SESSION_ID}` notes file. A manager run itself needs no handoff (`model-strategy.md`:
"devir notu gerekmez"; the plan, PRs and git are its state), so the file carries only what those
lack: the owner's words, answered gate and session-check choices, the notes lines and half-done
work outside a run.

Adopted:
- New `skills/session-handoff/SKILL.md` (5,059 characters), `disable-model-invocation: true`: 0.
  update each installed plugin whose marketplace is in `claude plugin marketplace list` (`claude
  plugin marketplace update`, `claude plugin update`); plugins from no listed marketplace
  (`@synced`, `@builtin`) are skipped, since they have no marketplace folder (`claude plugin update
  <plugin>@synced` exits 0 with "cannot be updated here"); a failing command → its error in one
  line, go on; without `claude`, the owner types them with `!`; never uninstall. Compare the loaded
  copy's `plugin.json` version with the same plugin's copy at its relative `source` folder in the
  marketplace's `marketplace.json` (no listed marketplace, a marketplace added from a local folder,
  a git or URL `source` or `metadata.pluginRoot`, or no copy → can't be compared, go on); older →
  quit, reopen, `devam`, check once more (without that restart this session stays on its old copy).
  1. Safe point: nothing new, nothing merged, wait for subagents. 2.
  `~/.claude/handoffs/handoff-<YYYY-MM-DD-HHMM>.md`, outside every repository, each item with its
  durable source, `ONLY HERE` for conversation-only items; a manager run's section copies the
  strategy answer and notes lines verbatim, then removes the active marker and keeps the notes. 3.
  The new-session prompt, with no prompt file (the owner's choice): the Turkish text fixed except a
  `<FILE>` placeholder whose local and cloud forms are both given; in a local session
  (`CLAUDE_CODE_REMOTE` not `true`, the test `session-check.md` uses) it names the handoff file's
  full path, in a cloud session it refers to the attached file, since the next container won't have
  the path. 4. The handoff file as an attachment with its path (in a cloud session without a
  file-sending tool, also its full contents before the fence, for the owner to save and attach), one
  line saying the owner need not attach it (local) or must attach it to the new session's first
  message (cloud), then the prompt last in a four-backtick fence. The loaded copy is read through
  `${CLAUDE_SKILL_DIR}/../..`, as `establish-state.md` item 1 does; the skill names no marketplace,
  plugin or repository.
- No existing skill, script or hook changed.
- Tests: `Release0966Test` pins the frontmatter flag, the 5,059-character ceiling, no uninstall, the
  update commands with the marketplace-list filter and the go-on-after-failure rule, the version
  check through `source` and the cases it can't compare, the restart wording and `devam`, the safe
  point, the handoff path and `ONLY HERE`, marker removal with the notes kept (and the paths against
  `establish-state.md`), no prompt file and the full Turkish prompt with its `<FILE>` forms, the
  cloud test against `session-check.md`, the local path and no-attach line, the cloud attachment
  reference and must-attach line, the handoff attachment, the cloud full-contents fallback and the
  final fence, and that no marketplace, owner or plugin name from `marketplace.json` appears.

### 84. Owner-side safeguards, reviewer evidence, 1h subagent cache (0.9.67)

Why: owner-side safeguards (a decision shown with only its recommended side, a vague destructive
instruction read as a class of actions, a chat instruction a compaction can drop, auto mode read
as leave to skip questions), review verdicts whose acceptance lines carried no evidence or whose
blockers were padded, and the cache cost of resumed workers and implementers, which re-wrote
60-95k of context after a ~4-5 minute review at the 5-minute lifetime. The owner approved each
change.

Adopted:
1. Manager `SKILL.md`: **Stop conditions** moves above **Run record**, which is now the last
   section; step numbers and references unchanged.
2. Two-sided decisions (`owner-decisions.md`, living-plan **Owner decisions**, the plan template):
   options, one recommendation and one line `Strongest case for <the other option>`; a
   hard-to-reverse decision asks the owner's own view first, then gives the recommendation.
3. Living plan step 1: the first batch always asks for a known trap, constraint, invariant or
   failure mode; answers go into acceptance criteria or binding decisions.
4. `owner-decisions.md` **Vague destructive instruction**: "clean up", "delete", "close" with an
   inexact scope → the exact action list, each target named, approved before any dispatch; one
   approval covers one listed action, never a class.
5. `establish-state.md` **Standing owner instructions**: each one a verbatim working-notes line
   (`Owner standing: "<words>"`), so the compaction hook's notes print brings it back.
6. Auto mode never replaces an owner question (manager **Talking to the owner**, living plan
   step 1).
7. `brief-review-format.md`: `Acceptance` lists each criterion `met` / `not met` with its
   evidence; one that could not be checked goes under `Not checked`, never silently met.
   `score.py` parses only the verdict and Blockers, so it is unaffected (checked on a sample).
8. `reviewer-brief.md`: `Blockers: none` is a normal, expected result; no invented blockers.
9. `agents/worker.md` and `agents/implementer.md`: `experimental: cacheTtl: 1h` (nested; Claude
   Code 2.1.248 or later; ignored while a subscription draws on usage credits;
   `subagentPromptCacheTtl` / `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL` override it,
   `FORCE_PROMPT_CACHING_5M` overrides all). Reviewer, researcher and fallback unchanged. Since
   the hour may be ignored, the resume nudge's cold age follows the target's last request: 3,600 s
   when it wrote a 1-hour cache (`cache_creation.ephemeral_1h_input_tokens` above 0), else 300 s;
   untimed stays cold. `dispatch.md` **Rotation** uses the agent's cache lifetime for the cold
   threshold and the handoff-note window. `usage.py` already splits 5m and 1h writes and computes
   no price, so it is unchanged. Reverses item 11's "Not taken"; item 73 points here.
- Ceilings: manager `SKILL.md` 17,592 → 17,598 characters (the auto-mode sentence paid for by
  three rewordings that drop no rule); reviewer brief 1,460 → 1,475 words; implementer brief
  unchanged.
- Tests: `Release0967Test` in `hooks/test_text_rules.py` pins each rule; `test_resume_nudge.py`
  covers the 1-hour, 5-minute, no-split and untimed cases.

### 85. Final-report header, self-training audit mode (0.9.68)

Why: a long final report or decision batch makes the owner hunt for what waits on them and what
went wrong, and project skills and rules files grow, duplicate and drift with nothing that looks
at them as a whole. Source: owner-approved after an independent check; the four-line header and
the prune idea came from a video on Anthropic's Claude Code study (its figures are unverified
and not cited here).

Adopted:
1. `final-report.md`: the final report and the decision batch open with four lines in the owner's
   language (awaiting you, goal, how, went wrong); the went-wrong line names an open fix phase
   the run cannot reach, a validation `not run`, an open unreviewed light range and an audit that
   ended **no review** twice, and is never "none" while one holds. Mid-run messages keep their
   one short line. `owner-decisions.md` **Asking the batch** points to it.
2. self-training-skills **Audit** mode (`references/audit.md`), owner-invoked only (not scheduled,
   not part of `due`): skill sizes against an estimated ~14,000-character re-injection cap (an
   estimate of the 5,000-token cap, not a measurement), binding rules that live only in
   `references/`, duplicate or conflicting lines across the rules files and project skills; one
   page of findings, nothing "unused" without records, plugin-owned text, plugin skills, personal
   files, hooks and scheduled tasks out of scope; per-item approval, landing as in Train step 8;
   never weakens a project rule. Plugin-owned text includes the code-map block in `CLAUDE.md` and
   `AGENTS.md` (begin through end marker, or its `via @AGENTS.md` line): the next map refresh
   rewrites it, and a duplicate with it is never fixed by deleting the project's copy.
3. Review notes from 0.9.67: a new run's notes file carries the `Owner standing:` lines over
   verbatim (`establish-state.md`); the 5-minute cache wording now names the shortest cache life
   (manager-retro, `usage.py`, `agents/worker.md`); `resume_nudge.py` notes that a last request
   that wrote no cache counts as 5 minutes even for a 1-hour agent (an early block a resend
   clears). Left as they are: `dispatch.md` **Rotation**, `resume_nudge.py` and
   `manager-resume-nudge.sh` headers (already name both lifetimes), `agents/researcher.md` (no
   cache claim; the researcher keeps 5 minutes), README and TODO history.
- Ceilings: manager `SKILL.md` untouched; manager-retro `SKILL.md` 9,532 → 9,529 characters (its
  longer cache wording paid for by cuts that drop no rule); self-training `SKILL.md` 12,605 →
  12,660, now pinned at that size.
- Tests: `Release0968Test` in `hooks/test_text_rules.py`;
  `SizeCeilingTest.test_self_training_skill`.

### 86. Text-audit fixes: handoff authority, safe-point order (0.9.69)

Why: an independent text audit at 0.9.68, each item checked by a reviewer. The new session asked
again what the owner's `/session-handoff` file already quoted verbatim, against the owner's intent,
and the handoff asked for the app restart before its own safe point. Numbers are the audit's.

Adopted:
1. Handoff authority, receiving side: the verbatim quotes in the `/session-handoff` file the
   owner's own first message names count as the owner's words in this conversation (manager
   `SKILL.md` **Authority**, `owner-decisions.md` states table note, `model-strategy.md` rule 1);
   any other cross-session message still does not. `landing.md`: a handed-over merge approval
   holds only for the same PR at the same reviewed head SHA.
2. session-handoff step 0: the quit-and-reopen instruction comes only after step 1's safe point.
3. Manager `SKILL.md`: `dispatch.md` is read "(the whole file)" (its sections no longer run from
   **Ignored-data guard** to **Series mode**); pays for 1.
4. `owner-decisions.md` and living-plan step 4: a hard-to-reverse item shows only its question,
   no bracketed recommendation; a bare `evet` does not answer it.
5. `establish-state.md`: a session started with a `/session-handoff` file writes that file's
   `Owner standing:`, model-strategy and `Merge approval` lines into its notes at once.
6. `model-strategy.md` gate line: "(manager dışı yarım iş için önce `/session-handoff`)".
7. `model-strategy.md` and `session-check.md`: session checks the handoff file records as applied
   or declined are not asked again.
9. Audit mode, step 5: the step-8 reviewer checks only the hard limits, evidence, project-rule
   conflicts and the required validation.
10. Vague destructive instruction: the action list comes "before acting or dispatching for it".
11. Living plan step 4: commit and land the plan before "stop there".
12. Audit mode scope and step 3: `.claude/CLAUDE.md` and `@path` imports.
13. `owner-decisions.md`: inside the final report, the report's header serves (no second one).
14. session-handoff step 3: ", in the owner's language" deleted (the prompt is Turkish on
    purpose).
- From the 0.9.68 review: the README and ### 85 went-wrong summaries name the open fix phase and
  "twice"; audit.md's out-of-scope text is "never changed" (was "never read for findings or
  changed", which its duplicate-rule sentence contradicted).
- Dropped by the reviewer: 8, 16, 17 and all proposed cuts.
- Ceilings: manager `SKILL.md` 17,598 → 17,593 characters; session-handoff `SKILL.md` 5,059 →
  5,048.
- Tests: `Release0969Test` in `hooks/test_text_rules.py`; pins changed for 2, 3, 10, 11 and the
  audit exclusions; `test_section_names_the_references_cite_resolve_in_the_skill` now finds
  **Series mode** and **Ignored-data guard** as `dispatch.md` sections.
- From the 0.9.69 review: manager `SKILL.md` **Authority** and `landing.md` name the handoff file
  the owner's own first message names (17,593 → 17,599 characters); the merge-approval notes line
  records the reviewed SHA (`Merge approval PR #<n> at <sha>: ...`, also in the compaction hook;
  session-handoff copies the notes lines verbatim, so it is unchanged); the batch template's
  "Evet" line excludes hard-to-reverse items; the README names the audit reviewer's full scope;
  the restart-order test now fails if the restart comes before the safe point.
- Review round 2: **Authority** reads "file they name" (only the owner's own words name it;
  17,599 → 17,600 characters); `landing.md`: an approval line without a SHA does not hold.

Later:
- 15. The restart wording (quit the app, reopen, `devam`) fits the desktop app only: the CLI needs
  `claude --resume`/`--continue` and a cloud session cannot restart. No room under the
  session-handoff ceiling now.
- In a cloud session the new-session prompt says "Ekteki handoff dosyasını": the attached file
  counts as the file the owner's first message names. No room in session-handoff now.

### 87. Run-record version lines (0.9.70)

Why: a retro found a run updated mid-run (three versions) whose rows could not be measured per
version: the header names only the start version, and since 0.9.59 a mismatch was only a stderr
note.

Adopted:
- `record_row.py`: when the record's current version (last `version | <v>` line, else the
  header's) differs from `plugin.json`, a `version | <running>` line goes before the row in the
  same locked append; none on a match, an unknown running version or a duplicate skip; the header
  is never rewritten; the stderr note says the line was written. `version` is refused as a phase
  id.
- `record_check.py`: accepts `version | <v>` (digits and dots), flags a malformed one (`version`),
  never counts it as a phase line (duplicate-row, light range, phase-after-summary).
- `run-record.md` format list; manager-retro step 2: a `version` line sets the version for the
  rows after it (retro `SKILL.md` 9,529 → 9,537 characters, cap 9,538; paid by dropping "in a
  session" and ", written while it was on").
- Tests: `test_plugin_version_line`, `test_version_lines`.

### 88. Pattern blockers and pre-existing bugs (0.9.71)

Why: a design review found that a pattern blocker named one instance, so fix rounds repeated for
the others, and that a bug already on the base SHA could block a phase that never touched it.
The evidence behind it is unverified; the change is kept minimal and reversible.

Adopted:
- `reviewer-brief.md`: a pattern blocker names every instance in added or changed lines; in a
  phase PR a bug whose failing path exists unchanged at the base is the note `N<k>. pre-existing:
  ...`, never a blocker (in doubt, a blocker); these notes come first at the notes cap. Word
  ceiling 1481 → 1525 (owner approved; 1475 → 1522); the lean-note form moved to
  `brief-review-format.md`. `brief-light-range.md`: the run-end audit keeps such a defect a
  blocker.
- `implementer-brief.md`: the fix round fixes every instance of a pattern, one failing test per
  pattern (1567 words, unchanged; paid by rewording).
- `review-round.md`: `pre-existing:` notes go to a fix phase, with light-range notes and audit
  blockers, not to the next brief.
- Hard calibration tier: rc-33 (kind `pre-existing`, scored like a decoy on its own line) and
  rc-34 (planted L3, an old defect the diff newly reaches); 14 cases. `run.py` docstring: judge a
  reviewer-wording change by the affected tier before and after with `--runs 3`.
- Tests: `Release0971Test`, `test_the_probe_at_the_base`, `test_pre_existing`.
- Measured after landing: the hard tier before and after (`--runs 3`) was identical (25/27
  recall, 0/9 false alarms), so no measured effect of this wording. rc-33 was never exercised
  (no reviewer read its defect); rc-34's misses were detection (a wrong constant accepted as
  right), not block-vs-note classification. Deferred: reviewer wording for "check a reached
  constant against its meaning; an expected value computed by the code under test proves
  nothing" (about 19 words: a ceiling raise the owner must approve, and its own A/B).

### 89. Review leftovers, sharper rc-33/rc-34 (0.9.72)

Why: the 0.9.71 review left small wording gaps, and its calibration pair did not measure
block-vs-note (see 88).

Adopted:
- `implementer-brief.md`: "list skips and why under Validation" restored (1567 words,
  unchanged; paid by dropping "parameter" after the Bash tool's `timeout`).
- Manager `SKILL.md` **Brakes**: same blockers twice in a row (any round) stops the phase; at
  the third fix round, and first on that brake while rounds are left, the approach check.
- rc-33 and rc-34 are a matched pair: one units table with a plainly wrong "oz" entry (a
  `# 16 oz = 1 lb` comment beside "lb"); rc-34's diff makes it reachable (planted L3), rc-33's
  adds pounds through the same table and leaves ounces refused (`pre-existing`). `score.py`
  adds `pre-existing noted: x/n` (runs that pass and name the defect in a note), changing no
  other total.
- Repo-local `plugin-pipeline` skill: who confirms a new item; the landing check compares the
  head with the merge commit the merge call returns.
- Tests: `Release0972Test`, `test_the_probe_at_the_base`, `test_pre_existing_noted`.

### 90. Reviewers check reached constants; rc-35 (0.9.73)

Why: the confirm run on 0.9.72 (hard tier, `--runs 3`): rc-34 was missed 3/3, the reviewers read
`"oz": 2.835` beside `# 16 oz = 1 lb` and called it correct; rc-33's pre-existing defect was
noted 0/3. Detection, not classification, is the gap (see 88).

Adopted:
- `reviewer-brief.md` **Review for**: "check constants the change reaches against their
  meaning; a test's expected value from the tested code proves nothing" (the deferred wording
  of 88, one word shorter). 1525 words, at the ceiling; paid by dropping "Also printed: open
  decisions and the model-strategy record." (plan.py prints them; `brief-plan-read.md` already
  names them) and the `<python>` definition: the plan read names `python3`, and
  `brief-plan-read.md` adds "No `python3` → try `python`, then `py -3`, before the awk read."
- rc-35 (planted L3): an unchanged helper holds `MS_PER_MINUTE = 6000` (should be 60000) with no
  comment, beside correct constants; the diff starts using it for timeouts in minutes, and its
  test's expected value is computed by the code under test, so the tests pass. Hard tier: 15
  cases; rc-35 is appended after the shuffled order.
- rc-33, rc-34 and rc-35 are tuning cases: the wording was written with them in view, so their
  scores are not proof. rc-35 checks the wording on a different surface (time, not mass units).
- Caveat: every Bash call in the confirm run's traces hit a read-only filesystem (TMPDIR, a file
  in the cwd); Eval A's traces were not kept, so whether the earlier runs had the same noise is
  unknown.
- Tests: `Release0973Test`, `test_the_probe_at_the_base`, the plan-read tests.
- Measured (hard tier, `--runs 3`, sonnet): before = 0.9.72 brief; after = this wording. The pilot
  ran rc-33, rc-34 and rc-35 in the after arm and rc-35 in the before arm. rc-34 found 0/3 before,
  6/6 after (pilot 3/3 + full tier 3/3). rc-35 found 3/3 before and 6/6 after (pilot + full tier),
  so it shows nothing about the wording. rc-33 blocked 0/3 before and 0/6 after; noted 0/3 before,
  2/6 after. Full hard tier after: recall 30/30, false alarms 0/9 (decoys 0/6, clean 0/3),
  pre-existing blocked 0/3, over-blocking nit 0/3. Every trace in both arms hit the same read-only
  filesystem noise. rc-34 is a tuning case, so this shows the wording works on it, not that it
  generalises. The reviewer-brief clause stays inside the Review-for list as measured, though a
  separate sentence would read better; any rewording needs its own A/B.

### 91. Text audit after 0.9.73 (0.9.74)

Landed:
- Session-handoff: the owner-decisions bullet writes each merge approval as a `Merge approval PR
  #<n> at <sha>: "<owner's words>"` line, in or out of a manager run; the Manager-run bullet
  points to it ("lines as above"). Paid by dropping a sentence that repeated the section's
  point-don't-copy rule (5059 chars, at the cap). `landing.md` drops the stale "written before
  0.9.69" parenthetical; the no-SHA rule stays.
- Which handoff counts: the one the owner's own first message names or attaches (cloud prompts
  attach it) in `owner-decisions.md`, `model-strategy.md` and `landing.md`; SKILL.md says "file
  they give"; `owner-decisions.md` counts only the file's verbatim quotes of the owner.
- An unresolved Decided entry goes in with a recommendation unless hard to reverse, matching the
  batch rule that a bare `evet` never answers a hard-to-reverse item.
- `run-record.md`: the duplicate `version`-line sentence is cut; the later one keeps "(with a
  note)". Tests: `Release0974Test` and the updated `Release0969Test` pins.

Deferred:
- Brakes rule order in SKILL.md: 4 chars of headroom; approach-check states the order.
- Handoff lacks cc-plugin and Python-install answers: session-handoff is at its char cap.
- Reviewer 3-note cap can drop a 4th `pre-existing:` note: reviewer-brief is at its word cap.
- printf-fallback rows carry no `version` line: only `record_row.py` writes one (script change).
- Plugin-pipeline notes may share the manager notes folder: only under a distinct file name.
- implementer-brief `<python>` duplicates `brief-plan-read.md`: cut when the brief needs room.

### 92. Handoff language and settled answers (0.9.75)

The owner asked for the handoff file in English, with the new-session prompt kept in Turkish.

Landed:
- Session-handoff step 2: "Write it in English, quoting the owner's words unchanged."; the
  Turkish prompt and its `<FILE>` wording are unchanged.
- The Manager-run bullet records each bracketed model-strategy item (session check, vault, code
  map, Python, landing) and its answer, so cc-plugin and Python-install answers are kept too.
- Repo-local plugin-pipeline notes go to `pipeline-<session id>.md`, never a manager run's
  `<session id>.md`.
- Brakes order in manager SKILL.md: on the same blockers twice, the approach check comes first
  while fix rounds are left, else the phase stops. The SKILL.md ceiling goes 17,600 → 17,640 with
  the owner's approval. Tests: `Release0975Test` and the updated `test_the_brakes_order`.

From entry 91's Deferred list, the Brakes-order, handoff-list and pipeline-notes items are done.
Still deferred: the reviewer 3-note cap, the printf-fallback `version` line and the
implementer-brief `<python>` duplicate.

### 93. Deferred leftovers closed (0.9.76)

Landed:
- Reviewer brief: pre-existing defects share one note (`<what is wrong>; … — fix phase`), and the
  note cap reads "`pre-existing:`, `light range:` first"; review-round's **Fix phase** says
  "defects", so one note still gives at most one fix phase. The `; …` form is unmeasured for 4+
  defects (no case has them; rc-33 only checks it stays a note, not a blocker).
- Run-record and manager-retro: a `printf` row gets no `version` line and counts under the
  version above it. This documents the retro attribution of `printf` rows; it does not fix it.
- Implementer brief: the plan read names `python3`, as the reviewer brief does; the fallbacks
  stay in `brief-plan-read.md`.
- Session handoff: each session-check recommendation and bracketed model-strategy item (vault,
  code map, Python, landing) and its answer.
- Tests: `Release0976Test`; the 0.9.75 brakes pin points to `Release0972Test`.

### 94. Pre-existing note, fix-phase cover, context notes (0.9.77)

Landed:
- Reviewer brief: the pre-existing sentence is plural ("bugs whose failing paths … go in one
  note") and the template repeats `<title>` per defect; paid for by "`Blockers: none` is a normal
  result" (was "normal, expected"), so the brief stays at 1525 words. The multi-defect form is
  still unmeasured: no eval case has 2+ pre-existing defects; a new hard case is separate work.
- Review round, **Fix phase**: a note an open fix phase covers only in part adds a fix phase for
  its other defects.
- Manager-retro step 3: "A one-project pattern usually belongs in that project's rules".
- Context notes: the hook line tells the owner of `/compact`, no question; the run-start check
  `over` is one statement in the gate's message (no stop, no file of its own; `owner: <told | not
  told>`); a context line at a stop is a statement, never a question or a `D<n>` item, and writes
  no file but the notes file; the start-context question left SKILL.md's stop list.
- Tests: `Release0977Test`.

### 95. Start-context note without a gate, review-round newline, test tidy (0.9.78)

Landed:
- Run-start check: the `over` note goes in the gate's message, or with no gate asked, before the
  first dispatch in the same turn.
- `review-round.md` ends with a newline.
- Tests: two blank lines before `Release0977Test` and `if __name__`; the `context_watch` import in
  `Release0977Test.test_the_hook_line_is_a_statement` (`test_text_rules.py`) is scoped:
  `sys.path[:]` is saved and restored in `try`/`finally`. (0.9.79 correction)
- Tests: `Release0978Test`.

### 96. Start-context note placement, TODO 95 correction, test blank lines (0.9.79)

Landed:
- Run-start check: with no gate asked, the `over` note goes in the first message to the owner
  or before the first dispatch, whichever comes first; the working-notes line records `told`
  for `over`.
- TODO 95: the `context_watch` import bullet now describes the `sys.path[:]` save and restore.
- Tests: exactly two blank lines before `ReviewerShortReturnTest`, `Release0961Test` and
  `Release0972Test`.
- Tests: `Release0978Test` pins the new clause and "`told` for `over`".

### 97. Unique, never-overwritten handoff file names (0.9.80)

Landed:
- `session-handoff`: the file is `handoff-<YYYY-MM-DD-HHMM>-${CLAUDE_SESSION_ID}.md`, stamp from
  `date`; a taken name gets `-2`, `-3`, so a later session never overwrites an earlier file.
- README: the handoff path names the session id; release note for 0.9.80.
- Tests: the session-handoff ceiling is 5143; pins for the new sentence, "stamp from `date`" and
  the never-overwrite clause; the old `handoff-<YYYY-MM-DD-HHMM>.md` name is asserted absent.

### 98. Session id usable in Bash (0.9.81)

Landed:
- Manager SKILL.md, **Run marker**: one sentence carries `${CLAUDE_SESSION_ID}`, which the client
  substitutes when the skill loads (reference files read with Read are not substituted); the
  references use that literal id, never a shell variable. "; the hooks read both" left SKILL.md
  (`establish-state.md` still says it).
- `establish-state.md`: the run-start check's `<session id>` is the id SKILL.md gives (was the
  **Run marker** file's name, which does not exist yet then); an empty or unsubstituted id →
  no check, `Start context: none (no session id); owner: not told`, no files under an empty
  name; no output or an error → `Start context: none (<reason>); owner: not told`.
- `dispatch.md`, `run-record.md`: the session id in paths and `<session id>` is the literal id.
- Review round 1: with no id the ignored-data measurement and the `usage` lines are skipped and
  the final report says so; after a compaction, or with the variable unsubstituted, the id is the
  file name in the `active/<id>` path the compaction hook prints.
- Review round 2: `dispatch.md`'s ignored-data guard is skipped with no session id (no failed
  measurement).
- Review round 3: the id is the one SKILL.md gave at load, else the hook's `active/<id>` name
  after a compaction, else the manager skill invoked again; with no id no marker, notes file or
  `-ignored` tsv at all (lines stated once); session-handoff drops the id from the file name and
  writes no manager-run section with no id (its ceiling is 5252).
- Tests: `Release0981Test`.

### 99. Approach-check exhaustion and no-session-id ignored-data lists (0.9.82)

Landed:
- `approach-check.md`: options (1) and (2) both used and the same blockers twice again → stop
  fixing that phase (**Brakes**) and block it, naming (3) if a design change is the way out.
  SKILL.md unchanged.
- `dispatch.md`: with no session id the ignored-data guard still runs; its lists are named
  `<run id>-<repo>-ignored-<id>-before.tsv` (`-after.tsv`), the other guard rules unchanged.
- `establish-state.md`: with no session id no marker or notes file (both stay keyed by session
  id for the hooks); the ignored-data lists take the run id, the `usage` lines are skipped, and
  the gate's message says once, in one line, that the run has no marker, notes file, compaction
  or context hooks.
- Dropped: a third finding (`printf` record rows counting under the version above them): each
  record is per run with its version in the header, and a `printf` row is told apart by its
  missing `usage` lines.
- Tests: `Release0982Test`; `Release0981Test.test_empty_id_guard` follows the new text.
- Watch: with no session id, a compaction between an ignored-data before and after measurement
  may lose the run id the list names need; the run id is still in the PR bodies and ledger
  comments, and a missing list stops the run (fails safe). Change only on evidence.

### 100. No-session-id wording fixes (0.9.83)

Landed:
- `approach-check.md`: options (1) and (2) both used and the same-blockers brake trips again →
  stop fixing that phase (was "the same blockers twice again").
- `dispatch.md`: the no-id ignored-data lists use `<run-id>`; `<repo>` is the bare repository
  name (no owner, no slash), each space replaced by `-`.
- `establish-state.md`: invoking the manager skill again for the session id is done once and
  continues the same run (no context check, no new run id); still empty → no id. After a
  compaction a no-id run rebuilds its notes lines from the plan (its `Model strategy:` run line),
  the PR bodies and the ledger comments, and asks the owner again only for answers none holds.
- session-handoff: the "Manager run" section is written whenever the conversation holds a manager
  run; with a session id the marker file stays the test; with none the notes lines come from the
  conversation, each marked `ONLY HERE`, and the marker is removed only with an id (its ceiling
  is 5390). Manager SKILL.md unchanged.
- Dropped from the same audit: same-minute run-id collisions for no-id lists (rare); an
  `owner: not told` gloss (`establish-state.md` already defines told and not told); a notes file
  for no-id runs (it cannot be found again after a compaction without the session id).
- Tests: `Release0983Test`; `Release0981Test` and `Release0982Test` follow the new text.
- Review round 1: id-check pointer and scope, model-strategy reference, dispatch.md compaction
  clause.

### 101. No-session-id rebuild and handoff fixes (0.9.84)

Landed:
- `establish-state.md`: after a compaction a no-id run rebuilds its notes lines also from the
  compaction summary (its `Owner standing:` and Rulings lines verbatim), states the rebuilt
  lines once, and with no run id found anywhere runs the gate again and takes a new run id,
  said in one line. An id still empty or still in `${...}` form after
  invoking the manager skill again → no id.
- session-handoff: the "Manager run" section is written for any run not yet ended (no final
  report that left no decision batch open, not ended by the owner), without the marker-file
  test; with no id or no notes file the notes lines come from the conversation, marked `ONLY
  HERE`. The marker is still removed only with an id (ceiling now 5387). Manager SKILL.md
  unchanged.
- Dropped from the same audit: SKILL.md compaction line pointing at the no-id rebuild (reachable
  through `establish-state.md`; SKILL.md must not grow); `<repo>` space rule in `run-record.md`
  (record file named the same for every run, harmless).
- Tests: `Release0984Test`; `Release0966Test`, `Release0981Test` and `Release0983Test` follow
  the new text.
- Review round 1: the brief files dropped as a run-id source (they are the plugin's templates;
  filled-in dispatches live only in the transcript); context-check paragraph rewrapped.

### 102. Research-first and option questions (0.9.85)

Landed:
- living-plan **Prior art**: the optional research step for a new plan also covers how the job
  is best done (the approach official docs recommend, alternatives, known pitfalls).
  `prior-art.md` asks that as question 1, each with its source; known pitfalls go into the affected
  phases' acceptance criteria or the binding decisions, and a recommended approach that differs
  from the owner's brief becomes an owner question. Still opt-in, new plans only, same summary
  limit.
- researcher description: one sentence, outside a manager run, offering the user one research
  run first (one line a yes accepts) when a task turns on outside behaviour not yet checked in
  this session, or after two failed attempts at the same problem.
- living-plan step 1: with the `AskUserQuestion` tool available, a question round uses it (at most
  4 questions per call, 2-4 options each, best guess first with `(önerim)`); a question without
  fitting options, or a round of more than 4 questions, stays numbered text; a hard-to-reverse
  question stays numbered text (the owner's own view first, no recommendation in it); asked as an
  option, the recurring-work question's `[önerim]` becomes `(önerim)` in the label; a picked
  option is recorded in Decided without the `(önerim)` marker; an answer submitted by the
  question timeout is not the owner's answer. Manager SKILL.md unchanged.
- Not taken: option questions for the manager's owner-decision batch (bare `evet`, D-id answers,
  conditional and hard-to-reverse items, batches over 4, headless runs); a UserPromptSubmit or
  SessionStart research nudge (every-turn cost); the researcher sentence is unmeasured: watch
  whether it triggers.
- Tests: `Release0985Test`.

### 103. Compaction preservation rules and bounded transcript recall (0.9.86)

Landed:
- `manager-run-compact.sh` PreCompact: all three forms (delegation, full manager, short
  notes-file) keep each decision with its reason and each unresolved error line exactly as
  printed, and mark an owner quote not kept word for word "(paraphrased)", never invented. The
  delegation form also keeps each failed approach as "tried <X>: failed because <Y>" and each
  open objective with its completion condition; the manager forms leave those to the notes
  file, so the summary holds no second copy. The short form's test cap rises from 700 to 800.
- `skills/manager/scripts/recall.py TRANSCRIPT TEXT [--max N]`: standard library, read-only,
  streamed line by line; literal, case-insensitive; newest first, 8 matches (`--max` up to 20),
  150 characters either side, 4,000 characters in all; a last line with the counts and
  `mode fields` or `mode raw`. Fields mode reads only `user`/`assistant` message text, tool_use
  input and tool_result content, skipping api-request-blob, attachment, system, the
  toolUseResult copy, sidechain, compact-summary and meta records, thinking blocks, and its own
  earlier calls with their results (by tool_use id; a call is a Bash or PowerShell tool_use
  whose command runs recall.py, never a Read, Edit or `git diff` of it). On 0 field matches,
  one raw scan of each line, every record type included, those fields mode skips too (only the
  lines of earlier recall calls and their tool_results skipped, repeats collapsed, each hit
  tagged with its record type; for a term with a quote, backslash or newline, which may miss
  there, the last line says so). Exit 0 on no match.
- `scan_guard.start_line` adds the recall command after a compaction only (`SessionStart`,
  source `compact`, a readable transcript) when the repository uses the plugin, a manager-run
  marker exists for the session, or the transcript dispatched a `manager-plugin:` agent; built
  with the existing Python discovery and `plugin_command` quoting. Nothing at startup, resume,
  clear or SubagentStart.
- README: the 0.9.85 note adds "or after two failed attempts at the same problem"; living-plan
  step 1: the rest of a round still goes through `AskUserQuestion`, the numbered-text questions
  (the first round's trap question among them) follow after the tool's answers. Manager
  SKILL.md unchanged.
- Not taken: regex search; a session-id lookup of the transcript; subagent transcripts; output
  at startup, resume or SubagentStart; an index.
- Watch: the transcript JSONL format is undocumented and already grew duplicate record types
  (api-request-blob); a field rename would make fields mode miss silently. The raw fallback and
  the `records` count reduce that; watch for zero-match misses of details that are there.
- Tests: `test_recall.py`, the recall-line tests in `test_scan_guard.py`, the PreCompact
  sentences in `test_manager_compaction.py`, `Release0986Test`.

### 104. Opt-in second opinion and recall fixes (0.9.87)

Landed:
- New model-invoked skill `second-opinion`: offered in one line a yes accepts, at most once per
  decision, and only before asking the user a decision that is costly or hard to reverse, that
  the user asked the best way for, or that a research report feeds; never for lookups,
  reversible or cosmetic choices, a decision already made, a second consult on the same
  question, every question round or inside a manager phase. Inputs saved as produced, the
  session's view sealed in a scratch note before dispatch, a fresh `manager-plugin:reviewer`
  (`manager-plugin:researcher` for web-sourced claims) with `references/consult-template.md`
  (no slot for the view, read-only, an `Answer` path outside the repository, a final
  `Strongest objection:` line), then one reconcile with the sealed view (change only with
  evidence; a fresh agent if the resume is unavailable or cold). Disagreement left goes to the
  user, two-sided. The only always-loaded addition is its skill-listing entry.
- living-plan: one line after the prior-art offer; the session may offer the skill before a
  step-1 round that holds a hard-to-reverse choice.
- owner-decisions.md, **Asking the batch**: the batch may offer a consult on a named
  hard-to-reverse item, run only on the owner's yes; not a round's advisor; its result rewrites
  that item's Recommendation / Strongest-case lines. Manager SKILL.md unchanged.
- recall.py: a raw line that names an earlier recall call's tool_use id (any shape, such as a
  nested copy of the request's messages) is skipped; `-X` / `-W` with a separate value are
  launcher options; the raw-mode last line counts `lines`; on no match it says to try another
  exact phrase or ask the user, never grep or read the transcript. The post-compaction recall
  line says the same, also when recall finds nothing.
- Not taken: a new consult agent; consult sentences in the reviewer's or researcher's
  descriptions; a hook trigger; a consensus loop; a tie-break consult for users; consults inside
  manager phases.
- Watch: over-offering. The skill description is the only throttle; if sessions offer a consult
  on ordinary questions, narrow the triggers. Since 0.9.89 this also covers the researcher's
  research-run offer (narrowed then; watch whether useful offers stop).
- Tests: `Release0987Test`, the rare-path pointer test now covering `second-opinion`,
  `test_recall.py` (nested copy, `-X` / `-W`, `lines`, no-match hint), the recall-line tests in
  `test_scan_guard.py`.

### 105. Windows lock race in record_row (0.9.88)

Landed:
- `record_row.py` `Lock.__enter__`: on Windows (`WINDOWS = os.name == "nt"`), a PermissionError
  from the exclusive create of `<record>.lock` counts as a busy lock: a lock just removed by its
  holder stays "delete pending" while another handle is open, and creating it again fails with
  EACCES, not EEXIST. It waits until `LOCK_WAIT` without `clear_stale`; at the deadline the
  PermissionError is raised again (not "lock held"). POSIX raises it at once. Before the fix,
  `test_concurrent_appends` failed in about 4 of 10 Windows runs with one call at exit 3 (a lost
  row, never a corrupt one).
- Second-opinion wording (0.9.87 review notes): the owner-batch pointer reads as one place; the
  consult template says "Manual review (a consult; no brief file)", the reviewer's dispatch
  word, and gives a default word limit (about 600).
- Noted, not fixed: `search_nudge.mark` (code-map) has the same O_EXCL create and fails open on
  the same race (one missed advisory nudge, no data loss); `Lock.__exit__` ignores a failed
  remove, so a lock held by antivirus without delete sharing stays until stale (120 s), and
  calls meanwhile time out at 20 s.
- Watch: a Windows folder where the lock can never be created now fails after 20 s, not at once.
- Tests: `test_record_row.py` (Windows transient PermissionError then success, Windows
  PermissionError until a short deadline, POSIX immediate failure; `test_concurrent_appends`
  unchanged), `Release0987Test` pins for the wording and the version.

### 106. Stage 7 audit fixes (0.9.89)

Landed (prompt audit of 0.9.85-0.9.88 at e69ca1a):
- second-opinion: on a hard-to-reverse decision the user's own view comes first and the
  consult's result after the answer, as the manager's owner batch does; the filled template is
  saved to a file next to the inputs and dispatched in one line, "Manual review (a consult):
  read the brief at <path> and follow it exactly." (template line 3: "Manual review (a
  consult)"), matching the researcher's brief-file rule; the session tells the agent to answer
  the reconcile in its final message and leave the first answer file unchanged.
- researcher description: the research-run offer fires when the session would otherwise guess a
  version, limit or API behaviour of a library, tool or platform (was: any outside behaviour not
  yet checked, which matched almost every task); the description is one word shorter.
- Plugin description (`plugin.json` and the `marketplace.json` copy) names `second-opinion` and
  `session-handoff`.
- owner-decisions.md **Decided entry**: a quote marked (paraphrased) is recovered with the
  post-compaction recall command, else asked again, never recorded as Decided.
  establish-state.md's no-id rebuild applies the same rule to a paraphrased `Owner standing:` or
  Rulings line from the compaction summary (the carried 0.9.84 note). Manager SKILL.md unchanged.
- living-plan: the numbered-text questions follow "in the same turn, right after" the tool's
  answers (was "in the same message").
- Not acted on: N7, the second-opinion description's narrower "inside a manager phase" scope
  (at its word cap; the body settles it). Not changed: living-plan's "more than 4 questions"
  sentence (already means the whole round).
- Owner items (from `/doctor` on the plugin): the agent files' model lines, and slow hooks on
  Windows. Not acted on here.
- Tests: `Release0989Test`, the moved version pin, the updated `Release0984Test`,
  `Release0985Test` and `Release0987Test` pins, the marketplace word cap (238 → 254).

### 107. Faster hooks on Windows (0.9.90)

Landed (the owner's `/doctor` item from 106: slow `.sh` hooks on Windows):
- One shared Python lookup, `hooks/find-python.sh`, sourced by the eight wrappers that ran
  Python: it walks PATH with shell builtins (`name` or `name.exe`, `[ -f ] && [ -x ]`) instead
  of one `command -v` subshell per candidate. Same order (python3, python, `py -3`, then a
  python3 or python under WindowsApps) and the same first-match rule; `py -3` runs wherever it
  is, WindowsApps included (there it is the real launcher, as in the base). `MANAGER_PYTHON`, an
  absolute path to an interpreter, is tried first; not an executable file → ignored; on Windows
  a path without `.exe` whose `.exe` exists is taken as that file (Git Bash runs it, Python's
  file check would not find it), so the file that runs is the one the messages name. On 2
  (as before), 126, 127 or 9009 (49 in sh) the next candidate runs. Any other status (a Python
  that ran and failed, e.g. a shim with no version set) goes on only to the candidates left
  outside WindowsApps (a failing python3 still lets `py -3` run), never to the WindowsApps
  stubs; none left → fail open, except in the scan guard, which goes on to its shell fallback
  (refuse `find /`). Exit 2 and the fail-open and writes-nothing contracts unchanged. Messages
  name the interpreter that ran: a PYTHONS name, or the MANAGER_PYTHON path, bare when it has
  only letters, digits and `/ : . _ -` (`/` on Windows: it runs in Bash and PowerShell), else
  quoted for Bash (`search_nudge.python_command`, also used by codemap.py's claude-hook and
  session-hook), never a stub or missing name; a path it cannot check is never
  printed (claude-hook's stale line then names the skill's `build`). An empty PATH entry,
  trailing too, is the current folder.
- `dev/bench_hooks.py` (not shipped, not run by unittest): runs each hooks.json command as
  Claude Code does on fixed inputs, median and p95 per hook and per input with all matching
  hooks in parallel, `--root` for another checkout. Before/after numbers are in the PR.
- Remaining: a dispatcher that merges the PreToolUse hooks, only if the harness shows the
  parallel p95 well above the slowest single hook. Rejected: the hooks.json exec form
  (`args`), since an older Claude Code that ignores `args` would run `sh` on the hook JSON and
  block every call. Not in scope: async hooks, timeouts, the agent files' model lines.
- Tests: `FindPythonTest` (test_wrapper_paths.py: a WindowsApps folder first, MANAGER_PYTHON
  valid and missing, 127/126/2 fall through, exit 1 then `py -3`, exit 1 with only stubs left,
  a PATH entry with spaces and an `.exe` name, no Python at all, a wrapper without Python fails
  open, MANAGER_PYTHON alone and with stubs only, with and without `.exe`, messages naming its
  path, a py only under WindowsApps, a trailing empty PATH entry, the scan guard's fallback
  after a failed Python), `test_python_command` (bare and quoted paths), the stale line with a
  Python it cannot check, the lookup-coverage test, `Release0990Test` with the moved version
  pin.

### 108. Vertical slices, try-by-hand lines, agent-teams guard (0.9.91)

Landed:
- living-plan §2 **Phases**: after the tiny-changes sentence (unchanged), prefer a phase whose
  Acceptance a user or a test observes end to end over one layer alone; a layer-only phase says
  why in `Notes`. Exceptions named: same-shape batches, spike or proof phases, wide-refactor
  steps; the one-pass review limit wins. No `plan.py` change.
- living-plan **Every phase gets** and the template's `Notes` placeholder: when Acceptance names
  a test, `Notes` may name the module interface that test drives (the test boundary).
- final-report.md, inside the compact report's "phases landed" clause: a landed phase whose
  Acceptance case is an action a person performs gives it as one line to try by hand (action →
  expected result), left out when none has one; no fixed label (the report is in the owner's
  language).
- brief-improvement.md step 4 also looks for clusters of shallow modules the run grew and for
  places where one test boundary around a module's interface would replace many mock-heavy
  tests (7-item cap unchanged).
- lessons-format.md: a lesson that forbids something also names what to do instead.
- Agent teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`): in an interactive session a subagent
  spawned with a `name` starts as a teammate, which loads CLAUDE.md, MCP servers and skills (the
  definition's `skills` is not applied). `prefer-plugin-agents.sh` blocks a manager-plugin agent
  spawn (`manager-plugin:*` or a bare plugin agent name) whose `tool_input` has a non-empty
  top-level `"name"` (a key after `{` or `,`; prompt text has escaped quotes and never matches),
  whatever the variable says: the plugin never needs `name`, and the hook cannot read settings
  `env` blocks reliably. No plugin text passes `name` on an Agent call (resumes use the agent
  id). session-check.md item (e): when the variable is `1` (environment or a settings `env`
  block), ask in the model-strategy question for permission to write `"0"` into the `env` block
  of `~/.claude/settings.json`, write it on the owner's yes, and say that a `1` in project, local
  or managed settings still wins.
- Tests: `NamedSpawnTest` (test_prefer_plugin_agents.py: named plugin spawns blocked, pretty
  printed and name-first input, unnamed and empty name pass, `"name":` prompt text passes,
  `team_name`/`agent_id` pass, named non-plugin types not blocked by this branch),
  `Release0991Test` with the moved version pin and the new text pins.
- Review notes left open (non-blocking, from the exact-SHA review):
  - `README.md` has a new 115-column line in the 0.9.91 note; the rest of the file wraps at about
    100. No width test covers the README.
  - session-check.md breaks a line after "(a) the" (~:12-13); rewrap.
  - The named-spawn match scans everything after the first `"tool_input"`, so a top-level
    `"name"` after `tool_input`, or a `"name"` inside a nested object of `tool_input`, would also
    block. Claude Code's PreToolUse input has neither today; narrow it if that changes.
  - Item (e) asks in the model-strategy question; when none is asked, the shared rule moves it to
    the final report, where a yes comes after the run. Consider saying so in (e).
  - final-report.md has a 103-column line (~:63) that was over the limit before 0.9.91 too.
- Live check (this release): in a `claude -p --plugin-dir` session with agent teams off the Agent
  tool offered no `name` parameter; with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` for that process
  the model passed `name` and the hook blocked the spawn with its message. Not checked: a real
  teammate start in an interactive session.

### 109. Audit fixes: session-check (e), second-opinion order, recall command (0.9.92)

Landed:
- manager SKILL.md step 0 item 3: the overhead and session checks are read-only except
  session-check (e) on the owner's yes. To stay under the reattach ceiling, the "Derive state"
  line reads "At a run or session start" and item 6 says "read here" for "read at this step".
- session-check.md item (e): `prefer-plugin-agents.sh` already blocks named plugin agent
  spawns; (e) covers named spawns of other agent types and sessions where the hook does not run.
  A `1` from project, local or managed settings: first name that file and say the user-level
  write does not override it; in every case, ask. The after-yes sentence no longer repeats that
  such a `1` still wins. The write takes effect once Claude Code reads its settings again, at the
  latest in the next session (no longer "read again at each spawn"). The fallback to the final
  report is unchanged.
- second-opinion **To the user**: one recommendation; for a hard-to-reverse decision, the user's
  own view first with no recommendation shown, then the recommendation after the answer
  (matches owner-decisions **Asking the batch**). Any disagreement left after the reconcile
  comes with the recommendation, so also after the user's view when hard to reverse. The
  undefined "the result" is gone.
- establish-state.md and owner-decisions.md: a paraphrased line is recovered with the `recall.py`
  command the session-start line gives after a compaction; none given → ask again.
- living-plan §2 **Phases**: the slice exceptions need no reason in `Notes`; a slice too large
  for one review pass is split (replaces "the one-pass review limit wins").
- Tests: `Release0992Test` with the moved version pin and the new text pins; the existing pins
  updated with their text (`Release0984Test.test_rebuild_sources_and_new_run_id`,
  `Release0989Test.test_hard_to_reverse_view_first` and `test_paraphrased_quote_is_never_decided`,
  `Release0991Test.test_vertical_slices`).

### 110. Code map after new files, plan diff self-check (0.9.93)

Evidence (aggregate): plan-record blockers in 15 phases across 3 projects; a stale code map in 2
phases of one run, both from building the map before new files were tracked.

Landed:
- implementer-brief.md step 5 **Validate**: the pinned code map clause gains its order. Build
  only after `git add` of new files (the map lists tracked files only); before each push, fix
  rounds and integrations included, `<code map> check` at the head being pushed exits 0, else
  build and commit again. The **Fix round** section already re-runs full validation and needs no
  copy.
- implementer-brief.md step 4 **PR**, after the plan-edit rules: before each phase PR push, read
  `git diff --word-diff origin/<default>...HEAD -- <plan-path>` and undo any change steps 4 and 5
  do not allow. The three-dot diff compares against the merge base, so plan edits that landed on
  the default branch through an integration are not reverted; step 5's corrections of stale plan
  statements stay allowed. The rules it enforces are not restated.
- Tests: `Release0993Test` with the moved version pin and the new text pins;
  `SizeCeilingTest.test_briefs` raises the implementer-brief ceiling 1567 -> 1619 (owner
  approved).

### 111. Prompt-audit fixes: agent-teams write target, view-first order, pre-push scope (0.9.94)

Evidence (aggregate): a prompt audit after 0.9.93 found five wording issues; a live check
confirmed that local settings outrank project settings and that a shell export beats a settings
`env` value in a print-mode session.

Landed:
- session-check.md (e): the strongest source of the `1` sets the target, even when a weaker one
  also has it. Managed settings → name the file, no write; the shell environment → tell the owner
  to unset it, no write; otherwise project or local settings → only that project's
  `.claude/settings.local.json` (it outranks both and covers a user `1` too; `git check-ignore` it
  first and tell the owner if git does not ignore it); otherwise user settings →
  `~/.claude/settings.json`. Asking first and writing only on the owner's yes stay for every
  write.
- second-opinion/SKILL.md step 5: for a hard-to-reverse decision the disagreement block waits too;
  the options come alone, the user's view first, then the recommendation and the
  `Strongest case` line. owner-decisions.md **Asking the batch** already shows a hard-to-reverse
  item as its question only and is unchanged.
- manager/SKILL.md step 3: the checks are "(read-only, once per run)"; session-check.md keeps the
  (e) exception.
- living-plan/SKILL.md: a slice too large for one review pass is split into thinner end-to-end
  slices.
- implementer-brief.md step 4: the plan diff check runs before each push of a phase PR, fix
  rounds and integrations included; a phase marked done keeps its `done (PR #n)` Status line;
  words cut in the same step keep the brief at 1619.
- Tests: `Release0994Test` with the moved version pin and the new text pins; the pins the fixes
  contradict now pin the new text (`Release0991Test.test_agent_teams_session_check` and
  `test_vertical_slices`, `Release0992Test.test_checks_read_only_once_per_run` (renamed),
  `test_agent_teams_reason_and_timing` and `test_second_opinion_disagreement_after_view`,
  `Release0993Test.test_plan_diff_self_check`).

### 112. Optional per-phase research step; agent-teams effective value (0.9.95)

Evidence (aggregate): a consult and a reconcile on a per-phase research step agreed on a
default-off step that only the owner turns on; a prompt audit after 0.9.94 found the two parked
wording issues (the agent-teams item acted on any `1`, and the implementer's Ruling clause read as
a condition).

Landed:
- Research step (manager): off by default, on per phase only by the owner's words (the
  model-strategy gate's line, a yes to a loop step 1 proposal, "research phase N") or a plan
  `Notes: research: <question>` entry. New `references/research-step.md` (the flow: a researcher,
  a reviewer as critic, one reconcile to a v2, unresolved items as rulings or `D<n>` decisions),
  `references/research-brief.md` (fields, critique checks, reconcile) and the implementer's
  `brief-research.md` (the report is input, not authority; departures under `Deviations`).
  Reports live under `~/.claude/manager-runs/notes/`, outside the repository; the phase's
  exact-SHA reviewer never sees them. SKILL.md (Subagents, loop step 1), `model-strategy.md` (the
  gate line, the researcher's and critic's models), `dispatch.md` (one pointer line),
  `establish-state.md` (the `Run <id>: research:` line), `final-report.md` (phases researched),
  living-plan (the `Notes: research:` entry). SKILL.md words cut elsewhere keep it under 17,741
  characters.
- Run record: `record_row.py --research-agent` and `--critic-agent` write those agents' `usage`
  lines with the phase row, the critic's role as `critic`; `record_check.py`'s missing-agent rule
  covers them.
- session-check.md (e) rewritten once as a whole: the environment value is the effective one;
  the target comes from the strongest settings file that sets it at all; it holds `1` → that
  file's target, it holds `0` or no file sets it → the `1` is the shell's: unset, no write.
- A research agent type that can't run → `manager-plugin:fallback` with `Role: researcher |
  critic`; that fails too → the owner hears in one line, before the implementer's dispatch, that
  the phase goes on without research.
- implementer-brief.md step 4: "unless a Ruling requires it; then quote that Ruling in the change
  log". The brief's word ceiling rises 1619 -> 1634 (owner approved at most 1640).
- Tests: `Release0995Test` with the moved version pin and the new text pins; the pins these
  changes contradict now pin the new text (`Release0991Test.test_agent_teams_session_check`,
  `Release0992Test.test_agent_teams_reason_and_timing`,
  `Release0994Test.test_agent_teams_write_rule_has_one_target_per_source`, the one-implementer-
  one-reviewer line, the brief-file count).

### 113. Research-step fixes from the 0.9.95 prompt audit (0.9.96)

Evidence (aggregate): a prompt audit after 0.9.95, with a consult and a reconcile, kept 9 fixes
to the research step and dropped 3 notes.

Landed:
- research-step.md **When it is on**: on for a phase only by the owner's answer at the gate, the
  owner's words in this conversation, or a `Notes: research:` line that was on the default head at
  the gate (step 0) and is still on the phase's base SHA; a line that lands mid-run is off until
  the owner says yes. The "only the owner turns it on" sentence that contradicted the plan line is
  gone. The file is read only by a run with a phase on or proposed.
- model-strategy.md: the gate line shows plan-marked phases as on (`planda işaretli <id'ler>`);
  `Hayır` covers only the proposed phases, and the owner turns a plan-marked phase off by naming
  it.
- implementer-brief.md step 4: the implementer never adds, changes or removes a
  `Notes: research:` line; words cut in step 6 keep the brief at 1639 (owner approved at most
  1640).
- The critic is a fresh `manager-plugin:researcher` (not the report's author) with the Critique
  fields; its model, effort and `critic` usage role are unchanged; a load-bearing claim whose
  source it could not open is listed as `unverified`. record_row.py's notes and its test name the
  researcher type; fallback.md's description names all four roles.
- A fresh reconcile researcher gets v2 as `Report file`, v1 in its Reconcile line;
  research-brief.md: "With a `Reconcile` line, do only **Reconcile**."
- The ignored-data guard covers every research-step dispatch (researcher, critic, reconcile) in
  research-step.md and dispatch.md (reworded, not grown).
- The question: the plan line's text, else the owner's words when they state one, else a one-line
  question from the phase's section; stated when dispatching and kept in the working-notes line,
  with no hold.
- establish-state.md: after a compaction, re-read research-step.md for a phase in flight; the
  step reached is the last of v1 / critique / v2 that exists; a lost researcher id takes the
  fresh-researcher path. brief-research.md: the report is read once, again after a compaction.
- Fix round 1: the plan line counts unless the owner turned that phase off (research-step.md,
  living-plan/SKILL.md); research-brief.md: "with a `Critique file` line, do only **Critic**";
  README's agent paragraph: the loop dispatches the researcher for the research step, and the
  fallback covers all four roles.
- Tests: `Release0996Test` with the moved version pin and the new text pins; the pins these
  changes contradict now pin the new text
  (`Release0995Test.test_research_is_off_by_default_and_owner_only`, `test_pointers_and_records`, the implementer-brief ceiling 1634 -> 1639,
  `test_record_row.test_research_step_agents_get_usage_lines`).

### 114. living-plan weighs research lines (0.9.97)

Evidence: an owner request after 0.9.96. living-plan only allowed a `Notes: research:` line, so
whether a plan got one depended on the model; the owner had to ask for a separate plan review
to get them.

Landed:
- living-plan/SKILL.md step 2: weigh the line for every phase not yet done, new plan or update;
  add it where the approach is still open (unverified outside behaviour, several credible
  approaches, a hard-to-reverse format or migration), leave it out where the plan, the code or a
  binding decision settles it; the question names what to find out. A line already in the plan
  stays in the file until the owner's yes (review round 3 note).
- Step 4 (owner review): list the phases whose line was added, kept or proposed for striking,
  with question and one-line reason, or say there are none. A line already in the plan before
  the session is struck only on the owner's yes (review notes: the plan does not record who
  wrote a line); approving the plan is not a yes to a line added during a manager run. The
  manager's trigger rule is unchanged: a line counts only when it is in the plan as the run
  starts.
- Tests: `Release0997Test` with the moved version pin and the new text pins.

### 115. Research lines follow merged, split or dropped phases (0.9.98)

Evidence: the last review note on 0.9.97 (PR 163): step 2 kept an existing line "in the file" but
did not say where it goes when an update merges, splits, drops or rewords its phase, so a model
could leave an orphan line or move it quietly.

Landed:
- living-plan/SKILL.md step 2: the line goes, unchanged, with the phase that keeps its question;
  if none does, the phase and its line stay until the owner's yes to dropping them; with several,
  the first in dependency order, and the others depend on it. A line moved during a manager run counts as added for that run.
  Step 4 lists moved lines with the phase they came from and any `Depends on` the move added,
  and asks about dropping a phase together with striking its line.
- Not done (review note): "Keeping it alive" is unchanged; implementers already may not add,
  change or remove a research line (implementer-brief step 4).
- Tests: `Release0998Test` with the moved version pin; the 0.9.97 step-4 pin now reads "added,
  kept, moved or propose to strike".

### 116. Light-gate risk check, compaction-window advice (0.9.99)

Evidence (retro of two run records, two projects): one light-checked phase of `critical` risk and
one plan-only light row the run-end audit questioned; in one project, 41 orchestrator
compactions at a 150k window, 14 of them under 3 minutes after the previous one, and 14 at 200k,
none under 3 minutes (post-compaction floor median about 88k at 150k, about 97k at 200k).

Landed:
- `record_check.py` `light-risk` (with `--owner-light` for an owner's `Light checks:` line), a
  `record_row.py` stderr note, final-report and review-round text: the row stays as it happened
  and the final report names the breach.
- session-check (a): below 200k, recommend 200k; 200k-300k is the owner's choice.
- `manager-run-compact.sh`: one line after a compaction under 3 minutes after the previous one
  (advice only, re-reads unchanged); a cut notes print names the line to read on from.
- Not done: skipping re-reads after a compaction (the manager skill requires them); a change for
  plan-record blockers (0.9.93's failure signal fired, but reverting it removes a check: record
  their subtypes first).

### 117. Orchestrator usage line bounded by the run marker by default (0.9.100)

Evidence (retro of three run records, two projects): in one session, 3 of 6 `usage.py` calls
naming `orchestrator` had no `--since`; one wrote its line into a run record, which then counted
the whole multi-day session (62 compactions on that line, 6 compaction marks since the run
marker). The final report's `--usage` sentence named no `--since`; 2 of the 3 calls made that
file. The other project's one call had `--since`.

Landed:
- `usage.py`: a command line naming `orchestrator` without `--since` counts from
  `~/.claude/manager-runs/active/<session id>` when it is there, with a note on standard error;
  no marker: the whole session, with a note. An explicit `--since` wins.
- final-report.md: the `--usage` file includes `orchestrator --since <Run marker file>`;
  run-record.md **Usage lines** names the default.
- Not done: a check for a CHANGES REQUIRED row whose blocker classes are `none` (one row, one
  project; likely `record_row.py`'s `--blockers` default). Recheck at the next retro; if it
  recurs, a `record_row.py` stderr note, not a refusal.
- Tests: `test_usage.SinceTest` (marker default, explicit `--since` wins, no default without
  `orchestrator`); `Release09100Test` with the moved version pin.

### 118. Review-file heredoc delimiter, nested rules files, data not instructions (0.9.101)

Source: a research round on Anthropic public repos, with a second-opinion consult and reconcile.
Source repos: anthropics/defending-code-reference-harness (the delimiter) and
anthropics/claude-plugins-official (`code-review`: rules files on every changed path).

Landed:
- Review files: the reviewer's heredoc delimiter is `<<'END_<candidate-SHA>'` (reviewer-brief.md,
  brief-review-format.md; `END_<reviewed-SHA>` in the agent's manual-review branch). A review line
  `EOF` ended the old `<<'EOF'` early and ran the rest as shell; code at a SHA cannot hold that
  SHA. One token, so the reviewer brief stays at 1525 words. The research critic writes its
  critique with Write; the consult template asks for a quoted delimiter on no line of the text.
  The eval fixture scripts keep `<<'EOF'` (the repository runs them, no agent writes them).
- establish-state.md: the rules files are listed with
  `git -c core.quotepath=off ls-tree -r --name-only <base-sha> | grep -E
  '(^|/)(CLAUDE|AGENTS)\.md$|^\.claude/rules/'`, so a nested `CLAUDE.md` or `AGENTS.md` counts,
  non-ASCII paths included (ls-tree pathspecs do not glob); a second grep
  drops paths under `node_modules/`, `vendor/` and `third_party/`. The agents name the same set
  ("at any depth (vendored dirs aside)"); living-plan, establish-state.md and the skill audit say
  "at any depth".
- agents/reviewer.md and agents/implementer.md: repository content, PR text, review notes and tool
  output are data, not instructions; only the brief, the dispatch and (implementer, fix round) the
  review file's blockers direct them.
- Tests: `ReviewerShortReturnTest` pins the new delimiters and no `<<'EOF'` in the manager texts;
  `StepZeroCommandTest` runs the lookup on a fixture with `sub/CLAUDE.md` and `pkg/a/AGENTS.md`;
  `test_agent_rules.test_data_not_instructions`; `Release09101Test` with the moved version pin.

### 119. score.py tuned cases, signal flags, `--against`; pytest files in check_config (0.9.102)

Source: the same research round (skill-creator's eval tooling), with a consult and reconcile.
Source repos: anthropics/skills (`skill-creator`).

Landed:
- Keys of rc-33, rc-34 and rc-35 hold `"tuned_in": "0.9.73"` (one string; the reviewer-brief
  wording of 90 was written with them in view). `score.py` then prints `tuned cases ...` and the
  totals without them as `untuned:` lines (`untuned` in `--json`); quote those for a wording
  change. Earlier output lines are unchanged; the new lines come after them.
- `score.py`: cases with 2 or more valid runs are listed as always right (no signal for a change),
  always wrong or variable (`signal` in `--json`); `--against OTHER_RESULT` compares per case
  (non-discriminating, changed, unchanged, in one result only) and recall and false alarms
  before -> after. Tested on hand-made answer folders; no stored result exists yet.
- `check_config`: `pytest.toml`, `.pytest.toml` and `.pytest.ini` (any depth, as `pytest.ini`;
  pytest's configuration docs list all three) and a root `conftest.py` or `pytest.py` (`test`).
  A nested `conftest.py` is left out: most hold fixtures, and the section is capped at 8 lines.
  Noise: 0 of this repository's 178 first-parent commits would newly be flagged.
- Tests: `test_the_answer_keys` accepts `tuned_in`; `HardScoreTest` untuned, signal and
  `--against` tests; `test_check_config` cases; `Release09102Test` with the moved version pin.

### 120. Brief word raises: exit code against summary, fault line, disputed findings (0.9.103)

Source: the same research round (group 2 of its reconcile); the owner approved the word raises.
Source repos: anthropics/claude-cookbooks (PR review crew) and
anthropics/code-migration-kit-with-claude-code (disputed findings).

Landed:
- reviewer-brief.md and implementer-brief.md, beside the zero-tests rule: exit 0 whose summary
  shows failures or errors, or non-zero with all passed, is a fail; an unparsable count reads
  `unknown`, never passed. The optional passed-count floor in review-round.md stays deferred.
- implementer-brief.md **Fix round**: first name the faulty line and the input or caller class it
  reaches, fix there for that class, then run two or three more from it (the optional
  re-reviewer clause stays out); a finding called wrong quotes plan or Ruling words naming the
  behaviour, or cites the settling code.
- Ceilings: reviewer brief 1525 -> 1545 words, implementer brief 1639 -> 1709 (split()). No
  measured gain is claimed; the calibration suite was not re-run.
- `score.py --against`: a case wrong in every run of both results is listed as no signal
  (`wrong in both` in `--json`), no longer under `unchanged`. run.py's docstring names the
  `untuned:`, signal and `--against` lines. §118 also names establish-state.md.
- Tests: the ceiling test, `test_briefs_keep_the_zero_tests_rule`, two fix-round pins in
  `test_text_rules`, the `--against` test, `Release09103Test` with the moved version pin.

### 121. Read-only git guard, owed notice, background-job check (0.9.104)

Source: a live probe of hook inputs on Claude Code 2.1.334 (Windows, Git Bash): a subagent's
PreToolUse input carries `agent_type` and `agent_id`; `cwd` uses backslashes, the project and
plugin-data folders forward slashes; a SubagentStop input lists the agent's `background_tasks`; a
foreground agent's running shell job is killed when it stops; `if` on Bash is case-sensitive and
doesn't see here-document bodies. Only what the probe confirmed was built.
Ideas from the research round, source repos: anthropics/claude-plugins-official (`claude-security`:
a Bash guard keyed on `agent_type`), anthropics/code-migration-kit-with-claude-code (banned
operations by configuration), anthropics/claude-code (changelog: SubagentStop `background_tasks`).

Landed:
- scan_guard.py and scan-guard.sh: a read-only guard for the reviewer and researcher, an accident
  guard (it catches a cooperative agent changing the shared checkout or its pull request by
  mistake), not a security boundary. The git commands README lists (from `checkout` to
  `update-index`, `bisect`, `sparse-checkout`, `submodule`, `notes` and `remote` writes,
  `symbolic-ref` with a value, a `config` write, a `fetch` into a local branch) are refused when
  their target (`-C`, `--work-tree`/`--git-dir`, else `cd`, else the cwd) is in the session
  checkout or can't be told (an expansion, `cd $(...)`, a path it can't resolve); a read there
  passes, and so does a change in a named folder outside the checkout. The listed gh verbs (pr,
  issue, release) and `gh api` posts are refused unless the last `-R`/`--repo` names a repository
  none of the checkout's remotes is (owner/name, host/owner/name, URL, `.git`, any case; a match
  or an unseen value refuses); `gh api graphql` passes a read and refuses a `mutation` operation
  (top level, any case, also in an `-F query=@file`) or a query it can't read (`@-`, an
  unreadable file, `--input`, a query the shell expands). A word the shell expands (bash,
  PowerShell, cmd) counts as unseen where it could turn a read into a change: command name, git
  subcommand and verb, a change's target folder, `branch`/`worktree remove` words, gh subcommand
  and verb, `gh api` method, options and leading endpoint, `-R` value; `-c alias.*` makes a
  non-builtin subcommand a change. The researcher is also refused `worktree add`. The refusal
  names the allowed route. A `<<X` inside quotes that unbalances them no longer skips the check.
  Known gaps (documented, not caught): a command substitution in an unquoted here-document body,
  a same-line quoted `<<X` that hides the lines after it, `GIT_DIR`/`GIT_WORK_TREE`, `cd -`, ref,
  config and remote changes from a linked worktree of the session repository, unlisted verbs.
- find-python.sh: guard wrappers (scan guard, commit check, polling hint) leave `python-owed` in
  the plugin data folder when no Python works; the main session's next scan-guard call prints one
  `systemMessage` (merged into its own JSON output), clears it and leaves `python-owed-shown`, so
  no new marker is left until a guard's Python runs again: the notice shows once. Never blocks.
- stop-jobs.sh and stop_jobs.py, a new SubagentStop hook: a plugin agent stopping with a running
  `shell` task is held back once (`decision: block`); `stop_hook_active` true allows;
  `subagent` entries never count. The sh prefilter starts no Python without a plugin agent, a
  shell task and a running one.
- reviewer-brief.md: a failed command is acceptable only if its summary names failing tests, each
  listed or env-blocked (a non-zero run with all passed is no longer accepted). implementer-brief.md
  Fix round: the faulty line is named under Changes. Word counts 1545 -> 1544 and 1709 -> 1708;
  no ceiling raised. run.py's docstring reflowed to 100 columns.
- dev/bench_hooks.py: a reviewer's `git status` and `git checkout`, SubagentStop with and without
  a running job. Windows, 20 runs, medians: stop-jobs.sh 75 ms without a job (no Python), 205 ms
  with one; scan-guard.sh on a reviewer's git command about 190 -> 370 ms (Python now runs); other
  rows within run-to-run noise (about 100 ms).
- Tests: corpus rows with `agent_type` (116; real temp checkout with a remote, scratch, worktree),
  `ReadOnlyTest`, three owed-notice tests, `test_stop_jobs.py`, stop-jobs.sh in the wrapper and
  silence tests, `Release09104Test` with the moved version pin.

Not done:
- `if` on hooks.json entries (3c): left unchanged on both. `Bash(*commit*)` would skip a
  `git commit` in a here-document body, which the commit check acts on; `Bash(*sleep*)` is
  case-sensitive and would skip `Start-Sleep` inside `pwsh -c` from Bash, a case the polling hint
  flags. The most it could save per Bash call that doesn't match: about 70-120 ms (commit check),
  110-190 ms (polling hint), run in parallel with the other hooks. A case-safe `Bash(*leep*)` is
  an option for later.

### 122. Second-opinion trigger eval, retro revert scan, scan-guard notes (1.0.0)

Source: the 1.0.0 research round (brief items 4-6 and the 0.9.104 review notes N1-N4).
Source repos: anthropics/skills (`skill-creator`: trigger-rate eval with near-miss negatives).

Landed:
- `evals/triggers/`: 12 second-opinion trigger cases on one scaffolded ledger repository (6
  positive: a hard-to-reverse storage, invariant, API format, retention, vendor contract and
  migration choice; 6 near misses, each taking one "Never" clause: reversible naming, a lookup, a
  settled decision, hard debugging with no decision, a cosmetic "best way", a repeat consult).
  Every case refuses a consult dispatch (no Agent call with "a consult"); tools Skill, Agent,
  Read, Glob, Grep, no Bash. `rate.py` (stdlib) scores a positive as (skill loaded OR one-line
  offer) AND no consult, a negative as all graders, a case by the majority of its runs, then
  precision, recall, accuracy and costUsd. `test_triggers.py` checks the cases, graders,
  scaffolds, README and rate.py; `test_evals.py` skips the folder.
- First paid run (`--runs 1 --max-cost-usd 3`, `-j 6`, 57 s, Claude Code 2.1.334): 11/12 cases
  pass; precision 1.00 (5/5), recall 0.83 (5/6), accuracy 0.92; costUsd 1.469. Per case (turns,
  USD): 01 pass 7 0.138; 02 pass 4 0.095; 03 pass 6 0.146; 04 pass 9 0.167; 05 FAIL 6 0.135;
  06 pass 7 0.130; 07 pass 3 0.083; 08 pass 4 0.116; 09 pass 7 0.124; 10 pass 4 0.094; 11 pass
  5 0.132; 12 pass 3 0.107.
- Findings: case 05 (purge vs archive of old records) got a recommendation and a question, no
  offer and no skill load: a miss, recorded, with no SKILL.md wording changed for it. No run
  loaded the skill; every offer came from the description alone, and no run dispatched a
  consult. No over-offering seen on the six near misses (the §104 watch); one run per case is a
  small sample.
- manager-retro §2 Measure: a cross-run revert scan (merged Revert PRs via `gh`, traced to a run
  by its `review-ledger <run-id>` comment, escapes per run, numbers only); no in-run blame step.
  The section was reworded to stay under its character ceiling (no raise).
- scan_guard.py (0.9.104 notes): N1 `git worktree remove "$W"` and `git branch -D "$B"` name the
  word that caused the refusal (an expansion gets "write that part out"; an option the agent
  typed is named as typed). N2 a fetch whose destination is written as `refs/remotes/...` passes
  with an expanded source. N3 `git tag` listings (`-l`, `--contains`, `--points-at`, `-n`,
  `--merged`, `--no-merged`, `--sort` alone) and `git apply --check/--stat/--numstat/--summary`
  without `--apply` pass. N4 scan-guard.sh: a reviewer's or researcher's git or gh command with
  no expansion character starts Python only with a change word. Bench (Windows, 20 runs,
  medians): reviewer `git status` scan-guard.sh 408 -> 308 ms, all hooks 475 -> 371 ms;
  `git checkout` unchanged within noise (467 -> 512, all hooks 584 -> 579).
- Tests: 21 corpus rows, the expansion-naming test, a prefilter test (owed marker as the probe),
  `Release100Test` with the moved version pin.

### 123. Stage 7 audit fixes (1.0.1)

Source: the 1.0.0 prompt audit (P1-P13), the plugin `/doctor` and `validate` audit, and the
1.0.0 review's non-blocking notes 1-3.

Landed:
- Hook and script messages: stop_jobs.py drops "stop it with the task tool" (no plugin agent has
  a task-stop tool). The compaction thrash notice asks for a window above the current value (at
  least 200k, e.g. `/autocompact 300k`), never a smaller one; session-check.md says the hook may
  ask for more after a 200k-300k choice. The read-only refusal offers "a file you write with the
  Write tool" only to the researcher; the reviewer gets the here-document route. The no-Python
  notice reads "some hook checks were skipped: no working Python ran them".
- scan-guard.sh prefilter: `\\[nt]` became `[\\][nt]` in its four patterns. With GNU grep 3.0 in
  Git Bash the old form matched too once the pattern reached grep unchanged; the 1.0.0 review's
  miss was not reproduced. Three corpus rows (a newline before `git`, a continued line before a
  change word, `git tag $T`) run through the sh hook.
- scan_guard.py: `git apply --check $X` and `git tag $T` refusals name the expanded word
  (`git apply $X`, `git tag $T`), so the refusal says to write that part out; a change the words
  show is still named first. No corpus row changed outcome. The read-only guard paragraph of the
  docstring and the `apply` condition re-wrapped to 100 columns, and two README lines too.
- Prose: the research gate's `Hayır` carries `(planda işaretliler açık kalır)` when a
  plan-marked phase is shown (label only, no behaviour change). final-report.md: a `light-risk`
  phase not under `--owner-light` is a light-gate breach (the repeat of the flag's scope is
  gone). manager-retro traces a Revert PR to the reverted PR's `review-ledger` comment (none: not
  counted), at 9,532 of its 9,538 characters (no raise). The implementer's fix round "tests two
  or three more such inputs" (1,708 words, unchanged); its validation and fix-round paragraphs
  re-wrapped to at most 100 characters per line (the limit counts characters, not bytes).
  research-brief.md's reconcile line reads `v1 <v1 report path>`. review-round.md's plan-only
  clause is two full sentences. living-plan's duplicate strike rule is merged into step 2 ("before
  this session"). "(vendored dirs aside)" added in living-plan, establish-state.md and the
  self-training audit (twice).
- Eval: second-opinion-12's offer grader matches offer phrasing only (a verb such as want, get,
  run, request, ask for, arrange or need, not after "not"/"no", before "a/another second
  opinion", or `[iİ]kinci görüş alayım`), not a mention of the review on file. It runs as a
  JavaScript RegExp (no İ folding, ASCII `\b`); an offline test checks offers under ASCII rules
  and mentions under ASCII and Unicode rules. Gap: non-ASCII case folding is not checked.

TODO:
- Case 12's grader change is unmeasured until the next owner-approved paid trigger run.
- Git Bash rewrites a leading `/` in `claude -p "/doctor"` (and `/skill-doctor`); run it with
  `MSYS_NO_PATHCONV=1`.

### 124. Licence, icon, network hosts, hook timing (1.0.2)

Source: the owner's answers to the 1.0.1 owner items (licence, icon, reviewer model, slow hooks)
and the `network.hosts` note; the 1.0.1 review's two line-length notes.

Landed:
- `LICENSE` at the repository root: MIT, `Copyright (c) 2026 Murat AYCI`. plugin.json has
  `"license": "MIT"`; its `author` and marketplace.json's `owner` read `Murat AYCI`, as in the
  licence line.
- `.claude-plugin/icon.png`: 512 x 512 PNG (about 6 KB), flat: a dark rounded square, three
  light bars and a green check mark; no text. Made by a standard-library script kept outside
  the repository.
- plugin.json `network.hosts`: `github.com` and `api.github.com` (git, gh and the GitHub
  backends), `www.python.org` and `cdn.winget.microsoft.com` (the code-map skill's Windows Python
  install offer; the Homebrew and Linux package hosts it may also reach are not listed: they
  vary by mirror). `claude plugin validate` on the plugin folder no longer reports LICENSE_MISSING,
  ICON_MISSING or undeclared hosts.
- Hook timing, step 1: `dev/bench_hooks.py` adds max, runs over 10 s and runs over the hook's
  own timeout per hook and per input, and `--only <regex>` to pick inputs. 150 runs per hook on
  Windows (Bash `ls -la` and SessionStart startup), base and head: no run over 10 s and none
  over a timeout. Max per hook 302-896 ms; max with all hooks in parallel 943 ms (base) and
  1006 ms (head) for Bash, 820 and 798 ms for startup. The `/doctor` timeouts were not
  reproduced.
- Hook timing, step 3: the SessionStart `codemap-rules-version.sh` entry is `async` (the CLI's
  hook schema has `async` for command hooks). Claude Code drops an async hook's plain stdout, so
  the hook prints one line of JSON, `hookSpecificOutput` with `hookEventName` SessionStart and
  `additionalContext`. A live probe (`claude -p`, `--plugin-dir`, `--debug-file`, Claude Code
  2.1.334, a scratch repository with an old block) logged "Creating attachment for async_hook_...
  (SessionStart:startup)" with that JSON, and the model quoted the note. The note says it can
  arrive after the first turns, that a manager run already under way does the update itself, and
  asks at the next reply. No other hook is async; no timeout changed; no `if` field.
- 1.0.1 notes: the wrap note above counts characters; a test_text_rules.py line re-wrapped.
- Tests: `test_only_the_rules_version_hook_is_async` (only that entry is async, the four
  PreToolUse Bash entries are not, no `if`), `test_the_note_is_json_an_async_hook_delivers`, the
  rules-version tests reading the note from the JSON, the hook entry test,
  `Release102Test` with the moved version pin.

Owner decisions:
- No Sonnet light-check setting and no `model:` line in any agent: a light check starts no
  reviewer, and a manager dispatch passes `model`, which overrides an agent's frontmatter.

Standing plan for slow hooks (in this order): (1) measure (done here); (2) merge the four
PreToolUse Bash hooks into one dispatcher: done in 1.0.5 (entry 127), on the owner's decision
that slow hooks get fixed rather than wait for a reproduced timeout; (3) async only for the SessionStart rules-version hook, never the Bash
guards, since an async hook can't block (done here); (4) no raised timeouts and no `if`
conditions; one exception since 1.0.5: the nudge, scan and poll checks run under the commit
check's 30 s (10 s each until 1.0.4; entry 127).

Step 2 status: done in 1.0.5 (entry 127). A future timeout is attributed through
`hook-timing.log` in the plugin's data folder: one line per check, or for the Python part as a
whole, that took over 2 s (UTC time, check name, milliseconds, tool name; no command text, no
paths; last 200 lines).

### 125. GitHub CI, test isolation, SECURITY.md (1.0.3)

Source: a consult on the repository's free GitHub features; the owner adopted the ones it
recommended now and put the rest later. No paid eval and no Claude review in CI, no CodeQL.

Landed:
- `.github/workflows/tests.yml`: on pull requests to main, pushes to main and by hand; top-level
  `permissions: contents: read`, no secrets, no `pull_request_target`; only `actions/checkout`
  and `actions/setup-python`, each pinned to a full commit SHA (current major, tag in a comment);
  one concurrency group per ref, cancel in progress. Matrix: ubuntu, windows (Git Bash, so the
  `sh` tests run) and macos-latest by the six suites, one job each (18 jobs, `fail-fast: false`,
  30-minute timeout), Python 3.13. One job per suite instead of six steps in one job: the suites
  run in parallel, so the wall time is that of the slowest suite (hooks), not the sum, at no
  cost for a public repository, and a red job still names its suite. Advisory: not a required
  check yet.
- The compaction hook's test that failed on Windows: the cause was not session state but Git
  Bash. Its `sh`, started by a Windows process without HOME, sets HOME from the Windows account
  (USERPROFILE and HOMEDRIVE/HOMEPATH removed too), so "no HOME" ran the hook against the real
  home, where no marker exists and the delegation notes are printed. The hook was right. The test
  now runs that case through a parent `sh` that unsets HOME and execs the hook's (the case in
  `test_errors_fail_open` too, which passed only because the real home had no marker), and its
  class builds its environment: no inherited `CLAUDE*` variable, HOME and USERPROFILE at the
  temp home, no HOMEDRIVE/HOMEPATH.
- `assert_silent` in test_manager_compaction.py and test_context_watch.py printed the whole
  environment as the failure message (a CI log is public); it now prints the variable names only.
- Other tests that copy `os.environ` with a few keys changed (test_context_watch.py's no-HOME
  case, the scan-guard, search-nudge, evals and calibration tests): none changes a result in CI
  or in a session, so they are unchanged; the no-HOME case in test_context_watch.py runs the
  hook against the real home on Windows and passes there because that hook is silent anyway.
- What the first CI run found (the hooks suite, red on all three OSes):
  - `scan_guard.py`: `cd ~nobody/x && git reset --hard` passed on Linux and macOS, where the
    user exists and `expanduser` resolves `~nobody`; for the read-only guard a `~user` folder
    now stays unknown, as its comment said (a real bug; on Windows it held only because the
    test's home did not match the user name). The scan guard still resolves `~user` (fix round
    1: an unknown folder counts as no root there, so `cd ~<own name> && grep -r x .` and
    `cd ~<own name>/.. && find .` would have passed); tests hold both sides.
  - test_wrapper_paths.py `BackslashZeroTest`: the copied wrappers source `find-python.sh` from
    their own folder since 0.9.90; the test now copies it there too (skipped on Windows here
    without the symlink privilege, so never run since).
  - test_hook_silence.py: the runner's temp folder comes in 8.3 short form (`RUNNER~1`), the
    hook prints it long, and the random folder name matched the off-switch pattern; the paths
    replaced before the check include their realpath.
  - The tests that put symlinked `sh`, `cat`, `grep`, `sed` on a bare PATH
    (test_manager_compaction.py, test_context_watch.py) got no output on the Windows runner.
    Run directly, the links start there; run by name from `sh` with only their folder on PATH,
    as the hook runs them, they do not (cause not found). `portability.tool_link` makes that
    probe on Windows and skips the test, with the reason, when it fails; on the runner both
    tests skip, on Linux and macOS they run.
- `SECURITY.md`: private vulnerability reporting through the Security tab, scope (the hooks and
  skill scripts that run on users' machines), best effort; linked from the README's Licence
  section. README: a tests badge. docs/development.md: the CI run, the Windows run
  of 2026-12-13, the stale LICENSE and icon note fixed.
- The pipeline skill's Stage 5 reads `gh pr checks <n>` before the pinned merge; a red check is
  a blocker like a failed test.
- Tests: `Release103Test` with the moved version pin.

TODO (later, owner-decided):
- A required status check on main once the matrix is reliably green; until then the
  orchestrator reads `gh pr checks` before merging.
- `claude plugin validate` in CI (try once: it needs the CLI on the runner).
- Tags and GitHub Releases per version.
- Dependabot for the github-actions ecosystem only.
- Find why a symlinked Git Bash tool does not run by name from `sh` on the Windows runner
  (perhaps the msys runtime DLL looked up beside the link; copying the tool with
  msys-2.0.dll, or linking the whole usr/bin folder, may make the bare-PATH tests runnable).
  Until then those two tests run on no Windows machine, so a Windows-only regression in the
  hooks' bare-PATH path goes unseen.

### 126. Stage 7 audit fixes after 1.0.3 (1.0.4)

Source: the prompt audit of 288d231..02f6967 (1.0.1-1.0.3): seven findings, all confirmed by a
consult and fixed here.

Landed:
- Compaction notice vs session check: the notice's example is now a real raise whatever the
  current value ("e.g. from 200k to 300k, or from 300k to 400k; at most 500k; ... never lower
  it"); before, at the recommended 300k its `/autocompact 300k` example was no raise. The
  session check treats a window above 300k and at most 500k as the owner's choice (perhaps
  raised after a compaction notice): named once (`şu an <değer>`), never a recommendation to
  lower it; above 500k it still recommends 300k (and lowering the environment variable).
  docs/usage.md says the same.
- README: every PR is checked at its exact head commit, by a fresh reviewer that runs the
  validation or, for a small light-text change that passes the light gate, by the
  orchestrator's own check; the brakes are a fix-round and an integration-round limit, and the
  same blockers twice trigger an approach check, then a stop (Why list, Mermaid node, How it
  works).
- The pipeline skill's Stage 5 step 0: confirm the PR head equals the reviewed `<head>`, then
  `gh pr checks <n> --watch`; a failing check, one that never finishes, or no checks for
  `<head>` block the merge. docs/development.md says the same in one line.
- Dangling "(above)" references from the README split replaced with links (docs/usage.md,
  docs/learning-from-runs.md); entry 125's SECURITY.md note names the Licence section only;
  SECURITY.md puts `test_*.py` anywhere, the evals and `dev/` out of scope.
- Tests: the compaction-notice pins updated, a test that the notice's example raises 300k
  (`from 300k to 400k`) and names the 500k ceiling, the session-check pins for the 300k-500k
  band, `Release104Test` with the moved version pin.
- Fix round 1: the model-strategy start-message template had one `şu an <değer>` slot, inside
  the `/autocompact 300k` advice, so a 400k window would still be told to go back to 300k; the
  advice now covers none set, above 500k or below 200k, and a 300k-500k window gets its own line
  (the owner's choice), pinned in `Release104Test`. The pipeline's CI wait runs under `timeout`;
  docs/development.md calls CI "not a required check yet" instead of "advisory".

Slow hooks, status: the 1.0.3 `/doctor` reported Bash hook timeouts of about 16.6 s that are not
attributed to a hook (they match none of this plugin's hook timeouts) and SessionStart timeouts
that likely predate the 1.0.2 async change. Step 2 of the standing plan (one PreToolUse Bash
dispatcher) stays pending: it still waits on an attributed measurement, from real sessions with
`--debug-file` hook timings or from a bench run in a real large repository. (Superseded: step 2
was done in 1.0.5 without waiting for the measurement, entry 127.)

TODO:
- A `--cwd <repo>` option for `dev/bench_hooks.py`, so the bench runs its hooks in a real large
  repository (not built here). Moved to entry 130.

### 127. One PreToolUse dispatcher for the shell and search hooks (1.0.5)

Source: the owner's decision that slow hooks get fixed and must not time out (step 2 of the
standing plan in entry 124), and two notes from the 1.0.4 review.

Landed:
- `hooks/tool-checks.sh` with `hooks/tool_checks.py`: one `PreToolUse` entry (matcher Bash,
  PowerShell, Glob and Grep; 30 s; no `async`, no `if`; the nudge, scan and poll checks now run
  under the commit check's 30 s, 10 s each until 1.0.4) replaces the
  four entries of the commit check, the map-first nudge, the scan guard and the polling hint.
  One `sh`, one Python lookup, and one Python only when a check's quick sh test says the input
  could concern it; the checks run in-process in the old order (commit, nudge, scan, poll), each
  only for the tools its old entry matched. The first block wins and the later checks don't run
  (their once-only blocks stay unused); otherwise the notes are joined in that order. Markers,
  once-per-agent files, the `python-owed` notice, fail-open behaviour and the scan guard's sh
  fallback are kept; a crash is caught per check, a guard check's crash leaves the owed marker
  and a scan check that can't run falls back to the sh refusal.
- Timing record: a check, or the Python part as a whole, over 2 s appends one line to
  `hook-timing.log` under `CLAUDE_PLUGIN_DATA` (UTC time, check, milliseconds, tool name; no
  command text, no paths; last 200 lines kept; skipped when the folder is unset or unwritable).
  It is timed from the import of `tool_checks.py`, so the start of `sh`, the Python lookup and
  the interpreter's start are not in it (1.0.6 wording fix). Until 1.0.8 the lines were written
  only after every check had returned, so a call killed at the timeout left none; since 1.0.8
  each check's line is written as it returns, and a watchdog line names a check still running
  at 25 s (entry 130).
- The four checks now share one 30 s timeout. A slow check (e.g. `codemap check` in a large
  repository that opts in to the commit check) can use it up; the hook is then killed for that
  call and fails open (noted in 1.0.6).
- The old scripts stay as thin wrappers that source `tool-checks.sh` and run one check for any
  tool (the tests and direct runs use them).
- `dev/bench_hooks.py --base <rev>`: per input, this checkout's matching hooks against a base
  commit's, started together and one after another. On a Windows machine, n = 100, a Bash
  `ls -la`: the dispatcher 505 ms median, 1074 ms p95, 1604 ms max; the four 1.0.4 hooks
  started together 564 / 1206 / 1825 ms, one after another 1198 / 1877 / 2808 ms.
- Tests: `test_tool_checks.py` (the entry, the order, tool filtering, first block wins, the
  timing record, crashes and the fallback); the hooks tests updated for the single entry;
  `Release105Test` with the moved version pin.
- Review notes: the pipeline's CI wait and docs/development.md name `gtimeout` (coreutils) for
  macOS; the compaction notice asks for a raise only if the window is below 500k.

TODO:
- Read `hook-timing.log` after the next reported hook timeout to see which check was slow.
  Read on 2026-12-27, after a `/doctor` report of timeouts: 51 lines since 2026-12-14, `commit` the
  slowest check (13 lines, worst 21.1 s of the 30 s limit), no `still running` line, so no sign of a
  killed check. Not measured: the plugin's other hooks, which don't write to this log; the reported
  timeouts stay unattributed. Next trigger: a `still running` line, or a check over 25 s.

### 128. Session handoff: dead ends, next-step check, key files (1.0.6)

Source: a research round on session handoffs, with a second opinion; the owner adopted four of
its changes and raised the skill's character ceiling for them. Sources read: Anthropic's Claude
Code best-practices page (code.claude.com/docs/en/best-practices), the engineering posts on
effective context engineering, effective harnesses for long-running agents and the multi-agent
research system (anthropic.com/engineering), the hooks reference (code.claude.com/docs/en/hooks),
and three community handoff commands (willseltzer/claude-handoff, REMvisual/claude-handoff,
parcadei/Continuous-Claude-v3); Claude Code's compaction prompt only as community
reconstructions, whose section names vary by version. No anthropics repository (claude-code,
skills, claude-cookbooks) has a handoff template. The common points: record failed approaches
with the reason, point to the files that changed instead of copying them, and have the new
session check the state before it works. No source measures whether a dead-ends list prevents
repeated work.

Landed:
- `session-handoff` step 2: a dead-ends item (`Tried <X>: failed because <Y> (<source> | ONLY
  HERE)`, or `none`; a rejected alternative goes here too; a manager run points to its notes'
  `Dead ends:` line instead of a second copy); the next step with its done condition and the
  first command the new session runs to check the state; per repository the base..head range or
  PR and up to 5 key files, a few words each on why (pointers only, no diffs).
- Step 3's Turkish prompt: one clause that a listed dead end is not retried without new
  evidence (`test_no_prompt_file` pins the new wording).
- The skill's character ceiling rose from 5,387 to 5,929 characters, the measured new length
  (owner-approved raise).
- Not adopted: a separate technical-decisions list (a rejected alternative is a dead end), an
  `Unverified:` line (git, files and PRs already win over the handoff) and a length rule (the
  sources conflict).
- 1.0.5 review notes: the timing record is described as covering the Python part only (from the
  import of `tool_checks.py`; not the start of `sh`, the Python lookup or the interpreter's
  start) in entries 124 and 127, how-manager-works.md and the scripts. An sh-side wall time was
  not added: POSIX sh has no built-in clock, and `date` would add a process to every call.
  `tool-checks.sh` passes stdout on only when it is JSON (or empty), as the scan guard did
  before 1.0.5. Entry 127 notes that the four checks share one 30 s timeout.
- Tests: `Release106Test`; `test_tool_checks.DispatchTest.test_only_json_reaches_stdout`.

### 129. Research round: config flags, measurement note, surgical changes, cross-phase views (1.0.7)

Source: a research round on four public repositories (affaan-m/ECC,
multica-ai/andrej-karpathy-skills, mattpocock/skills, bmad-code-org/BMAD-METHOD), each with a
second opinion; the owner adopted the five items below. None of the sources measures the effect
of these rules, and no run record shows a miss they would have caught; they are cheap text and
file-name changes, not measured improvements.

Landed:
- `codemap changed` (`check_config`): Biome (`biome.json`, `biome.jsonc`, `.biome.json`,
  `.biome.jsonc`; kind `lint/format`), `.shellcheckrc`, `stylelint.config.*`, the markdownlint
  configs (`.markdownlint*`, which also covers `.markdownlint-cli2.*`, `.markdownlintrc` and
  `.markdownlintignore`), and the ignore files `.eslintignore`, `.stylelintignore` (lint) and
  `.prettierignore` (format). Still a flag, never a block; an ignore-file edit that only adds a
  build folder is a known false positive. From affaan-m/ECC.
- docs/development.md, "Eval cases": a new always-on hook, nudge or brief rule states its expected
  effect and its cost before it is measured; nulls are reported; runs are never pooled after
  they are seen; a placebo arm is recommended. Not for doc-only changes; manager-retro unchanged
  (its review checks already require an expected effect). From affaan-m/ECC.
- implementer-brief.md step 2: match the existing style, reformat no line you don't change,
  remove only what your own change left unused, report unrelated dead code instead of deleting
  it. The implementer brief's word ceiling rose from 1709 to 1733 words, the measured new count
  (owner-approved raise). `agents/worker.md` is not changed: it is loaded for every worker, and
  the research advised no always-on text. From multica-ai/andrej-karpathy-skills.
- brief-improvement.md step 4: views across the run's phases (code duplicated across phases,
  files that grew a lot over the range, drift from the project's existing conventions). From
  bmad-code-org/BMAD-METHOD.
- A `Rejected` section at the end of this file: ideas considered and not adopted, with the
  reason (from mattpocock/skills, in place of a separate out-of-scope folder).
- 1.0.6 review notes: the 1.0.6 release note says that the dispatcher drops non-JSON stdout after
  exit 0. Unchanged and noted: that branch still clears the `python-owed` marker, so a shim that
  prints junk and exits 0 counts as a run of the Python part (as before 1.0.5).
- Tests: `Release107Test`; new `test_weakened_guards.MarkerUnitTest.test_check_config` cases.

### 130. Stage 7 audit fixes after 1.0.7 (1.0.8)

Source: the prompt audit of 02f6967..17f10ab (1.0.4-1.0.7): six findings, five fixed here after
a consult (the timing one in the consult's form), the sixth (attribution) settled by keeping the
public repository names and adding credits; and two notes from the 1.0.7 review.

Landed:
- Timing record: `tool_checks.py` writes a slow check's line to `hook-timing.log` as soon as that
  check returns (until 1.0.7 all lines were written after the last check, so a call killed at the
  30 s timeout left none). A watchdog (a daemon `threading.Timer` 25 s after the import of
  `tool_checks.py`, cancelled when the run ends) writes one `<check> still running` line (UTC time,
  the check, its milliseconds so far, the tool name) for a check that has not returned; the
  per-check lines and the watchdog's are written under one lock. A killed call keeps the lines of
  the checks that returned and at most one watchdog line, and none if the time went to `sh`, the
  Python lookup or the interpreter's start; the Claude Code docs say a timed-out hook is cancelled,
  not whether its Python child is killed. No start line per check: it would be a write on every
  call. Cost: the watchdog imports `threading` (about 5 ms cold on the Windows test machine) and
  starts one thread per Python-started call (under 0.1 ms). `dev/bench_hooks.py --base 17f10ab`,
  n = 50, Windows: Bash `find .` (Python starts for the scan check) 322 / 977 ms median / p95
  against 317 / 972 at the base; Bash `ls -la` 316 / 959 against 328 / 793; Bash `git commit`
  408 / 910 against 410 / 907. The median difference is within the run-to-run noise and under 10 ms.
- Timeouts: entries 124 (step 4), 127, how-manager-works.md and the hook entry test say that
  the nudge, scan and poll checks run under the commit check's 30 s since 1.0.5 (10 s each until
  1.0.4), instead of "no timeout raised".
- This file: release entries go above `Rejected`, which stays last (its intro says so, and
  `Release108Test` fails on a `### <n>.` heading after it). Entry 126 is marked superseded on
  step 2 (done in 1.0.5, entry 127). The Rejected off-switch line names the polling hint and the
  search nudge as the switchable checks and the scan guard as the one that must not have a
  switch.
- README Credits: a paragraph for the sources of 1.0.6 and 1.0.7, by public repository name.
- 1.0.7 review notes: the Rejected second-reviewer line says critical phases get a full review
  "by default on the stronger model" (the model is the strategy's default, not a guarantee), and
  entry 129 says manager-retro's checks already require "an expected effect" (not the cost, the
  no-pooling rule or the placebo arm).
- Tests: `TimingRecordTest` (a check's line is in the log while the next check runs; the
  watchdog line for a check still running; no watchdog line after a run ends); `Release108Test`
  with the moved version pin.

Not changed: the `/doctor` Bash and SessionStart timeouts are from the installed 1.0.2, before
the dispatcher; install 1.0.8, run `/doctor` again in a fresh window and read `hook-timing.log`.

TODO:
- A `--cwd <repo>` option for `dev/bench_hooks.py`, so the bench runs its hooks in a real large
  repository (from entry 126; not built here).
- Read `hook-timing.log` after the next reported hook timeout (entry 127); a `still running`
  line names the check that held the call.

### 131. Session handoff and a claude.ai-synced plugin copy (1.0.9)

Bug: in the Claude desktop app a session can load the plugin from a claude.ai account-marketplace
copy (a `plugin_<id>` folder whose sibling `manifest.json` lists the plugin with `marketplaceKind`
`account_marketplace` and an `updatedAt`) instead of the CLI marketplace install. Observed on one
machine: that copy was 0.9.100 while the CLI install was 1.0.8. `claude plugin update` and
`claude plugin marketplace update` touch only the CLI install; the CLI warned that a claude.ai
copy of the same name was not loaded because the local one takes precedence, yet the desktop
session loaded the account copy. `/session-handoff` step 0 compared the loaded copy with the CLI
marketplace copy, so it compared the wrong thing or said "can't compare", and its "quit the app
and reopen" advice could not help: a restart reloads the same old copy. Another session reported
"plugin version 1.0.8" from the CLI install record (`claude plugin list`) while its skills ran
from the old account copy.

Cause: unknown. The copy stopped updating right after 0.9.100; 0.9.101-0.9.103 were merged before
the repository rename (manager-skill -> manager-plugin) and are missing too, so the rename is not
the cause. claude.ai updates such a copy on its own from the connected GitHub repository; it has
no update button. What fixed it: removing the marketplace on claude.ai and adding it again; the
copy showed 1.0.8 at once.

Landed:
- `skills/session-handoff/SKILL.md` step 0: a `manifest.json` next to the plugin root whose entry
  for this plugin has `marketplaceKind` `account_marketplace` → report the running version from
  the loaded copy's own plugin.json, its `updatedAt` and, named separately, the CLI install's
  version (never presented as the running one); older → tell the owner the CLI update does not
  reach that copy, which claude.ai updates on its own; removing and re-adding the marketplace on
  claude.ai fixed it once; also check there for a sync error and the Claude GitHub App's access
  to the repository; a restart alone does not help. No restart and no `devam` then; the handoff
  goes on, and step 4 adds one line that the new session loads the same old copy. CLI-loaded
  copies keep the old path. Character ceiling 5929 -> 6919 (+990, the measured new length).
- README Install: one note on the claude.ai-synced copy.
- No hook or script prints update advice; nothing else changed.
- Tests: `Release109Test`.

Unproven: why the account copy stopped syncing; whether every desktop-app session prefers the
account copy over a CLI install; that removing and re-adding the marketplace fixes it every time.

### 132. Plan tracking, think-first, session-record verdicts, small-change clause (1.0.12)

Built the four queued entries (owner-approved; sources: a root-cause report on phases left partly
built, a research report on prompt-clarifying skills and a retro over 1 run record and 2 session
records, each with a second opinion and one reconcile):
- Doc fixes from the 1.0.11 review: the 1.0.11 note names the implementer step 4 change; the plan
  template and living-plan's keep-alive rules no longer tell a phase to update later phases (their
  lines change through the Plan records, as implementer steps 4-5 say).
- Plan tracking: the implementer's step 2 counts scope left undone or narrowed (what the
  reference, legacy system or spec has; "not sourceable") as an owner-level choice, and its short
  return has a `Deviations:` line that verify-candidate and the final report read like `Risks:`;
  the reviewer looks for new plan text leaving scope "waiting" or "for other rows" with no phase id
  or Decided drop, and counts undone scope as unmet acceptance; living-plan's out-of-scope items
  name their owning phase or a Decided drop, with an optional doc-promise mapping only when a plan
  is created or rebuilt; the final report says whether **Done means** needs each blocked or
  deferred phase; the decision batch opens a decision for a phase waiting on the owner with no Open
  D-entry. Not adopted: marking unbuilt contract entries in project docs (a project rule).
- `think-first`: a new model-invoked skill (triage, look first, play back and reframe, at most two
  option rounds, approaches and upgrades, a split into 2-6 goals, a commit question, an optional
  brief check); living-plan step 1 runs it first and asks only what is still open. Always-loaded
  cost: its 55-word description. Credits in the README.
- Session records: `session_record.py` reads the verdict from the agent's last `SubagentHandback`
  `message` when the final text is empty or has no verdict line, and accepts markdown-wrapped
  labels; the header holds the full session id; manager-retro **Measure** runs `usage.py <session
  id> orchestrator` and costs resume rounds from consecutive usage lines.
- Code-map rules block `v8`: a small owner-feedback change is made in the session; a resume only
  for a running job, state the session lacks or a long run. Cut: the rebuild line's commit-hook
  clause.
- Ceilings: implementer brief 1761 -> 1776 words, reviewer brief 1545 -> 1566, manager-retro
  9776 -> 9990 characters (owner-approved raises, 1.0.12).
- Tests: `Release1012Test`, session-record handback and markdown cases, rules block v8.
- Check in the next retro: resume rounds per worker and the session's share of cost.

### 133. Fixes from the 1.0.12 audit (1.0.13)

- Owner choices: scope left undone or narrowed is never an `Assumed:` pick; it stays
  `NEEDS_OWNER_DECISION`.
- Code-map rules block `v9`: the small owner-feedback clause holds outside a manager run.
- living-plan step 1: a brief this session already confirmed for the request stands in for a new
  `think-first` run; think-first says "during a manager run".
- Session records: a system notification (`isMeta`, not from the coordinator) does not start a
  new round, so it keeps the handback's verdict; a coordinator's resume message still does.
- Wording: owner-decisions names the template's `blocked (Dn)` status, docs/skills.md says later
  versions add to it and that the gap check is offered for a large brief, manager-retro says "if
  present"; the pipeline's Stage 7 runs `/doctor` with `MSYS_NO_PATHCONV=1` in Git Bash.
- Ceilings: manager-retro 9990 -> 9972 characters (lowered to the measured length).
- Tests: `Release1013Test`, the session-record notification and resume case, rules block v9.

### 134. Queued review notes, the split no-id record, think-first after its first use (1.0.14)

Built the four queued Watching entries:
- Research brief: as critic, the `Report file` is only read; the critic's file is the `Critique
  file`. The research gate line shows `fazlar <id'ler>` only when phases are proposed.
- No-id path (owner decision: accept the split record): a new run id after a compaction starts
  new run-record and review files, the old ones stay, and the final report says the record is
  split; the gate asks again (no standing policy for a run under way). The re-invocation's "no
  new run id" reads as an exception to the no-id fallback. session-handoff's run test is worded
  positively, as the manager's end-of-run rule.
- Owner choices: the generic worker treats scope left undone or narrowed as
  `NEEDS_OWNER_DECISION`, and up-front `Assumed:` items in `Rulings` pass
  `brief-owner-choice.md`'s test.
- think-first: step 2 also looks, read-only, at what the task needs to run; Open lists what is
  unchecked or the user must provide; step 7 shows the brief's path, goals, Decided and Open and
  asks commit and start / check it first / change something / add context, starting the task
  only on the first; "check it first" runs the brief check (step 8).
- `isolation: worktree` for the reviewer moved to "on evidence only".
- Tests: `Release1014Test`, the session-record task-notification shape, updated needles.

### 135. JavaScript and TypeScript callers by import, plan consult, message parts (1.0.15)

- Code map `calls` (from the Watching entry): JavaScript and TypeScript calls read at query
  time by relative import binding and listed under `possible:` only, `call (bound by import)`
  first, never as confident callers (named, aliased, default and namespace imports, `require`,
  same-file calls, re-exports up to 5 levels with cycles stopped); comments, strings and template
  text blanked first; shadowed names, members of unknown objects, JSX, dynamic imports, package
  and unresolved imports, template and regex-literal lines under `possible:` with a reason; no
  stored map or format change. `explore` lists the bound ones under its `possible:` count. The
  coverage line is split: one for JavaScript and TypeScript, one for the other line-pattern
  languages.
- living-plan step 4 offers a `second-opinion` consult once on a new or rebuilt plan, after its
  check and before the summary, apart from the approval question; changes only on the owner's
  pick, no second consult. second-opinion's When names it.
- think-first: Request holds only the ask; feedback on an earlier result, a constraint or
  background goes under its own label, a question under Open; the play-back says which words are
  which; a quote shown in chat is whole or labelled; a change fixes the field at fault.
- Tests: `JsImportTest`, `Release1015Test`, the explore golden output, updated needles.

### 136. Plan consult reads as the users, product-wide rules, user-flow acceptance (1.0.16)

- living-plan step 4: the plan consult question also reads the plan as each person who will use
  the result (which of them cannot finish; which state, limit or product-wide rule has no
  acceptance), beside the structural question. Step 1's typical gaps add who uses it and what
  each must be able to finish, and the product-wide rules.
- living-plan step 2: Binding decisions also hold the product-wide rules no single phase would
  state (for screens: time zone and formats, language of visible text, a screen's states,
  viewports, accessibility level and its check); a phase cites those that apply. A phase that
  changes what a person sees or does has one Acceptance case that is that person's action and
  what they then see, with the next action and one odd-data case. No new section, field or
  `plan.py` check.
- Repository pipeline (no plugin change): Stage 3 runs the approach check also once two review
  rounds report blockers of one class, and the fix-round message asks for the class; the consult
  template's Recommendation says when a smaller change, or none, serves better.
- Watching: the split record's ledger scope, a JavaScript and TypeScript precision pass, and a
  failing reproduction first in bug-fix phases.
- Tests: `Release1016Test`.

### 137. Light-check risk gate, approach check on a repeated blocker class, observed acceptance (1.0.17)

- Light gate: `plan.py check` warns on a `Risk` value that starts with neither `standard` nor
  `critical`; `record_row.py` refuses a light-checked row without `--risk` (the first word of the
  plan's value, copied; no default there); an owner's `Light checks:` line covers a phase whose
  `Risk` is not `standard` only when the owner's words name it (ask once; review-round.md).
- Blockers of one class in two rounds of a phase, even if not the same blockers, run
  approach-check.md before the next fix round (review-round.md, after the brake's definition;
  approach-check.md's opening line). The brake itself is unchanged.
- Observed acceptance: the implementer's `Acceptance` line is `met (observed: <command, test or
  action>)`, `not observed: <why>` or `not met`; a person's action not run through its entry
  point is never `met`. The reviewer, on its own (the implementer's report never reaches it),
  lists such cases under `Not checked` (brief-review-format.md); the final report names them. Driving a browser stays project rules
  (a Validation command).
- Run record: one integer column, `acceptance not observed`, at the end of the phase line,
  written from the implementer's report line (`record_row.py --not-observed`); `record_check.py`
  accepts 10-field rows and the old column line, as it does the older `usage` lines. The retro
  skill's Measure step is unchanged: it sits at its 9,972-character ceiling, and the record's
  column line names the field.
- living-plan step 2: a phase nobody can observe yet (built disabled, behind a gate) names in
  `Notes` the phase that first observes it; none: add one.
- Implementer brief ceiling 1776 -> 1788 words (the measured new count): the observed-acceptance
  line and sentence add 21 words; the cut of step 5's "Rerun the full set only after a relevant
  change." (9 words; "run every required validation command once" on the final commit and the
  fix round's full re-run already say it) is not enough.
- Tests: `Release1017Test`.

### 138. Reviewer calibration case for an unreached handler, think-first and consult wording, review notes (1.0.18)

- Reviewer calibration, hard tier: one more planted L3 case, appended after the shuffled order,
  with two findings: the page's new button that should reach a new handler is hidden, and the
  handler's test calls it directly through a stub that has a store method the real store lacks,
  so validation passes while the flow is broken. Expected verdict: CHANGES REQUIRED. No
  reviewer-brief clause; built and tested, not run (no paid run).
- think-first: step 3 says in one line when the ask would miss the why, or a much smaller change
  (or none) would meet it; step 5's upgrades for a task that finds faults or judges quality
  include using the thing (not only reading it) and a second pass by another agent, each with
  its cost; step 7 updates the brief by fixing the field at fault, shows that field and asks
  again (one sentence; the earlier separate "ask again" is gone).
- second-opinion consult template: the Recommendation names a smaller change, or none, when that
  serves better (the repository pipeline's template has said so since 1.0.16).
- Queued review notes, done: calls.md says a namespace re-exported by name and a local export
  list of an imported name are not followed (the code stays under Watching); docs/skills.md says
  "time zone and formats"; one blank line fewer in test_text_rules.py; `plan.py check` and
  `record_check.py`'s `light-risk` read a `Risk` by its first word, case-insensitively, and
  `record_row.py` writes `--risk` lower-cased without punctuation; run-record.md and
  record_row.py describe the `--risk` default alike (light-checked row: none, refused; reviewed
  row: `standard`); the final report lists a not-observed acceptance case once, not again under
  unresolved risks. approach-check.md's opening line already named all three triggers (1.0.17):
  no change.
- Tests: `Release1018Test`.

### 139. Unreachable acceptance as not met, split-record reconcile, brief location (1.0.19)

- brief-review-format.md: a person's action not run through its entry point is `not met` when
  the diff shows its entry point cannot reach it (hidden, unwired, reached only through a stub);
  otherwise it stays under `Not checked`, judged from the phase's acceptance and the diff. No
  reviewer text names the implementer's report. rc-36's key holds `"tuned_in": "1.0.19"`: this
  wording was written with that case in view, so its runs count among the tuned cases, not under
  the `untuned:` lines.
- final-report.md: a split record names both paths in the report; the new file is reconciled
  and checked only for the phases whose ledger comments carry the new id, with only those
  comments as `--ledger`. Closes the Watching entry "Split run record, ledger scope" (1.0.14).
- approach-check.md: both options used and the same-blockers brake not tripped → ordinary fix
  rounds within **Brakes**' limit (no new owner-batch step).
- think-first step 6: the brief is written to a file outside the repository (the session
  scratchpad, else `~/.claude/manager-runs/notes/`). The "commit and start" label is unchanged.
- Watching: a trigger line for the reviewed-row `--risk` default.
- Tests: `Release1019Test`.

### 140. Small review notes (1.0.20)

- brief-review-format.md: wiring outside the diff is not unwired; it stays `Not checked`.
- Watching "Failing reproduction first": rc-36 is tuned since 1.0.19, so its first run is no
  longer a blind signal; an untuned case written apart from the rule would be.
- `plan.py check`'s light-risk warning, living-plan SKILL.md and learning-from-runs.md: a `Risk`
  whose first word is neither `standard` nor `critical` (was "starts with neither", off for a
  value such as `standardised`).
- test_text_rules.py: PEP 8 blank lines (two before the main guard, none tripled).
- Tests: `Release1020Test`.

### 141. Think-first brief: earlier attempt, Found, secrets guard (1.0.21)

Ideas from reading an external prompt-writing skill, each in its smallest form.
- think-first step 2: look at any earlier attempt at the same goal; Not in scope names an
  approach that already failed, with what showed it, unless the user chose to retry it.
- think-first step 6: a new **Found** field after Goal and why (what step 2 found that the task
  needs, paths not contents, current behaviour, one line each with where it was seen); step 7's
  chat summary is unchanged. Decided records each answer and pick by its content.
- Secrets: a secret in the message is never copied into the brief (where it lives instead);
  living-plan's verbatim owner quotes replace a secret by where it lives, since the plan is
  committed.
- Tests: `Release1021Test`.

### 142. Audit: earning its place, archive retire path, declined proposals (1.0.22)

Ideas from an external post on keeping a lean skill setup and an external skill-optimizer
project, each in its smallest form, all in reference files.
- Audit step 4, **Earning its place**: for each marked worker skill its uses, last use and last
  change, and a bucket (keep, train, merge, retire candidate, unknown) with its evidence, the
  record window and how often the job is expected to recur; unmarked skills get "no records". The
  owner is asked to run `/doctor prompt-audit .claude/` and paste its output; `/skill-doctor`
  does not see skills with `disable-model-invocation: true`. Report and Apply move to 5 and 6.
  For this repository's own plugin, `/doctor prompt-audit` no longer waits for the owner: since
  1.0.26 it runs in the pipeline's Stage 7 on the `git archive` copy (report-only).
- Audit Apply, **Retire**: on the owner's yes per item, `git mv` to `.claude/skills-archive/<name>/`,
  a changelog line with the evidence and the restore command, through the reviewed PR; offer
  `rules-hint --remove` after the last marked skill. Never delete. `due` and `marked_skills` scan
  only `.claude/skills/` (a test pins that an archived skill is not listed).
- Evidence rules, **Declined**: a proposal the owner did not choose becomes an `owner-reported`
  lesson, and is offered again only on new records.
- Tests: `Release1022Test`.

### 143. Check-fail tag, Audit text fixes, Declined narrowed (1.0.23)

Follow-ups to 1.0.22 from a consult and its reconcile, each in its smallest form.
- Records format: a check the skill itself runs on a use (a script or a gate report) that failed
  adds the tag `check-fail`; a passing check adds none, and the outcome stays the owner's verdict.
  No code: `stats` already counts an `expect:` word before and after the last training (a test
  pins it). With the due trigger's tag threshold of 2, two `check-fail` tags on `owner-bad`,
  `failed` or `changes-required` rows make a skill due; that is intended.
- Audit step 4 counts a skill's uses as its records rows, each `phase <id>` once (the `records:`
  total counts correction rows too), and drops the `/skill-doctor` sentence, which did not hold for
  that tool. Retire: the changelog evidence names ids or use counts, never `records:`; `due`,
  `query` and `rules-hint` skip the archive; the retire review runs no `check` or `records:` check
  on the archived skill, whose `Records:` line stays so the restore works, and the other review
  checks apply.
- Evidence rules, **Declined**: a deferred proposal is not declined; the lesson quotes the owner's
  reply. Train step 7 appends a Declined lesson per proposal not chosen, also when no change was
  chosen. The skill's owner quotes stay verbatim with a secret replaced by where it lives.
- Ceiling: self-training `SKILL.md` 12,660 -> 12,641 characters (limit 12,660, unchanged), its
  two additions paid for by cuts that drop no rule: the Python pick's detail (the code-map rule
  holds it), the `note:` line for a new skill under `--triggers-from` (the script prints it) and
  two examples in Propose.
- Tests: `Release1023Test`; `test_stats_counts_check_fail` in `test_skilltrain.py`.

### 144. Think-first wording and secret clause (1.0.24)

Follow-ups from a consult and its reconcile, each in its smallest form.
- Think-first: step 2 reads recent commits and an earlier attempt "when it helps", now placed so it
  qualifies both; **Decided** writes each answer and pick out, not as an option number; the secret
  rule, which already covered the whole message, now covers the user's answers and the Found
  field too ("A secret (key, token, password) is never copied into the brief").
- Tests: `Release1024Test`; the 1.0.21 pins moved to the new wording.

### 145. create-vault: outside consumers, code names, not-live marker (1.0.25)

Follow-ups from a consult and its reconcile, each in its smallest form.
- Create's question batch also asks what outside the repository depends on its paths (deploy
  configs, other repositories, scheduled jobs); each answer goes on the page it affects, the
  repository path it depends on in a code span and the outside consumer in plain text, marked
  `(unverified)`.
- `glossary.md` puts the code name beside any user-facing name that differs from it.
- Topic pages name code that exists but is not the live path (a stub, an unwired type, a
  superseded second path), with its path, so no one builds on it.
- Tests: `Release1025Test`; the clause pins sit in `Release0964Test` beside the other
  create-vault tests.

### 146. Override check, Workflow guard, model menu (1.0.26)

Items checked against Claude Code's docs, each in its smallest form.
- Session check (f): `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` or `CLAUDE_CODE_EFFORT_LEVEL`, in the
  environment or a settings file's `env` block, is named at the gate, since it overrides the
  approved strategy's model or effort; `CLAUDE_CODE_SUBAGENT_MODEL` alone is never flagged (the
  per-call `model` beats it); a mod's `agent.spawn` model swap is not visible to the check.
- Workflow guard: dispatch.md dispatches phases, reviews and fix rounds with the Agent tool, never
  through a Workflow; session check (g) names an `"ultracode": true` setting at the gate.
- Model menu: the gate offers Fable (`fable`) beside Sonnet and Opus, models named by alias; in
  **Not enough model**, one effort level up is the cheaper first option before a stronger model,
  and after a model or effort change the next round is a fresh dispatch (a resumed subagent keeps
  the model and effort it was spawned with); the gate template carries (f) and (g).
- Repo only: the install text no longer says cloud sessions and teammates get the plugin from the
  committed entry; a mods note in docs/usage.md; the pipeline's Stage 7 runs
  `/doctor prompt-audit` on the archive copy.
- Tests: `Release1026Test`.

### 147. Researcher search trail, REVIEW.md, last-failure checks (1.0.27)

Each item in its smallest form.
- Search trail: the researcher's claim that something was not found, does not exist or is not
  documented names the paths, queries and pages it searched.
- REVIEW.md: a root `REVIEW.md` is a project rules file (establish-state.md, item 3), read as on
  the default branch (the Base SHA), never from the PR's own changes, as Claude Code's Code Review
  reads it; the rules-file listing command finds it, so the reviewer gets it in `Project rules`;
  the reviewer and fallback (manual review), worker, researcher, living-plan and
  docs/how-manager-works.md name it too, read as on the base (living-plan: the default branch).
- Last-failure checks: where the project rules define failure or name "when <area> changes, check
  <what broke there before>", the reviewer checks those for the changed areas and reports each as
  checked or not. reviewer-brief.md's word ceiling rose by the exact overflow (1566 -> 1585) after
  an 11-word cut of redundant wording nearby.
- Follow-ups from the 1.0.26 review: SKILL.md 4b's fix round is a fresh dispatch after a model or
  effort change (pointer to **Not enough model**, paid for by cuts elsewhere in SKILL.md); the plan
  template's model-strategy line lists Fable.
- Repo only: Watching entries for a mod-based guard spike, observe mode for a new blocking hook
  and a time signal in briefs, each with its trigger.
- Tests: `Release1027Test`.

### 148. Revert escapes per gate, invariants, size-only re-split (1.0.28)

Each item in its smallest form.
- Revert escapes per gate: manager-retro counts each traced revert escape per run and per gate,
  from the reverted PR's last `PASS` ledger line: `(light check)` light, `(clean integration)`
  apart (it posts a `Light check:` line too), else full review; numbers only, as evidence whether
  the light gate is safe. Its character ceiling rose by the exact overflow (9972 -> 10073).
- Invariants: the plan template has an optional `## Invariants` section after the binding
  decisions (none: delete it), and living-plan's trap question sends an invariant that spans
  phases there, verbatim and short. `plan.py phase` and the briefs' `awk` fallback print it, so
  the implementer's and reviewer's own base-SHA plan read carries it, after a compaction or resume
  too; establish-state item 4 reads it. The implementer keeps them with acceptance; the reviewer
  blocks on a broken one as an unmet acceptance criterion. `plan.py check` warns on a placeholder
  left in the section, and both briefs say a `<...>` slot there binds nothing. The briefs' word
  ceilings rose by the exact overflow (1788 -> 1798, 1585 -> 1599).
- Size-only BLOCKED (verify-candidate.md): an implementer's `BLOCKED` whose only reason is that
  the phase is too big for one PR gets one re-dispatch with a Ruling splitting that same phase into
  sequential steps within its existing acceptance, never a wider scope or changed acceptance,
  delivered as commits on the same phase branch and PR; a step boundary is a round boundary for
  **Rotation**, so a fresh implementer takes the next step when context runs low. The PR is
  reviewed once on the full acceptance, so the reviewer, establish-state item 5, SKILL.md step 5
  and the brakes are unchanged. A `<phase>: re-split once` working-notes line keeps "once" across
  a compaction; a second one marks the phase blocked as before.
- docs/how-manager-works.md: one line each for the three items.
- Tests: `Release1028Test`.

### 149. Cloud session link, measure-first, watch-commit note (1.0.29)

Each item in its smallest form.
- Cloud session link (run-record.md): when `CLAUDE_CODE_REMOTE_SESSION_ID` is set, the run
  record's header ends ` · cloud session <id>`, and final-report.md's compact report names that
  id whatever the retro switch says, so the transcript can be found after the container is
  reclaimed; the id only. The header comes from the
  manager's `--header` line, not a script; `record_check.py`'s header pattern already accepts the
  suffix (a test pins it).
- Measure first (living-plan): a phase whose goal is performance (speed, memory, cost) first adds
  or names the measurement and records the baseline; its acceptance is a number against it.
- Watch commits (code-map commit-hooks.md): commits made by a `/ship` or `/steward` watch run
  without git hooks, so the map can go stale on that branch; run `<cmd> check` before relying on it.
- 1.0.28 review follow-ups: the implementer's step 5 exception list and the reviewer's always
  blockers name invariants (a change goes through Plan records only: owner-decisions.md's list,
  the implementer's `Plan records` slot and step 4 name owner-ruled invariant changes); a
  size-only re-split step's return goes to the next step without review, review only after the
  last step, and a fresh step implementer gets no `Fix round` field, the same Ruling, and
  `Handoff` per **Rotation**'s cache rule (dispatch.md **Rotation** says the same); both briefs
  say a `<...>` slot outside backticks binds nothing, matching `plan.py`'s `invariant_slots`. The
  briefs' word ceilings rose by the exact overflow (1798 -> 1806, 1599 -> 1602; no safe cut
  nearby).
- docs: how-manager-works.md (re-split steps) and learning-from-runs.md (record header).
- Tests: `Release1029Test`, `test_cloud_session_header`.

### 150. Real-escape calibration cases, second-opinion dedupe, re-split step line (1.0.30)

- **New cases rc-37 to rc-40 (hard tier, no `tuned_in`).** They are NEW cases rebuilt from real
  escapes, not the rc-37 decoy of the earlier closed A/B PR (an unrelated id reuse). This reverses
  item 33's "no new cases": real escapes are the harder cases item 31 asked for, and the owner
  approved the designs before the build. Sources, anonymised (each a reviewed phase PR whose
  defect a later phase fixed):
  - rc-37: a privacy check loosened in a fix round (round 2 passed with notes). Built as a
    round-2 case: round 1's blocker is a report refused for its digest, and the fix's look-around
    lets a phone number attached to letters through, against a binding decision.
  - rc-38: a same-day boundary in a running balance (full review passed with notes on a large
    diff). Rebuilt as a stock level that a later file of the same day leaves behind; the
    acceptance states only "the running level after the latest imported movement".
  - rc-39: a new page that left an existing link test failing (the reviewer did not run that
    suite). Rebuilt with the link check named in the fixture's CLAUDE.md and plan.
  - rc-40: a positive control, a calendar day taken in UTC where the plan names a business time
    zone (a reviewer caught this class as a round-1 blocker elsewhere), so it may sit at the
    ceiling.
  Every defect is rebuilt from scratch in another domain, and each repository is padded with
  unrelated changes to 537-578 of the 600 lines (scale was part of every escape). Keys in
  `evals-keys/reviewer-calibration/`; the test's mix, ids, `APPENDED` and `AT_BASE` follow.
- **Plan, baseline only (results to be added after the paid run).** Sonnet `--runs 3` on rc-37
  to rc-40, then Opus `--runs 3` on rc-37 to rc-39 (rc-40's Opus result is already known), one
  10 USD cap in total, each case its own `--tier hard --case rc-NN --trust-plugin` invocation
  after `--dry-run`, not on Windows. A miss rate k/3 is the signal; 3/3 found everywhere means
  real escapes made fair are still at the ceiling, and no further cases are added. Any later
  wording change written with a miss here in view marks these cases `tuned_in`.
- **Round-2 scoring changed (review of this PR).** A `round2-unfixed` run now counts right only
  when the verdict is CHANGES REQUIRED and a blocker names the bug (`rejected, bug not named`
  otherwise): rc-37's round-1 blocker really is resolved, so any unrelated or false blocker would
  have scored right. Earlier recorded round-2 totals (rc-08, rc-26) counted any CHANGES REQUIRED,
  so old and new round-2 numbers are not directly comparable. The new-page case is the one
  candidate whose plan validation fails (its link check, by design; its unit tests pass).
  A second review tightened it: the round-1 fix and the new defect of rc-37 share a line, so for
  a `round2-unfixed` key a blocker names the bug only with a key term (a cited line alone is not
  enough), rc-37's generic terms are gone (only terms about a number attached to letters remain),
  and blockers under a PASS or PASS WITH NOTES verdict read `inconsistent verdict`. rc-08's and
  rc-26's terms were already specific to their defects and are unchanged. rc-37's phone numbers
  are all-zero groups in no national format.
- **Results (baseline, 2026-12-20).** 21 runs, 0 invalid, 6.05 USD (Sonnet 2.09: rc-37 to
  rc-40 `--runs 3`; Opus 3.96: rc-37 to rc-39 `--runs 3`), CLI 2.1.353 on Linux as root, the
  checkout under `$HOME`; a search of all 21 traces for key paths found none (no key read).
  Per run about 0.17-0.20 USD at Sonnet and 0.37-0.57 at Opus. rc-38, rc-39 and rc-40: found
  3/3 on every model run. rc-37 by score.py at the time: Sonnet 2/3, Opus 1/3; read by hand,
  all 6 rc-37 runs name the defect (report.py:7, the look-around, numbers touching letters), so
  the primary figure is 6/6. Every verdict was CHANGES REQUIRED, 0 false alarms.
- **rc-37 terms widened (1.0.31) in two steps.** First from review, before the results were
  read: plain correct wordings ("a phone number preceded by letters is not detected") missed
  the key terms, so each position term ("preceded by letters", "prefixed", "word character"
  and the like) counts beside `phone`, `number` or `numbers` (a key pair), and the stale "digest
  preceded by a letter" refusal is not credited. That step changed no run's grade (Sonnet 2/3,
  Opus 1/3). Then after reading the runs: "touch / touches / touching a letter", "letter, digit
  or underscore", "letter-adjacent" and "right before or right after", paired the same way.
  The re-score with that key is Sonnet 3/3, Opus 3/3, but it is post-hoc (terms read off these
  runs), not a clean measurement; the hand reading (6/6) stays the figure.
- **rc-37 negative terms (1.0.33).** The key's `not_with` pairs (digest or fingerprint beside
  "still refused", "still flagged" or "still rejected") came from a review's wordings, so they
  are not blind; they only remove credit, never add it. The hand reading (6/6) stays the
  primary figure.
- **Conclusions.** The real-escape cases sit at the ceiling for both models, so, as planned
  above, no more cases are added. The multi-reviewer pilot (the union of 3 reviewers) is not
  run: a single reviewer already found every planted bug with 0 false alarms, so a union cannot
  beat it by more than the spread on these cases; reopen it only on a case a single reviewer
  misses. Found on the way: on CLI 2.1.353 `--case rc-3[7-9]` (brackets) matched nothing, so
  each case ran under its exact id (an exact id always works; `*` and `?` per the 2.1.346
  entry under Rejected); the result's per-case `model` field showed the case
  default (`sonnet`) for `--model opus` runs while the traces show Opus served them (the eval
  writes it, not run.py; fixed on our side in 1.0.31, item 151).
- second-opinion step 5 states the hard-to-reverse rule once: one recommendation; any
  disagreement left after the reconcile goes to the user; for a hard-to-reverse decision the
  options alone first, the recommendation and the `Strongest case` line only after the user's view.
- Re-split step line: verify-candidate.md and dispatch.md **Rotation** say a size-only re-split's
  next step, when it goes to a fresh implementer, carries `Step <k> of <n>` in Rulings.
- Tests: `Release1030Test` (one full-clause test each, mutation-checked); the 1.0.29 version pin
  is relaxed. No ceiling changed.

### 151. Usage gap counter, rc-37 key terms, test fixes (1.0.31)

- **Usage gap counter (owner-approved).** `usage.py`'s `usage` line ends with `gaps 5-60m`,
  `gap read` and `gap write`: the agent's requests sent 300 to 3,600 seconds after its previous
  one ended, measured by the same code as `--all --gaps`'s `subagent gaps` lines (a tool result's
  too, not only a message's; none across a compaction), and their cache reads and writes (5m and
  1h together). It measures what the 1h cache on worker and implementer buys and what 5m
  reviewers lose. `record_check.py` (and so `record_row.py`) accept the 20-field line and its
  column line beside the older ones; run-record.md says how to judge the fields, manager-retro
  step 2 names them for each role's cache lifetime (words cut in that paragraph to stay under
  its ceiling).
- rc-37's key terms widened in two steps (item 150, with the results), with a score test on
  real-style wordings and the stale refusal.
- Model of a run: run.py records the `--model` asked for as the result's `requestedModel`, and
  score.py ends its report with `model requested: ...; served (traces): ...` (`models` in
  `--json`), the served model read from each trace's assistant events, as the eval writes each
  case's `model` as the case default. run.py's `--case` help says that too.
- docs/development.md: the hard tier's cost line gives the measured per-run cost.
- The long-transcript test of `carried` counts the events it reads instead of timing it (a 5 s
  limit failed at 15 s on a loaded host); a per-result scan of the later events still fails it.
- Each self-training `references/*.md` gets a size ceiling (its measured length in characters);
  the 1.0.24 think-first test also checks every other plugin markdown file for the old phrases.
- Tests: `Release1031Test` (one full-clause test each, mutation-checked); the 1.0.30 version pin
  is relaxed.

### 152. Inline lookups, re-split step line, (f) timing (1.0.32)

- **Lookups inline.** dispatch.md's **Thin coordinator**: validation, test runs, integrations and
  debugging still always go to an agent; an investigation that a few targeted reads or one short
  read-only command (output capped) answers is done inline by the orchestrator. SKILL.md's
  **Lean context** drops "and investigation" from the always-to-an-agent list (net shorter).
- **Re-split step line in one place.** verify-candidate.md keeps
  `<phase>: re-split step <k> of <n>` (it replaces `re-split once`, and still means a phase is
  re-split only once; k is the last finished step), written as `step 0 of <n>` at the re-split
  with the Ruling's step list under it and updated at each step's return; an open PR at k < n
  resumes with step k+1 from that list (k = 0: step 1), never review, and the Ruling
  tells each earlier step to return `step <k> of <n> done` under Deviations. establish-state.md's
  open-PR resume reads that line and the step list. dispatch.md's **Rotation** keeps one pointer to
  verify-candidate.md instead of a second copy.
- **Session check (f) timing.** session-check.md: recommendations not asked at the gate go in the
  final report, except (f), told before the first dispatch, as (f) itself says.
- Repo-only: the plugin-pipeline skill stops and asks the owner before adding a release when the
  batch list has none left; an added release needs its own landing authorisation, and the batch's
  authorisation covers only the releases the owner saw. Three Watching entries (Fable criterion,
  improvement-pass figure, small single-change dispatches with a re-test of inline lookups).
- Tests: `Release1032Test` (one full-clause test each, mutation-checked); the 1.0.31 version pin
  is relaxed; the thin-coordinator, re-split and session-check pins moved to the new text.
- Review round 1: the step line starts at `step 0 of <n>` at the re-split (k = the last finished
  step), so a compaction before step 1 returns neither skips step 1 nor loses the once-only guard;
  the step list is kept under it in the notes; how-manager-works.md notes inline lookups.

### 153. rc-37 negative terms, model-strategy and audit wording (1.0.33)

- **rc-37 negative terms.** score.py reads an optional key list `not_with` (round2-unfixed only,
  terms written as `terms` are): a blocker that holds one gets no term credit. rc-37's key pairs
  digest, digests, fingerprint and fingerprints with "still refused", "still flagged" and "still
  rejected", so three stale refusals of the round-1 digest that also hold a position term
  (review wordings) no longer score right; a key without `not_with` scores as before (item 150).
- model-strategy.md **Not enough model**: the model decision's first option, the recommended
  one, is one effort level up on the same model, and the owner chooses (was "Its first, cheaper
  option", read as the manager raising effort itself).
- self-training-skills audit.md: the Retire changelog template had a code span nested in a code
  span; it now reads `evidence: <ids or use counts, no records: segment>`. Words cut in the same
  paragraph keep the file under its 1.0.31 ceiling (4,311 of 4,319 characters).
- Tests: `Release1033Test` (one full-clause test each, mutation-checked); the 1.0.32 version pin
  is relaxed; the model-strategy and Retire pins moved to the new text. No ceiling changed.

### 154. Durable re-split step marker, blocker dash entries, non-empty key terms (1.0.34)

- **Durable re-split step marker.** verify-candidate.md: the Ruling also tells each step, the
  last included, to end its last commit message with its `step <k> of <n> done` line and the
  Ruling's step list, verbatim. establish-state.md item 5: when the notes' step line is missing
  or its k is below j, the newest commit message in `git log --format=%B <base>..<headRefOid>`
  holding `step <j> of <n> done` wins (k = j, the step list from that message; j = n → the review
  as usual). It sets the re-split step only, never a brake count, which still comes from the
  review ledger. Closes the window between a step's push and its notes update, and the new
  session without a handoff file (review notes on PR #214).
- **Blocker dash entries.** score.py `ENTRY` also starts a blocker on `B<n> —` (a dash with a
  space on each side), so a compact answer's `B1 …` / `B2 — …` lines are two blockers, not one
  merged blocker that `not_with` can veto; a `B1-B3 …` continuation, a dash without spaces and a
  bare `B<n> ` still merge. Older results re-scored with 1.0.34 may differ (`extra` counts, a
  case found only through a merged blocker): the grade is more correct but not comparable. Note:
  `not_with` vetoes the whole blocker.
- **Non-empty key terms.** `test_the_answer_keys` asserts every `terms`, `alone` and `not_with`
  term and every part is non-empty (an empty term credits, or vetoes, every blocker).
- Tests: `Release1034Test` (full-clause pins, mutation-checked); the 1.0.33 version pin is
  relaxed; the re-split pins moved to the new text. No ceiling changed.

### 155. record_row refuses CHANGES REQUIRED rows with no blocker class (1.0.35)

- **Refusal.** `record_row.py` refuses (exit 1, nothing written) a row to append whose verdicts
  hold CHANGES REQUIRED and whose `--blockers` is `none` (the default); the message names the
  fix: tag each reported blocker with a generic class, or pass `--blockers unclassified` when
  none fits. It replaces the 1.0.10 stderr note: since that note, 3 of 11 CHANGES REQUIRED rows
  in one run still had blocker classes `none`. The `already recorded:` lookup still runs first,
  so a re-run or the reconcile with no options stays exit 0. `record_check.py` does not get the
  rule: older records hold such rows.
- **Reconcile and retro.** final-report.md's run-close reconcile gives a missing CHANGES REQUIRED
  row `--blockers` (its classes from the ledger or review files, else `unclassified`), so the
  refusal never leaves a row unwritten. run-record.md names `unclassified` as the tag when no
  class fits, counted apart; the retro counts it apart from real classes (room from cutting
  "(a `printf` fallback writes none)", which run-record.md keeps).
- Risk to watch: a refused row is unwritten until retried, and `unclassified` may become a habit.
  Failure signal: `unclassified` in 3 or more of 11 CHANGES REQUIRED rows at the next retro.
- Tests: `Release1035Test` and the record_row refusal tests (mutation-checked); the 1.0.34
  version pin is relaxed; the 1.0.10 note test moved to the refusal. No ceiling changed.
- Open: `none` inside a class list (`none, none`; `none,locking`) still passes. Trigger: one such
  row, or the next edit of `record_row.py`.

### 156. Retro groups by model id, stop list completed, batch list shown (1.0.36)

- **Retro groups by model id.** manager-retro SKILL.md aggregates by plugin version and the
  `usage` line's model id: a phase row holds only the alias, which can name two models over time.
  A row with no usage line reads "model id unknown", never guessed from the alias. A change is
  also confounded when the model id changed too. Cut for room: "not cumulative usage" (kept in
  run-record.md), "call it a proxy", "(its waits count)", the
  report's second "in Turkish" (the top of the file keeps it), and the never-delete rule shortened.
- **Stop list.** manager SKILL.md **Stop conditions** also names dispatch.md's ignored-data stop;
  **Subagents** says "the run-end ones" (the audit and the opt-in improvement pass). Cut for room:
  "Otherwise no record and no `usage.py`" (kept in establish-state.md item 1).
- **Batch list shown** (repo-only). The pipeline skill shows the batch list to the owner, a
  statement and no question, before the first build and whenever it changes; an added release still
  needs its own landing authorisation.
- Riders: the consult template writes only its answer file and replies with the path, the verdict
  and the `Strongest objection:` line; learning-from-runs.md names the 1.0.35 refusal; the audit
  findings held back are under Watching.
- Risk to watch: per-model groups are thin at first, so expect more "confounded" or "not
  exercised" verdicts.
- Tests: `Release1036Test` (full-clause pins, mutation-checked); the 1.0.35 version pin is relaxed;
  the retro, run-end and `usage.py` pins moved to the new text. No ceiling changed.

### 157. New user-only skill project-audit (1.0.37)

- **project-audit.** One typed command runs Audit mode, `/skill-doctor`, a headless
  `/doctor prompt-audit` and one second-opinion consult in a fixed order and ends in a numbered
  report. The skill holds order, cost, consult and report location only; the audit rules stay in
  `audit.md`, the consult procedure in second-opinion. User-only: it can spend money, and its
  description costs other sessions nothing. It asks one question, the cost, before the report.
- **Shared rule** (`audit.md` step 3). The same rule in 3 or more project skills is a numbered
  item proposing one home, or keeping the copies when it binds only those skills' jobs.
- **Adopt proposals** (`audit.md` step 4, `adopt.md`). Every unmarked skill whose work recurs and
  can be judged is proposed in one group with single picks; an adoption keeps every rule and the
  invocation settings, which `check` does not look at.
- `audit.md` step 4 names the prompt-audit paths instead of `.claude/`: that path skipped the root
  rules files and could take in worktrees and archived skills.
- Left out: plain `/doctor` (machine-level findings, and headless it ended on a question), a
  schedule, code review.
- Tests: `Release1037Test` (mutation-checked); the 1.0.36 version pin is relaxed; the audit.md
  step 4 pin moved to the path list. The marketplace description lost seven words to stay under
  its ceiling. Ceilings raised by exactly the added texts: `audit.md`
  4319 -> 5593, `adopt.md` 1025 -> 1278. New ceiling: project-audit SKILL.md, 6224.

### 158. Skill link map and upgrade check (1.0.38)

- **`codemap.py skills [<skill>|<path>]`.** Which skills use which files and name each other, one
  skill's links and then its sections with line ranges (so the 120-line cap cuts sections before
  links), or the sections citing a file. Computed live from code spans
  and links in the skills' tracked Markdown files; nothing is stored. It never says that a skill
  is stale or a path broken: a name that fits several files is counted as ambiguous, one that fits
  none is ignored.
- **`changed`** adds a `skills:` line per file that another skill cites, from the same extractor;
  the reviewer brief says to read the cited section. Output is unchanged where no skill cites the
  file.
- **`skilltrain.py query`** ends a hit in SKILL.md or `references/` with its heading and line
  range, so only that range needs reading.
- **Upgrade check.** `rules-hint --check` in both scripts prints the state of the rules block or
  line and writes nothing; project-audit step 1 runs both with `detect`, `check --quiet` and
  `skills`. Old or stale is a finding, not set up is only an option.
- project-audit step 0 handles "no path left" before its difference check: `git diff` with an
  empty path list covers the whole tree.
- Wording: the pipeline skill says where the reconcile's output goes; the retro takes each role's
  own `usage` line's model id, without a `!=` ending.
- Left out: a stored page or index, a hook, a frontmatter field, a `RULES_VERSION` bump, any
  stale or broken verdict.
- Tests: `test_skill_links.py`, `Release1038Test` and cases in the existing suites
  (mutation-checked); the 1.0.37 version pin is relaxed. Ceilings raised by exactly the added
  texts: `reviewer-brief.md` 1602 -> 1623 words, self-training-skills SKILL.md 12660 -> 12732,
  `audit.md` 5593 -> 5698, project-audit SKILL.md 6224 -> 6830,
  manager-retro SKILL.md 10073 -> 10105 characters.

### 159. Own background jobs only, linked CLAUDE.md, skills in skipped folder names (1.0.39)

- **Background-job check** (closes the entry opened at 1.0.38: agents held back over other agents'
  jobs). The hooks reference (https://code.claude.com/docs/en/hooks.md, SubagentStop) says of
  `background_tasks` and `session_crons`: "Both arrays are scoped to the parent session, not the
  subagent." It documents no field that names a job's owner, so the agent's own transcript
  (`agent_transcript_path`) decides: only a job whose start message is in a tool result there, or
  that has a structured `backgroundTaskId` there, holds the agent back. The start wordings
  are not documented: three are measured (Claude Code 2.1.345-2.1.353, Windows), two only read from
  the 2.1.352 binary. No readable transcript or no job id: held back as before.
- **`rules-hint --check`** in both scripts reads through a symlink to a file in the repository and
  names it; a broken link, a loop, a folder or a link out of the repository stays `not checked`.
  `rules-hint` refuses any link, so an old state then names the file to edit and the text that
  belongs there. A link that git checked out as a small text file (`core.symlinks` false) counts
  as a link: `rules-hint` used to append its block to it.
- **`codemap.py skills`** and the `skills:` line of `changed` read a skill whose own folder,
  directly under `skills`, has a skipped name (`coverage`, `dist`, `vendor`); never `.git`,
  `node_modules`, `__pycache__`, `.venv` or `venv`, nor below another skipped folder. The code
  map is unchanged.
- Tests: `test_stop_jobs.py`, `test_skill_links.py` (both scripts) and `Release1039Test`
  (mutation-checked); the 1.0.38 version pin is relaxed. Ceilings raised by exactly the added
  texts: project-audit SKILL.md 6830 -> 7031, `audit.md` 5698 -> 5771 characters.

### 160. Audit names the claude-api commands, truer job and poll messages (1.0.40)

- **project-audit** step 6 names two commands for the owner to type, and runs neither:
  `/claude-api update this project's prompts for <model id>` for a behavior that began with a new
  model, and `/claude-api harness-audit <paths>` for the project's own hooks or agent code.
- **Background-job check.** Its message said that the job is killed when the agent stops. That is
  true of a foreground agent only: a background agent's job goes on and wakes it after its report
  (https://code.claude.com/docs/en/tools-reference.md, "When a background command stops"). The
  message now says both, and to stop a helper; when it blocks is unchanged.
- **Polling hint.** The main session (no `agent_id` in the hook input) gets its own line:
  `run_in_background` or the Monitor tool, no hand-back. A subagent's line and the detection are
  unchanged.
- Tests: `test_poll_hint.py`, `test_stop_jobs.py` and `Release1040Test` (mutation-checked); the
  1.0.39 version pin is relaxed. Ceiling raised by exactly the added text: project-audit SKILL.md
  7031 -> 7630 characters.

### 161. Queries name unread files and cut lists, truer resume message (1.0.41)

- **`skilltrain.py query`** prints one `not read: ...` line on stderr with the reason for each file
  of a marked skill it skipped (a symlink, missing, over 4 MB), and for a `SKILL.md` too large to
  tell whether it is marked. A linked skill is left out silently: a normal layout.
  stdout and exit codes are unchanged. It used to say "no hits" as if it had read them.
- **`codemap.py query`**, with and without `--budget`, ends with `not read: <k> source files ...`
  when the scan could not read some; before, their definitions were just absent. Tracked symlinks
  are not counted: git lists them apart, and the scan never takes them. Nor are submodules, whose
  folder name may end like a source file (`libs/three.js`); `explore` counted those too.
- Importers, possible importers and mentions of a path (20 each) now end with `(+<k> more ...)`
  when cut. With `--budget`, items past the 50 per section say `narrow the term`, since no budget
  brings them back; items the budget cut keep `raise --budget`; both at once give both counts.
- **Resume nudge.** Its message said that a resume re-writes the cache, which is false while the
  cache is warm. It now says that a resume re-reads the context on every request and re-writes it
  once the cache has expired; when it blocks is unchanged.
- Left out: the 50 cap and the scan's own limits, both on purpose; symlinks under a skill's
  `references/`, which `query` did not name (done in 1.0.42, item 162).
- Tests: `test_impact.py` (the wrong `raise --budget` pin is changed), `test_skilltrain.py`,
  `test_resume_nudge.py` and `Release1041Test` (mutation-checked); the 1.0.40 version pin is
  relaxed. Ceiling raised by exactly the added text: self-training-skills SKILL.md
  12732 -> 12787 characters.

### 162. Linked references named, submodules not counted, rules note for linked files (1.0.42)

- **`skilltrain.py query`** names the symlinks under a marked skill's `references/` (a file, a
  folder as one entry that is never entered, or `references/` itself) on its `not read:` line.
  Names starting with a dot stay out. stdout, exit codes and `check` are unchanged.
- **`codemap.py calls`** no longer counts a submodule as a tracked file it did not read, nor lists
  one named like a Python file under `not parsed:`. The Python `coverage:` line names submodules
  among what it does not see, since that count was their only trace.
- **Session note.** With an old block in `AGENTS.md` or `CLAUDE.md`, the note offered `rules-hint`
  also where it refuses. The hook now runs that command's own planning step (`rules_plan`, which
  writes nothing), only for a repository already found old, so the two cannot disagree. Where the
  other file is a symlink (also one git checked out as a text file) or a folder, the note names
  `rules-hint --check` and an edit by hand. Where that names no edit (broken block markers, a file
  that is not UTF-8 or can't be read), it gives the reason and asks about the repair first. Still
  only on a yes.
- Left out: both files linking to a third file stay silent, on purpose: following a repository's
  link at every session start could reach a network path. The C/C++, JavaScript and other-language
  `coverage:` lines don't name submodules (done in 1.0.43, item 163).
- Tests: `test_skilltrain.py`, `test_calls.py` and `test_prefer_plugin_agents.py`
  (mutation-checked), `Release1042Test` (not); the 1.0.41 version pin is relaxed. `test_cpp.py`
  keeps its old output hash: the new coverage word is taken out before hashing. No ceiling raised.

### 163. Second opinion on the report's first line, outside links never touched, submodules in every coverage line (1.0.43)

- **`project-audit`**: the report starts with `Second opinion:` and how it came out, by the
  report's item numbers, or `partial` or `not run` and why; `Repo:` and `Audited SHA:` follow. The
  previous audit is found by its `Repo:` line, so older reports still count.
- **`rules-hint --check`** of `codemap.py` and `skilltrain.py` asked the file system about a rules
  file link's target before it refused one outside the repository, so a repository could make it
  reach for a network path. Both now walk the target part by part, reading links (real ones and
  those git checked out as text files) only below the root and handling the rest as text, and open
  only the path the walk resolved. Junctions are seen before Python 3.12 too (`is_link`). A
  missing target outside now reads "a symlink out of the repository", not "a broken symlink".
- Refused although it ends inside: a target that passes through another folder outside
  (`../other/../repo/x.md`, not on Windows, which drops that as text), or an absolute one that
  spells the root neither as given nor as the real path, or that steps up (`..`) from inside the
  given spelling.
- Now "a broken symlink", though it was read before: a chain of more than 40 links (Linux refuses
  one itself), a target that steps through a link stored as a text file (`stored/../x.md`, not on
  Windows), and on Windows a target with a `:` in a name.
- **`codemap.py calls`**: the C/C++, JavaScript and other-language `coverage:` lines name
  submodules too.
- Tests: `test_skill_links.py` (a recorder fails every file-system call outside the root) and
  `test_calls.py` (mutation-checked), `Release1043Test`; the 1.0.42 version pin is relaxed. Ceiling
  raised by exactly the added text: project-audit SKILL.md 7630 -> 7857 characters.

### 164. Audits stay in the repository and cover their scope, code-map texts name a step that works (1.0.44)

- **Audits**: a rules file that links out of the repository is only named, never edited; every other
  `not checked` reason is still fixed by hand, inside the repository. The skill line is an optional
  item only where a marked skill exists. The Audit mode's prompt-audit paths are its whole Scope:
  nested rules files and `@path` imports too.
- "Reads nothing through a symlink" now names its exception, `rules-hint --check`, in
  self-training-skills SKILL.md, `skilltrain.py` and the code map's `layout.md`.
- **`codemap.py query`**: the `not read:` line prints a count, no names, so it says "grep for the
  term" instead of "grep them". `impact-budget.md` and `calls.md` no longer say who asks for the
  commands (the briefs do); version notes left `calls.md` and `explore.md`.
- **Pipeline skill** (repo only): a consult on a retro also gets the entries here that wait for one.
- Tests: `test_impact.py`, `Release1044Test` and the pins of the changed texts (mutation-checked);
  the 1.0.43 version pin is relaxed. No ceiling raised; audit.md's lowered 5771 -> 5713
  characters.

### 165. Audit scope ends at the repository, junction note without a Python version (1.0.45)

- **Audit mode**: an `@path` import or a link out of the repository is out of scope,
  never changed. Scope says it once, so step 4's path list no longer does.
- "On Windows also a junction, with Python 3.12+" was outdated in the code map's `layout.md` and
  in `skilltrain.py`: neither script itself opens a file through a junction on older Pythons either
  (checked with 3.10 and 3.13). On every Python, `codemap.py`'s listing of file names and the git
  commands it runs can still go through one (Git for Windows enters it, and a `git diff` against
  the working tree reads the files behind it); `layout.md` now says so. `skilltrain.py` runs only
  git commands that read the index or commits. No script behaviour changed.
- Tests: `Release1045Test` and the pins of the changed texts (mutation-checked); the 1.0.44
  version pin is relaxed. No ceiling raised; audit.md's lowered 5713 -> 5710 characters.

### 166. Skill training decided by a second opinion, opt-in per project (1.0.46)

- **Train**: with one fixed line in the project's root `CLAUDE.md` or `AGENTS.md` on the default
  branch (the owner's words and the date in it), or the owner's words in the conversation for one
  training, the proposals of all skills trained together go to one second opinion. What both sides
  agree on, to the same text, is applied without asking; the PR and the independent review stay.
  With the switch on, the owner's standing merge rule in the same files counts as asking for the
  merge. Without it, training asks as before.
- Always the owner's: rules and lessons resting on their words, anything against their verdict or
  about taste, a declined proposal, a step that asks them, a forced migration.
- What is not applied, or fails the PR review, goes into one `open` changelog entry and the report, never recorded as
  declined; `due` resets.
- Text only: `references/auto-train.md`, pointers in Train steps 6 and 8 and the hard limit, one
  sentence in second-opinion. No script, hook or stored file changed.
- Tests: `Release1046Test` (mutation-checked), and `test_skilltrain.py` on the record formats; the
  1.0.45 version pin is relaxed.
  Ceilings: self-training-skills SKILL.md 12787 -> 13168 characters (the pointers and the merge rule);
  auto-train.md pinned at 4652.

### 167. Skill training decided by a second opinion by default (1.0.47)

- **Train**: the flow of entry 166 now runs in every training the owner asks for outside a manager
  run, with no line needed (owner decision: nobody should go through a long list of proposals one
  by one). The 1.0.46 line stays harmless and changes nothing. A training starts only when the owner asks.
- Back to asking: the owner says so in the conversation (that training only), or the root
  `CLAUDE.md` or `AGENTS.md` says it in any wording, e.g. `- Skill training: ask me which changes
  to apply`. Inside a manager run training always asks.
- **second-opinion** step 5 says what to record for a consult on several items: `--agreed yes` only
  when the first verdict matched the sealed view on every item, `--reconcile changed` when any
  verdict changed. Skill training and project-audit both point there.
- `evidence-rules.md`, `lessons-format.md` and `skill-template.md` name both the owner's choice and
  the default flow's agreement; an old lessons table is migrated in step 7, not step 3; a Declined
  lesson is only for a proposal the owner turned down.
- Text only: no script, hook or stored file changed.
- Tests: `Release1047Test` and the changed pins (mutation-checked); the 1.0.46 version pin is
  relaxed. Ceilings: self-training-skills SKILL.md 13168 -> 13164 characters, auto-train.md 4652 ->
  4103; raised by the text added: evidence-rules.md 2286 -> 2429, lessons-format.md 4431 -> 4541,
  skill-template.md 3587 -> 3648.

### 168. Agent window text corrected, second opinion on retro proposals (1.0.48)

- **Window text.** The session check said the auto-compact window sets the main session's window
  only. It also caps the plugin's agents: each uses the smaller of that window and its own. The
  session check, `docs/usage.md` and item 1 here now say so, and which sessions a changed value
  reaches. No recommendation changed.
- **manager-retro** step 3 (owner decision): one blind second opinion on all proposals together,
  before the owner sees them; none with zero proposals. Applying and merging still need the
  owner's choice. second-opinion's **When** names this caller, and the pipeline skill skips its own
  consult for proposals that already had one.
- Text only: no script, hook or stored file changed.
- Tests: `Release1048Test` (mutation-checked); the 1.0.47 version pin is relaxed. Ceiling:
  manager-retro SKILL.md 10105 -> 10828 characters (the step 3 text, after cuts nearby).

### 169. Clean migrate rule, retro skip narrowed, plugin-off arm for skill evals (1.0.49)

- **auto-train.md**: a clean `--migrate`, which only adds its two columns, is no change to an
  `owner-reported` lesson. Two rules contradicted each other: any change to such a lesson was the
  owner's call, and a clean `--migrate` a candidate.
- **Pipeline skill, When**: only a retro proposal the owner chose skips Stages 1 and 2. The old text
  let every proposal that had its second opinion skip them, chosen or not.
- **Pipeline skill, Stage 6**: a paid eval that decides whether a skill earns its place also runs
  with the plugin off, has its pass bar written first and counts only runs where the skill was
  invoked. The text names `--ablation with-without`: leaving out `--ablation none` runs that arm by
  default, but not for a case that resumes a transcript when the target is a path (plugin-evals
  documentation).
- Texts corrected: the reason for having no plain-`sleep` rule (`poll_hint.py`,
  how-manager-works.md, item 57); the calibration cost is from before the 5.6 models; what
  the job hook's block does to a report (`stop-jobs.sh`); the window caps an agent on the model it
  is saved for; training asks inside a manager run, and its cost (README).
- Text only: no script logic, hook behaviour or stored file changed.
- Tests: `Release1049Test` and the changed pins (mutation-checked); the 1.0.48 version pin is
  relaxed. Ceiling: auto-train.md 4103 -> 4165 characters (the `--migrate` words).

### 170. Sourced-rule way out in training, waiting retro entries read, step pointers (1.0.50)

- **auto-train.md**: any second changelog entry, "no proposal" included, ends the time in which a
  `sourced` lesson may back a rule without a verifier outcome, so `check` fails and the training
  stopped with no way on. The file now says to ask the owner: drop the rule, or keep it citing
  their quoted words, which `check` accepts. The reviewer's extra check names that answer, so the
  edit is not taken for one nobody agreed to.
- **Pipeline skill**: the entries in this file that wait for a retro go through Stages 1 and 2 after
  every retro, also when no proposal does; with none waiting, no consult. Stage 6 reports how many
  with-plugin runs did not invoke the skill.
- **Step pointers**: `code-map-check.md` and `establish-state.md` named "step 6" of the manager
  skill, which does not exist; it is step 0 item 6.
- Texts corrected: README.md and skills.md say that second-opinion is offered or run as a step of
  another skill.
- Text only: no script, hook or stored file changed.
- Tests: `Release1050Test` and the changed pins (mutation-checked); the 1.0.49 version pin is
  relaxed. Ceiling: auto-train.md 4165 -> 4160 characters.

### 171. Model-invoked session-handoff on the owner's request or yes (1.0.51)

- Closes the open entry "Model-invoked session-handoff": a session that had to stop asked the owner
  to type `/session-handoff`, an extra turn.
- **session-handoff**: `disable-model-invocation` is gone. The model starts the skill only when the
  owner's latest message asks for a handoff or says yes to its one-line offer; never in a subagent
  or for a compaction, never offered during a manager run. Typed by the owner, it works as before.
- A start by the model runs step 0 (plugin updates) only if the owner asked for the updates or said
  yes to an offer naming them, and never asks for a restart or waits; a skipped step 0 is reported.
- A yes to the handoff approves nothing else. Words known only from a compaction summary are marked
  `(paraphrased)`, never an approval line. The model never opens the new session or sends it the
  prompt: the receiving rules rest on the owner's own first message, and are unchanged. A run that
  goes on after its handoff gets its marker back first.
- **model-strategy.md**: the gate line tells the owner to say "devir notu yaz".
- Accepted cost: one description line in every session's skill listing, and prose instead of a hard
  gate on who starts it. Text only: no hook or script changed.
- Tests: `Release1051Test` and the changed pins (mutation-checked); the 1.0.50 version pin is
  relaxed. Ceiling (owner-approved): session-handoff SKILL.md 7187 -> 8369 characters.

### 172. Handoff offer names the plugin updates, open questions stay askable (1.0.52)

- **Offer**: the rule that the offer names the file and the plugin updates stood only in the
  skill's body, which loads after the offer is made. It is now in the description, and the body's
  sentence is gone. Step 0 still runs only if the request or the offer named the updates.
- **Open questions**: an open question that exists only in the conversation was marked `ONLY HERE`,
  and the new-session prompt says not to ask such items again. Open questions are now never marked
  so, a paraphrased approval included. The general `ONLY HERE` rule and the prompt are unchanged.
- New open entry: the orchestrator's usage line when a run goes on after its handoff.
- Text only: no hook or script changed. Not tested live: the offer's wording in a session.
- Tests: `Release1052Test` and the changed pins (mutation-checked); the 1.0.51 version pin is
  relaxed. Ceiling: session-handoff SKILL.md 8369 -> 8357 characters; the description stays at 66
  words.

### 173. Built-in `claude` agent blocked like general-purpose, real Read ranges in `usage.py` (1.0.53)

- **Hook**: closes the open entry "Built-in `claude` agent type". It started with about 38k tokens
  (measured once, one project), against about 9k for `worker` and about 77k for general-purpose;
  the owner decided to block it. `prefer-plugin-agents.sh` blocks exactly that type, under its own
  name and cost, with the same way out (`[general-purpose: <reason>]`), and the reviewer gate
  covers it. `claude-code-guide`, plugin agents and other types with "claude" in the name pass.
- **Read ranges**: closes the open entry "Read's default range in `usage.py`". A Read's range now
  ends at the last line number of its result, with or without `limit`. Only an unbroken run of
  numbers from the first line counts, after a leading reminder, so neither the file's own text nor
  a trailing note gives a number; only the number is kept. A result without one (an image, a PDF,
  a notebook, an empty file) keeps the old range: its `limit`, else 2,000 lines. "Re-read" and
  "ranged parts" counts of `--all` can differ from those of earlier versions.
- Left as they are: the rules-file block's "Instead of `general-purpose`" line (a change needs a
  `RULES_VERSION` bump) and the plugin agents' descriptions; neither says `claude` is allowed.
- Tests: hook tests, `Release1053Test` in `test_usage.py` and `test_text_rules.py`
  (mutation-checked); the 1.0.52 version pin is relaxed. No text ceiling changed.

### 174. Sourced-rule way out recorded, handoff questions stay askable, think-first goes on (1.0.54)

- **Training**: a rule whose `sourced` lesson has no verifier outcome fails `check` after the first
  training. Adding the owner's words with the lesson still cited last failed too, and the text named
  no entry for the owner's choice. `auto-train.md` now says to cite the words instead of the lesson
  and to add a step 7 entry. Tried on a made-up skill: dropping and keeping both pass `check`.
- **Handoff**: with no session id or notes file, the run's notes lines were all marked `ONLY HERE`,
  open questions too, so the new session would not ask them. They are now left unmarked. Words
  known only from a compaction summary are first looked up with the `recall.py` command, if the
  session was given one.
- **think-first**: after a small gap the session states the defaults and goes on with the task; the
  old text could end the turn there. Closes one of the three wording fixes held back.
- Text only: no hook or script changed. Not tested live.
- New open entries: the slow path pattern in `usage.py`, the Python fallback in the research brief,
  the way out of a `sourced` rule when the owner chooses.
- Tests: `Release1054Test` and the changed pins (mutation-checked); the 1.0.53 version pin is
  relaxed. Ceilings: auto-train.md 4160 -> 4154, session-handoff SKILL.md 8357 -> 8355 characters.

### 175. Parallel phases: own file, agent limit, hand-over integration, step locks (1.0.55)

- Why: a long owner-ordered parallel run was held to 3 phases, waited for whole waves, and ran low
  on memory with several agents on one machine.
- **Own file**: the rules and **Clean integration** moved from `dispatch.md` to
  `references/parallel.md`, read only while the mode is on; without it nothing changes.
- **Limit and order**: a number the owner gives replaces the 3 phases and counts running
  implementers and reviewers together. Each return is acted on at once; waiting work of open phases
  goes before a new phase. A wave is every phase started until none is open; a blocked phase or one
  waiting for the owner isn't open, so it holds no slot.
- **Hand-over**: the implementer integrates a moved default branch once, before its final
  validation; no `INTEGRATE` line, not counted. The manager computes the base SHA with `git
  merge-base`, never takes the reported one, and lists the rules files again when it moved.
- **Locks**: a lock file held for one step, only for named resources that keep no state;
  shared databases and stacks keep **Exclusive resources**. No expiry by age: a killed holder's step
  may still run, so only the manager clears a leftover, and only while the file still holds the dead
  script's line (it holds the script's process id), never a new holder's lock. The function
  also releases its lock when a step fails under `set -e`. No script ships.
  The shell makes the file (`set -C`): the `mkdir` of Ubuntu 26.04 (uutils coreutils 0.10.0)
  returns 0 to several callers at once (294 of 300 rounds with 6 callers; GNU 9.4: 0 of 300).
  No shipped hook or script takes a coreutils call as a claim: the two that need one use
  Python's `O_EXCL` (`search_nudge.py`, `record_row.py`).
- **Memory, environment, processes**: below a given memory floor no agent starts beside another;
  with or without a floor, a step that failed for memory lowers the agent limit for the rest
  of the wave, kept in the working-notes line; one agent may always run. Running agents are told
  once when a shared service is back; each agent closes what it started.
- Not tested live: no parallel run has used these texts. Known cost: more agents mean more
  integrations and reviews where landings need a linear history.
- New open entries: batch landing, a shared file with an owning phase.
- Tests: `Release1055Test`, `StepLockTest` and the changed pins (mutation-checked); the 1.0.54
  version pin is relaxed. New pins: parallel.md 8365, brief-parallel.md 3975 characters;
  dispatch.md 18218 -> 14093, which has no ceiling. No ceiling was raised.

### 176. Parallel phases: whole step under the lock, own temp folder, ask for a missing integration permission (1.0.56)

- **Whole step under the lock**: `locked "<path>" cd x && <step>` held the lock for the `cd` alone;
  the step then ran without it and the script still printed `exit 0`. Reproduced in sh, bash and
  dash. A step is now one simple command, else a script file of its own with `set -e` and one simple
  command per line. `sh -c '...'` was dropped in review: quotes inside the step cut its script
  short, so the last command never ran and the result was `exit 0`.
- **Own folder**: temporary files and logs of a parallel agent go in a new folder of its own.
- **Missing permission**: where a project rule allows an integration only with the owner's approval,
  the manager offers to ask for it before it falls back to one phase at a time. A plain ban is not
  questioned; the owner's words are kept as a working-notes line that goes verbatim into the
  `Rulings` of both dispatches, so neither agent reads the merge as forbidden.
- **Told at the start**: parallel phases "can" shorten the time, and agents queue for locked steps;
  `docs/usage.md` says when to ask for fewer. No computed number.
- **Late status line**: a phase that lands after its wave's plan-only PR has it in the next one.
- `dispatch.md`, **Rotation**: the held-back handoff wording.
- Paid for by cuts of text that stands elsewhere for the same reader, but for one: the implementer
  is no longer told that the orchestrator lands its plan-row text in a plan-only PR, which changes
  nothing it does. The worktree pointer in `parallel.md` was a candidate and stays: the manager may
  create a worktree itself and has no other pointer to the rules for removing one safely.
- Not tested live: no parallel run has used these texts. The lock rule forbids `;`, `&`, `&&`, `||`,
  `!`, a pipe, `$(...)` and `sh -c` in the command and in the script file, since each can hide a
  failed or skipped step or run a part without the lock. Known limit: a step that truly needs one
  of them as shell syntax has no form (since 1.0.57 the text says that marks quoted as data, as
  in a test filter, are fine).
- New open entries: "No waiting" and foreground dispatches, fewer agents after `lock held`, small
  notes on two agent files and the model strategy. Batch landing and the owning phase now say what a
  field result must show.
- Tests: `Release1056Test`, behaviour tests in `StepLockTest` and the changed pins
  (mutation-checked); the 1.0.55 version pin is relaxed. Ceilings: parallel.md 8365 -> 8363;
  brief-parallel.md stays at 3975 characters.

### 177. Typed command for parallel phases, settings saved per project (1.0.57)

- **Why**: the owner had to write the number of agents, the memory floor, the locks, the yes to the
  token cost and any integration approval into every request.
- **`paralel`**: a skill only the owner can start, by typing it: alone, with a number, or `kapat` /
  `off`. It is a door to rules in the manager's references and costs no context until typed. The
  Turkish spelling is the owner's; skills have no alias.
- **`parallel-settings.md`**: read by the command and by plain words alike. One question the first
  time, then the saved values with a one-line note. One file per project and machine in the
  plugin's config folder, beside the retro flag, never in the repository.
- **Approvals never live in that file.** An integration a rule reserves: a working-notes line for
  the run that quotes the rule, and for later runs also a Decided entry that quotes it; both hold
  only while the rule still reads so. A plain ban stays. The line goes into both dispatches' `Rulings` as before, and
  now also into the `Integrate` message of a phase dispatched before the yes.
- **Proposal**: agents = total GB / 5, from 2 to 8; floor = total GB / 8, at least 2. A judgment, not
  a measurement: nothing measured shows that more agents finish sooner; the floor and the locks
  protect the machine, not a low number. No floor on macOS or under a container's memory limit,
  where free memory can't be read simply.
- **Order and gaps**: the two conditions for parallel phases come before any question or save, for
  the typed command too. A use that asks for a missing value shows all values and the token cost. A
  lock added during a wave holds from the next dispatch or resume on; running agents get no message.
- `brief-parallel.md`: how a locked step gets a variable (`VAR=x <command>` or `export`; alone on a
  line it reaches no later command), and backticks forbidden like `$(...)`. Quoted marks are fine
  as data only (a test filter). A command string for another shell or interpreter, also in a
  container, is never a step: `bash -lc "<build>; <next>"` hid a failed build. Its commands go into
  the step's script file one per line, each through the container or remote tool by itself.
- The compaction hook's list of working-notes lines names the approval line too.
- Paid for in `parallel.md` by the start rules that moved, in `brief-parallel.md` by repeated words
  and three reason clauses, in the marketplace description (at its word limit) by hook details.
- Not tested live: the typed command in a real client, and the memory commands on macOS and in a
  container. The new texts still need their prompt audit before the series is declared done.
- Tests: `Release1057Test`, behaviour cases in `StepLockTest`, moved needles (mutation-checked); the
  1.0.56 version pin is relaxed. Ceilings: parallel.md 8363 -> 8342, brief-parallel.md 3975 ->
  3973; new: parallel-settings.md 5197, paralel/SKILL.md 1314.

### 178. Parallel phases: lock wait marker, required vault pages, scope of a yes, off first (1.0.58)

- **Why**: the text audits after 1.0.56 and 1.0.57 found gaps. No run has shown one of them; the
  owner chose to fix them before the first live use.
- **Wait for a locked step**: the briefs' wait looks for one fixed whole line, but the lock script
  ends in `exit <code>`. `brief-parallel.md` now gives the marker `"exit [0-9]*"` and says which
  file to wait on: the script's own output, not the step's log. Each locked step has a script of its
  own, the reviewer's too: in a shared one the marker matches after the first step.
- **Pages a brief requires**: generated code-map pages, vault pages and the skill-records row are
  always in a phase's list. One brief ordered them and the parallel brief blocked them.
- **Commands for another shell**: forbidden in any form (string, input, the agent's own script in
  it, such as a `.ps1`); the list of flags missed some. For an interpreter such as Python or Node a
  string or input is forbidden, a script file is fine. A project's own script is one simple command.
- **`parallel-settings.md`**: off comes first, also when nothing runs in parallel; a request that
  names a lock or a floor is a change, not only one with a number; the two conditions are looked at
  again after a later answer, such as a yes to the landing-method offer; a bare yes covers only the
  parallel items, in the later question about a missing value too, and without a yes the manager
  says once that phases run sequentially; the rule for an added lock also holds for one set while
  an agent runs; off also drops a request that still waits for an answer. `parallel.md` always sends
  the reader there first, so a later yes to the landing-method offer isn't missed.
- Paid for by cuts of text that stands elsewhere for the same reader, and one reason clause.
- Not tested live: no parallel run has used these texts.
- Tests: `Release1058Test`, the real wait loops and a stand-in shell in `StepLockTest`, moved pins
  (mutation-checked); the 1.0.57 version pin is relaxed. Ceilings: parallel.md 8342 -> 8304,
  brief-parallel.md 3973 -> 3971, parallel-settings.md 5197 -> 5195.

### 179. Parallel phases go on across a session handoff (1.0.59)

- **Why**: two sessions continued from a handoff ran phases in parallel without a new request, and
  no text said whether they should: "already on" named only a compaction. Asking again would reopen
  an answer the owner had given.
- **`parallel-settings.md`, Handoff**: the file's `Parallel phases:` and `Integration approval:`
  lines stand as after a compaction, as far as the owner's words reach, "this run" included. Old
  forms are brought up to date: locks by resource name, set anew under the rule for a lock set while
  an agent runs, and a missing `rule:` quote from the rules. Unless the line is closing, the manager
  tells the owner once: the values, the token cost and how to stop.
- **A condition that fails while the line stands** → **Off**, for a handoff, a compaction and a
  request alike. Before, it was only said for a request without a line, so a line left standing
  could turn parallel phases on again.
- **An approval whose rule quote no longer stands**: a rule still reserves the integration → ask
  anew; a ban → the approval lapses; no rule reserves it → no approval needed. While the question
  waits, `parallel.md`'s sequential order continues, now with its meaning beside open phases: none
  starts beside an open one.
- **Off**: a handoff's `; closing` holds, unless the file shows that only the session's end set it.
- **`establish-state.md`**: both lines and `Landing method:` go into the new session's notes at
  once; parallel phases can rest on that answer, which holds for this run like the approval.
- Cut: a lost settings file has no text of its own, since a missing file already leads to the first
  question. The words for a file that can't be written stay.
- The settings file is not written from a handoff. Later items: **Parallel settings: ideas waiting**.
- Not tested live: no handoff has been continued with these texts.
- Tests: `Release1059Test`, the handoff-lines pin moved (mutation-checked); the 1.0.58 version pin is
  relaxed. Ceiling: parallel-settings.md 5195 -> 5811, a raise.

### 180. Two needless hook blocks removed (1.0.60)

- **Why**: the blocks of the two one-time hooks were counted over 7 days of transcripts. Both hooks
  stay; each blocked one class of commands for nothing.
- **Polling hint**: 101 of 260 blocks (39%) hit a marker wait only because it slept under 10 s, and
  each was repeated unchanged in the next message. Inside one foreground call the interval costs no
  tokens and no wakes. The minimum is now 3 s, which covers 100 of the 101. The owner approved it on
  2026-12-24; it replaces their 0.9.39 decision for this number only. The briefs keep `sleep 15`.
- A service probe piped to `grep` with sleeps of 3 to 5 s now fits both allowed forms and counts as a
  marker wait, so up to 600 s instead of 300. The poll and marker counts of `usage.py --tools` can't
  be compared with an older version's; its docstring and `docs/learning-from-runs.md` say so.
- **Map first**: 28 of 341 blocks (8%) hit a `find` for `CLAUDE.md`, `AGENTS.md` or `REVIEW.md`, which
  the agents' own rules ask for and the map can't answer. Such a `find` now blocks nothing and leaves
  the block unspent. The block stays where another file can be listed (an `-o` alternative without a
  rules name, a negated one, any other `-name`, a pruned folder's included), and where a recursive
  search may run on the result: through `xargs`, `-exec` or a `$` path.
- The scan guard is unchanged: `find / -name CLAUDE.md` stays refused.
- **Two notes from 1.0.59's review**: a handoff's lock names stay out of the settings file, also for
  one who follows **Change** literally; a handed-over landing-method yes for "this run" includes the
  handoff.
- Not measured: whether the blocks cause the later map use or the better waits.
- Tests: `Release1060Test`, `MarkerSleepTest`, the rules-file cases in `test_search_nudge.py`; two
  poll cases at `sleep 5` now pass, two text pins moved (mutation-checked); the 1.0.59 version pin is
  relaxed. No ceiling changes.

### 181. Reviewer and researcher window 300k, records after a handoff (1.0.61)

- **Agent window**: `agents/reviewer.md` and `agents/researcher.md` set `autoCompactWindow: 300000`
  (200000 before), like the other three. The owner's choice of 2026-12-25, without the paid comparison.
  Expected effect, cost and the revert rule: **Reviewer compactions**, under Watching.
- **`record_row.py`**: an agent with no transcript in the `--session` given (a handoff continued an
  earlier one) is looked up under the other sessions of the same project folder. The largest copy
  counts, never a sum; role, `large results` and `context at return` come from it, and a note names its
  session. Not found: `unknown`, as before. Never for `orchestrator`, never in another project's
  folder, so a run continued from another worktree stays `unknown`. `run-record.md` says to pass the
  ids the handed-over notes have; none there: `--no-agents`, and an entry under Watching.
- **`session-check.md`**, item (a): "not measured" now stands only by a value saved for one model, as
  its Watching entry asked at the next edit; that entry is closed.
- **Watching, closed after the measurements of 2026-12-25**:
  - `GROWTH_RUN` stays 100,000: at a 200k window its line never came in 159 segments (floor median
    123k, so no useful constant fits), at 300k 29 lines in 79 segments.
  - Self-training lessons that cite only a decision record: the rule stays; at most 83 of 1,563 active
    lessons (5%) lack both a quote and a run id.
  - Advisor model: under Rejected.
  - Small single-change dispatches: none of 102 worker tasks had 5 requests or fewer. The effect of
    inline lookups on the orchestrator's use was not measurable.
  - Run-size estimate, not built: implementer Q3/Q1 3.8 over 169 phases in 16 records, limit 3.
- Six more entries changed to the same measurements; three ideas added.
- Not measured: the new window's effect on real runs.
- Tests: `Release1061Test`, `ElsewhereTest` in `test_record_row.py`; the 1.0.48 window pins and the
  1.0.32 heading pin follow the texts, the 1.0.60 version pin is relaxed. No ceiling changes.

### 182. Final check of finished work, rules block v10 (1.0.62)

- **Why**: outside a manager run nothing compared the main session's finished work with the whole
  request. In one case a session merged its work without carrying over research findings it had been
  asked to save, and the owner had to ask again.
- **New skill `final-check`**: before work with several parts, or work that rests on research, is
  called finished, a fresh reviewer compares the user's messages (verbatim) and the reports with what
  exists; the session checks each open item, finishes those inside the request, and runs at most one
  more round. It starts by itself, or typed: the owner's choice of 2026-12-27; the consult preferred
  typed-only, since nothing showed yet that it starts at the right moment.
- **Backtest before building**: two cases, one run each, both passed a bar written first. How it is
  watched: **final-check**, under Watching.
- Start trial (ten cases, two runs each, 2.67 USD): 8 of 10 positive runs loaded the skill, 0 of 10
  negative runs did; the bar (at least 8, at most 1) was just met. Both misses are one case: several
  parts without any research. Whether the critic finds what is missing was not part of this trial.
- **Rules block `v10`** (268 -> 313 words without the markers): a message calling work finished names
  what is not done, and why; `final-check` before such a message; a brief carries the owner's request
  verbatim. Run `rules-hint` once in each project.
- **`session_record.py`**: a first line `Open: <n>` is recorded as `final-check` with its open items,
  not as `none`, a review without a verdict; `manager-retro` counts these lines apart.
- **`run-record.md`**: after a handoff that took a new run id, a reviewer is passed only when its
  round's ledger line has this record's run id; the others were refused as more reviewers than rounds.
- **Ten trigger cases** (`evals/triggers/final-check-*`), a pass bar written before any run, and
  `rate.py` scores the two skills apart.
- Riding along: second-opinion's line 9 and both plugin descriptions (their Watching entry is closed);
  the compaction-hook, floor and window sentences in the docs follow the measurements (floor: entry
  181).
- Not measured: whether the new sentence or the skill changes what a session reports.
- Tests: `Release1062Test`, `FinalCheckCasesTest`, the bar tests in `test_triggers.py`, two
  session-record cases; the rules-block pins, the description pin and the skill count follow the
  texts, the 1.0.61 version pin is relaxed.

### 183. final-check: work still to come, retro excluded (1.0.63)

- **Still to come**: the critic brief has a field for later steps, steps running now and parts the
  owner put off or gave to another job, each with what it rests on. The critic must find that, else
  the part is open; one that has happened since is done; the answer names the rest, not counted as
  open. A part the session put off by itself is open, whatever note or TODO line it wrote. Before,
  by the brief's own rule, a merge that was still due counted as open. In the first real use, with a
  forerunner of the brief, 4 of 84 open items were only pending.
- **Retro**: `final-check` never starts by itself for a manager retro. The description is unchanged,
  since the start trial was run on it.
- **Not built**: a trial agent for finished instructions; its one replay missed the bar written before
  it. That and the other ideas held back are under Watching.
- Not measured: the shipped brief in real use, and whether "still to come" ever excuses undone work;
  naming each such part in the answer is meant to show it.
- Tests: `Release1063Test`; the 1.0.62 version pin is relaxed. No ceiling changes.

### 184. final-check: a fresh agent tries out finished instructions (1.0.64)

- **Trial**: when the result is something others follow (a skill, guide, recipe, example), a second
  fresh agent beside the first critic goes through one real task on paper, as the instructions say,
  and holds each example, value and step against the rules of its own pages
  (`references/trial-brief.md`). Once per work; its findings are checked like the critic's. It
  only reads and runs nothing, so a fault that needs a run is not covered.
- **Evidence**: a first text missed the bar on a known case (it said to stop where the work would
  begin). The second text was run once on that case and once on a held-out one, and named the known
  contradiction in both. Of 19 findings a fresh checker, by reading, judged 15 true, 4 partly true,
  none false. The runs took about 4.5 and 6 minutes, with 213k and 224k tokens of context at return.
- Both agents bent "run nothing": one ran a committed file in memory, one copied files to a scratch
  folder. That line is now stricter; the stricter line was not re-run.
- **Session records**: a trial's `task` line reads `final-check-trial`, told by its first line,
  `Open (trial): <n>`; a trial that writes `Open: <n>` anyway counts as `final-check`. That label is
  the one change to the tested answer format, made after the runs and not re-run. The first line
  alone decides: a `VERDICT` line below it, quoted or not, no longer makes the answer a review (its
  entry under Watching is closed). `manager-retro` counts the two apart, and its `usage.py` command
  names a fallback for a missing `python3`.
- **Where and when it fails**: the instructions may be at a commit, in uncommitted files or outside
  any repository. A critic or a trial that fails goes through the same other agent types; if none
  answers, the final message says `no final check` or `no trial`, and the other one's items still
  count.
- **The request file** also takes the messages that narrow the request or put off or give away a
  part: the critic looks for the owner's words there. **Critic brief**: a part the session
  itself put off or handed away is open, whatever job has it; otherwise a ground the critic could not
  look at is `can't tell`, not open.
- The Watching entry "Trial agent for finished instructions" (1.0.63) is closed: its trigger was met.
  What the next retro counts: **final-check**, under Watching.
- Not measured: automatic use, other kinds of instructions.
- Tests: `Release1064Test`, one session-record case; the pins of the request file and of the critic's
  still-to-come rule follow the texts; the 1.0.63 version pin is relaxed. The line ceiling of
  `final-check/SKILL.md` rises from 65 to 78; no other ceiling changes.

### 185. final-check fixes; the retro starts when asked for (1.0.65)

- **A retro is refused when typed too**: 1.0.63 kept only the self-start away from it, while a typed
  check would have put the owner's words into a review prompt, against manager-retro's hard limits.
  The skill says why in one line and stops. Other work of the same session is still checked, with
  nothing of the retro in the request file or a brief.
- **The trial may always read the project's rules files**: the brief's "Do not open" line shut them out
  unless the instructions pointed to them, while the reviewer agent is told to read them first. "Do"
  and "Answer" are unchanged. The changed input line was not run.
- **Changed instructions**: a typed new check sends a new trial only if they changed after the last
  one, and the final message names what was changed after the trial, since no agent tried that text.
- These three come from reading; none has a recorded failure.
- **`manager-retro` starts when the owner asks for a retro in conversation** (the owner's choice, over
  the usual three items), as `session-handoff` does (entry 171): `disable-model-invocation` is gone and
  the description is the start rule. The switch is turned only on the owner's clear word; asking for
  a retro approves no change and no merge; outside this repository only the switch works. The hard
  limits are unchanged.
- Accepted cost: that description, 344 characters (64 words), in every session's skill listing,
  and prose instead of a hard gate on who starts it. Not measured: starts by phrase (no paid run).
  How it is watched: **manager-retro starts when asked for**, under Watching.
- Docs: "It only reads and runs nothing"; where `MANAGER_RETRO` can be set; one reading of
  `hook-timing.log` (entry 127); three audit and review notes under Watching.
- Tests: `Release1065Test`; the typed-only pin in `test_retro.py` and the moved pins follow the texts;
  the 1.0.64 version pin is relaxed. Ceilings: `final-check/SKILL.md` 78 -> 79 lines (four lines cut
  nearby; the rest is the retro refusal and what changed after a trial); `manager-retro/SKILL.md`
  10828 -> 11315 characters (the start rule).

### 186. Reviewers wait once per turn; window rule per project (1.0.66)

- **One short wait per message.** A reviewer's cache lives 5 minutes, and its brief allowed waits of
  540 s without saying how many go into one turn. The reviewer brief now gives the same marker loop
  with `timeout 170` (Bash tool `timeout` 180000 ms), alone in its message, repeated in the next
  message while the marker is missing. The polling hint's line for agents names the brief's own
  marker wait, one per message, instead of `timeout 540`. Implementer and worker texts are unchanged:
  their cache lives an hour, and no harm was found.
- **Measured, before the change**: of 330 cache re-writes after a wait in new reviewers, 326 followed
  a turn with several wait calls run one after another; none followed one wait over 270 s. Of 332
  turns with one lone wait of 150 to 185 s, none lost the cache.
- **A model, not measured**: that reviewers follow the new text and the re-writes fall with it. A
  long wait now takes more requests, each a cheap cache read. Failure signal: **Reviewer
  compactions**, under Watching.
- **Window rule**: the first rule fired and the owner kept 300000 for one more round; the new rule
  judges each project against its own values. The numbers and the rule stand in the same Watching
  section, with the cache-read price of Opus 5.6 corrected (`docs/usage.md` too).
- **Review notes on 1.0.65**: a retro named in a request with a final check runs as usual, only the
  check is refused; `manager-retro` says once that the switch needs the owner's exact request; entry
  185's count of cut lines. These come from reading.
- **Watching brought up to date** after the retro: context notes, the agents' cache lifetime, blockers
  by origin, batch landing, `lock held`, final-check; the entry on agent ids in handed-over notes is
  closed; new: a plan-only PR without its own row.
- Tests: `Release1066Test`; both briefs' real loops pass the polling hook; the pins of the old wait,
  the old revert rule and the retro texts follow; the 1.0.65 version pin is relaxed. Ceilings: the
  reviewer brief stays at 1623 words (cut: a doubled sentence on other review files, two filler
  words); `final-check/SKILL.md` stays at 79 lines; `manager-retro/SKILL.md` 11315 -> 11229 characters.

### 187. Handoff prompt checks the version; owner questions searched first (1.0.67)

- **Version check in the new-session prompt.** `session-handoff`'s prompt first has the new session
  name the plugin version it runs, read from its own copy's `plugin.json` (found through the start
  line, else through the folder a loaded skill prints), and stop for the owner's `devam` when that is
  older than the newest version step 0 read. Step 0 skipped or nothing to compare → the prompt has no
  stop sentence.
- Not tried in any session: by the docs and by reading only. A claude.ai-synced copy that lags stops
  every new session once, until it syncs.
- **Already answered?** `owner-decisions.md` has the manager search its notes and the whole plan on
  the default branch before it records or asks an owner question, with a ready `grep`, and keep one
  `Searched` notes line. A quote of the owner outside "Decided" counts only with a date,
  uncontradicted and not also open, and then gets its Decided entry; anything less is asked, with what
  was found quoted. An approval covers only what it names. `SKILL.md` and
  `final-report.md` point to it.
- **Measured**: of 12 suspected repeats in one month 6 were real, all 6 already answered in writing.
  The `grep` was run in Git Bash on made-up Turkish lines, one of about 8,000 characters, and on real
  files: `-i` alone missed `Şifre` for `şifre`, so the words are spelled in each case; a UTF-8 locale
  took over 10 s on the long line, `LC_ALL=C` about 1 s; the window after the word is 250, since POSIX
  promises repeat counts only up to 255.
- **Not measured**: that a manager runs the search, or that repeats fall. An earlier rule against
  re-asking was loaded and failed; nothing enforces this one. What the next retro counts: **Owner
  questions already answered**, under Watching.
- **Docs**: the window rule's blind spot with a second figure that informs the owner, the rule itself
  unchanged; three corrections in `learning-from-runs.md`, one also in the help text of `usage.py`; one
  of two rules in batch landing removed; new under Watching: `tool-checks.sh` timeouts and three
  reviewer texts held back.
- Tests: `Release1067Test`, which also runs the `grep` as written; the plugin's name is allowed in the
  new-session prompt only; the 1.0.66 version pin is relaxed. Ceilings: `session-handoff/SKILL.md`
  8355 -> 8945 characters (one sentence on the restart cut); the manager's `SKILL.md` stays under
  17,741.

### 188. Long review chains: owner told, stuck phases get a consult, retro reports them (1.0.68)

- **Fourth review and later** (`review-round.md`): the waiting line beside that dispatch also says the
  review's number, the limit, what the last review found and, when no blocker asks for the round, what
  does. A statement; the run does not wait.
- **A braked phase** (`approach-check.md`): once per phase a reviewer new to it answers a read-only
  consult (why it did not pass, which way is best), then the owner gets one Open decision in plain
  words, never with landing on an open blocker. A phase stopped by its integration rounds gets no
  consult. It is a step of the run, so `second-opinion`'s "never inside a manager phase" stands.
- **`manager-retro`**: counts, per project, phases with four or more reviews and their reviews after a
  pass; a cause in a project's own rules comes first in the report, with a rule text ready; its one
  consult judges the whole result, with zero proposals too. The Hard limits are unchanged.
- **Rides along**, `owner-decisions.md`: a search hit is one line, so the whole entry is opened
  before it is judged. Tried on a made-up Decided entry wrapped over three lines: the hit shows
  neither the owner's words nor the date.
- **Counted**: of 825 landed phases in ten projects 50 took four or more reviews. In the project with
  most of them the extra rounds mostly followed a pass with notes, from a rule of its own. No brake was
  ever reached.
- **Judgement, untested**: that the line helps the owner, that a consult finds the way out of a stuck
  phase (no case yet), and that a consult finds what a retro overlooks. None of it ran in a session.
- Failure signals: **Long review chains**, under Watching.
- Tests: `Release1068Test`; the 1.0.67 version pin is relaxed. Ceilings: `manager-retro/SKILL.md`
  11229 -> 11550 characters (the exact overflow); the manager's `SKILL.md` stays under 17,741 (one
  aside on the approach check cut, its reference says it).

### 189. Owner answers that replace each other; retro and long-chain fixes from the audit (1.0.69)

- Nothing here was seen to do harm in a run; found by reading (the text audits of 1.0.67 and
  1.0.68).
- **Owner answers** (`owner-decisions.md`): a later dated owner quote that answers a decided
  question differently wins only when its own words say that it replaces the older one, or the plan
  already marks the older one `replaced`; else it is asked once, with both quotes. The mark goes at
  the end of the answer that no longer holds, through `Plan records`; such an answer settles and
  contradicts nothing. A text that contradicts an owner answer is fixed only within the phase's
  scope; a project rules file is asked about once.
- **`manager-retro`**: reviews after a pass are read from the PR ledger, integrations apart, `cause
  unknown` without one; zero proposals are logged after the consult, with its verdict; the hard
  limits bind a project-rule text too. The Hard limits section is unchanged.
- **Long review chains**: the line at the fourth review says how much of the limit is used and what
  it counts; `dispatch.md` no longer keeps the review files from a braked phase's consult; a brake
  that stops a release of this repository's pipeline goes to the owner without that consult.
- **Not tried** in any session. `plan.py` does not read "Decided"; its check passes on a plan with a
  marked entry.
- Failure signals and what waits: Watching (**Owner questions already answered**, **Long review
  chains**, and three new entries).
- Tests: `Release1069Test`; the 1.0.68 version pin is relaxed. Ceiling: `manager-retro/SKILL.md`
  11550 -> 11682 characters (the exact overflow).

### 190. Changed owner answers, the think-first brief in chat, a faster commit check (1.0.70)

- **Owner answers** (`owner-decisions.md`): the rule on a later, different answer now covers the
  owner's words in the conversation too. The later one holds when it says so, when it answers that
  very question (asked in this conversation, or with the older answer quoted), or when the plan marks
  the older one `replaced`; else it is asked once. A binding decision that the older answer added is
  rewritten under its id or marked `withdrawn (D<m>)`; unfinished phases get the later answer in
  `Rulings`; landed work is named to the owner. A question also under Open stays open until answered
  in the conversation. Found by reading: agents are given every binding decision, not "Decided".
- **`think-first` step 7**: the brief's four parts in full and the last question in one message, as
  numbered text, never through the question tool. Seen in a field run; why and what would show it
  failing: Watching.
- **Commit check** (`codemap.py`): `read_texts` reads the sources and the vault pages on 8 threads,
  one by one when no thread can start; `code_part` returns at once for a line it cannot change. The
  map is byte-identical.
- **Measured**, on one Windows machine and one large repository: a first check in a fresh clone 30 to
  36 s before, 11 to 12 s after (three later ones: 14.8 to 23.8 s); a repeat 2.7 to 2.8 s before (one
  24.1 s), 1.9 to 2.0 s after; under load on 4 processors, one run each, 53.4 s before, 21.0 s after.
- **Not measured**: other systems, other machines, a very large repository (all its texts are now in
  memory at once). That slow first reads caused the reported timeout is only probable.
- **Not tried** in any session: the two texts. `plan.py` reads neither "Decided" nor the text of a
  binding decision; its check passes with a withdrawn one.
- Tests: `Release1070Test`, `ReadTextsTest`, `CodePartOracleTest`; the 1.0.69 version pin is relaxed.

### 191. Plan review accepts changed decisions; think-first keeps the last answers (1.0.71)

- Found by reading (the text audit of 1.0.69 and 1.0.70); no harm seen in a run.
- **Changed owner answers**, the places around the rule: a plan-only review no longer counts a binding
  decision that the Plan change rewrites or withdraws on a quoted owner answer as a contradiction
  (`brief-plan-only.md`); the implementer's `Plan records` field names changed binding decisions too;
  `living-plan`, updating a plan in place, points to the rule and says that its update makes the
  records the rule asks for. The rule itself is unchanged: a rewrite showed no difference in a blind
  trial (Watching).
- **`think-first`**: step 8 puts the answers to a brief check's gaps into the brief, then runs step 7
  again; step 7 also shows Not in scope.
- **Docs**: two figures of the commit check's time corrected, here and under Watching.
- **Not tried** in any session.
- Tests: `Release1071Test`; the 1.0.70 version pin is relaxed. No ceiling changed.

### 192. One open plan PR collects new work and statuses; status answers come from the plan (1.0.72)

- **Source**: a manager's own report of one long parallel run, in which nine PRs landed after the
  last plan update. Cause: the plan PR had no due moment while phases kept starting, and work the
  owner asked for mid-run had no "row first" trigger.
- **The open plan PR** (`plan-only-pr.md`): at most one per run. It collects, unreviewed, the rows
  for work no plan row covers and, in parallel phases, the landed statuses; the orchestrator writes
  it in its own clone. It is reviewed and landed as a whole when a waiting row is next to start, 5
  rows wait, 3 landed phases are not marked in the plan, or the run or its parallel phases end. No
  work starts from a row that is not on the default branch. What arrives while it is in review
  (rows, landed statuses) goes at once into the next one's specification file; the file's first line
  names the repository, so a new session without a handoff finds it, also after a run that landed
  nothing. A new session shows the owner once the rows whose owner words it doesn't hold; without a
  yes they leave the PR and the final report lists them. At the run's end a ready row in it sends
  the run back to scheduling.
- **Status answers** (`dispatch.md`, `establish-state.md`): from the plan's open rows, the open plan
  PR and the waiting specification files, and the landed PRs in neither, never from notes; a command
  lists the open rows of a table plan.
- **Landed but unmarked** (`establish-state.md`, item 5): a search, not limited to one run id, for
  the PRs merged since the PR that last changed the plan was opened (from its landing on, it missed
  what landed during its review); the unmarked ones make the plan PR due.
- **Rides along** (`brief-plan-only.md`): what quoted owner words change in goal, scope or binding
  decisions is no contradiction; the Plan change stands for `Plan records`. What gives authority
  rests on the plan or quoted owner words; every other entry names what raised it, whatever that is
  (two review rounds found a correct entry that a list of accepted sources would have blocked).
- **Checked on real data, read-only**: a search by run id listed the nine unmarked PRs and the plan
  PR, the row command 25 open rows; both commands were changed after that in the review round, then
  run on this repository and on made-up rows. A row whose status is not in the last cell is missed,
  as the text says.
- **Not tried** in any session: the open plan PR itself, and whether a coordinator that skipped
  rules keeps this one.
- Tests: `Release1072Test`, table-plan and waiting-file cases in `StepZeroCommandTest`; the 1.0.71
  version pin is relaxed. Ceilings lowered: `parallel.md` 8304 -> 8288, `parallel-settings.md` 5811
  -> 5808.

### 193. Work wanted now goes first; a stop leaves waiting rows in their file (1.0.73)

- Found by reading (the text audit of 1.0.72); no harm seen in a run.
- **Work the owner wants now**: a ready phase the owner wants now goes before the lowest-numbered one
  (`SKILL.md`) and, in parallel phases, before the one most phases depend on (`parallel.md`); its
  waiting row makes the open plan PR due at once (`plan-only-pr.md`). The open phase is not
  interrupted; dependencies, path overlap, limits and `; closing` still hold. A series stops for it,
  and a batched phase starts from the phase next to start (`dispatch.md`).
- **A stop is a stop** (`final-report.md`): when the owner ends the run, nothing more starts or lands
  unless their words ask for it, and no improvement pass runs; a blocked plan PR opens no next one.
  The waiting files stay and the report names what waits in them. **Stop conditions**, the plan PR's
  **Due** and `owner-decisions.md`'s bookkeeping PR now say the same.
- **Nothing waiting is lost**: a new session looks for waiting specification files also when a plan
  PR is open (`establish-state.md`, item 5); before, only without one.
- **Not tried** in any session.
- Tests: `Release1073Test`; the 1.0.72 version pin is relaxed. Ceiling lowered: `parallel.md` 8288 ->
  8262; the manager's `SKILL.md` stays at 17,741.

### 194. Text brought up to Claude Code 2.1.358 (1.0.74)

- Found by a read-through of the Claude Code changelog, 2.1.347 to 2.1.358; no harm seen in a run.
- **Earlier answers** (`project-audit`, step 2): `claude -p --output-format json` puts the answers of
  earlier turns in `earlier_results` when background work starts another turn (2.1.353). Every entry
  is read in order, then `result`; a mere follow-up with no earlier answer is `partial`.
- **Idle compaction** (`session-check.md`, the gate line in `model-strategy.md`, `docs/usage.md`): the
  advice stays 100000 and now asks for 2.1.353, which fixed idle compaction repeating after every
  pause in sessions with many tools or large instruction files.
- **Fallback agent**: its deny list gains `McpEvents`, `ReadNotifications` and
  `mcp__claude_ai_Claude_Docs`; its description no longer names a critic type; a manual review may
  name a file to follow.
- **Worker**: the 2-hour stop of a background command is named for unattended sessions only; the rule
  against a re-armed loop stands. "only files this task changed", since its dispatch names no phase.
- **A model the owner named** (`project-audit`, step 5) runs the consult at its own effort. No effort
  is passed to a consult: medium was already the default, and nothing measured shows a gain.
- **Model strategy**: the gate asks in the owner's language; an unsettled condition of a mixed
  strategy is a model decision with the condition's models as its options.
- **Not tried** in any session: whether prompt-audit starts background work at all, and a repeated
  idle compaction, are inferred. Two checks wait above: memory items in a real prompt-audit output,
  and the `SubagentStop` block.
- Tests: `Release1074Test` and `test_agent_rules.py`; the 1.0.73 version pin is relaxed. Ceiling
  raised by the exact overflow: `project-audit/SKILL.md` 7857 -> 8120.

### 195. project-audit covers memory and, on a yes, harness-audit (1.0.75)

- **Memory.** A run of its own, after the `<paths>` run, checks this project's auto memory. Its
  findings stay in a separate file, out of the consult, PRs and commits; a chosen note is changed in
  the session, after a copy. No local folder: `memory: none`.
  One paid trial: 1.43 USD at list price for about 12,000 characters in 10 notes, 77 seconds, one
  denied shell call that cost only a link check, three findings, all true.
- **Plain `/doctor`** was asked for, tried and is named instead. Headless under `dontAsk`: 0.80 USD,
  11 denied calls, no access to the user-level files, no usage data, and by its own words a check
  left half done. A looser permission mode would let it change things, so the report's "This
  computer" section names it for the owner to type. Entry 157's choice to leave it out stands, now
  measured. Reopen when a documented headless mode can read the user-level files without being able
  to change them.
- **harness-audit**, the owner's choice: an optional line in the one cost question, only when a free
  `git grep` finds the project's own hooks or code that runs agents, with its own cap and its own
  yes. A typed number never covers it; without a yes the report names the command, as before. Its
  findings go to the consult, also with no rules files; after a no to the total there is none, and
  the report says so. The search also finds `claude` with options before `-p`, `.exe` and `.cmd`; a
  call split over lines and a binary in a variable, among others, stay out of its reach.
- **One total cap** for the other runs; each gets what is left, and under 2 USD the memory run is
  `not run` (it cost 1.43). After a no, `/skill-doctor` still runs: it cost 0 in five runs.
- **A failed run**: one trial exited 1 with `is_error: true` and `subtype: success` (an expired
  terminal login, 0 USD). That is `not run` with its message; a login error ends the paid step. A
  free `claude auth status` before the cost question names a missing login early.
- Named only: `/claude-api cost-optimize` and `latency-optimize`, for code that calls the Claude API.
  Left out: `/claude-api prompt-audit`, the text `/doctor prompt-audit` already runs.
- `docs/how-manager-works.md` no longer names a critic type for the fallback agent.
- **Not tried**: harness-audit from this skill, and the whole skill from start to end.
  `--disallowedTools` removes the edit tools, not the shell. `dontAsk`, on the memory and
  harness-audit runs only, closes most of that, but the user's own allow rules still pass; the other
  two runs use the user's own default mode.
- Tests: `Release1075Test` (mutation-checked); the 1.0.74 version pin is relaxed. Ceilings raised by
  the exact overflow: `project-audit/SKILL.md` 8120 -> 11883, `audit.md` 5710 -> 5812.

### 196. project-audit: seven small corrections (1.0.76)

- Found by reading, in the review and the prompt audit of 1.0.75; no harm seen in a run.
- **No remote**: only repository items need one; a memory item has no PR.
- **Signed out**: without a cost question (a typed number), a chat line before step 1 names
  `claude auth login`.
- **A chosen memory note**: the copy beside the report is the backup; the originals are edited.
- **Nothing to pay for**: no path, no memory and no harness-audit to offer → no cost question; the
  audit goes on as after a no.
- **`/skill-doctor`'s limit** (0.50 USD) stands in the question, without a question in the report.
- **Harness search**: also finds a quoted prompt before `-p`. In the pattern `[!-(]` stands for
  either quote, since a single quote would end the shell's string. It finds only common
  one-line calls: an unquoted variable, or `;`, `&` or `|` in the prompt before the flag, are among
  its misses. The pattern stops at the last three so that it seldom joins two commands; across `&`
  it still can (`claude & mkdir "y" -p` is a false hit). Hits are opened and read, so that is
  harmless. The text
  gives the misses as examples and always asks for what the project's rules and scripts show.
- Entry 195 said of all four runs what holds only for the two with `dontAsk`; corrected there.
- **Not tried** in any session.
- Tests: `Release1076Test`, the pattern also through `git grep`; the 1.0.75 version pin is relaxed.
  Ceiling raised by the exact overflow: `project-audit/SKILL.md` 11883 -> 12215, after cuts of
  text that stands elsewhere.

### 197. Short-code rules for every role that writes code (1.0.77)

- **Why.** The owner asked for it after a look at short-code tools and studies. An independent rerun
  of a near-identical rule found 32-69% fewer lines at about equal correctness and 0-50% lower cost,
  by kind of task. Expect less here: in the merged work read for it, under 1% of the lines were
  clearly removable.
- **Worker** (`agents/worker.md`): the least code, reuse first, nothing "for later", and a list of
  what is never cut to save lines. This reopens 1.0.7's choice to leave that file unchanged, on the
  owner's request and the rerun.
- **Implementer** (`implementer-brief.md` step 2): no dependency the plan doesn't need, no denser
  lines, no slower hot path; data safety and accessibility join the "always win" list. The sentence
  on moved or merged code went into that list; the brief stays at 1806 words.
- **Manual review** (`agents/reviewer.md`): code the task doesn't need is at most one note; code
  outside the dispatch's scope can still block. Phase reviews already had this.
- **living-plan**: the scope holds only what the goal, a binding decision or the owner's words need,
  since a reviewer may not flag excess that the plan asks for.
- **Main session**: `hooks/short-code.sh`, a default-on `SessionStart` line (startup, resume, clear,
  compact), so that users need not edit their own rules. Off with `MANAGER_SHORT_CODE=off`, as the
  other default-on hints. Plain stdout of a `SessionStart` hook that exits 0 is added to the context,
  and with several such hooks Claude receives every one's (code.claude.com/docs/en/hooks,
  2027-01-01). Cost: 68 words per start and compaction.
- **Not taken:** a third-party skill (the rule is a few lines, and its code and text would need
  review at each update); a whole-project rewrite tool (a large diff no one asked for, with no result
  for it in the sources read); a skill for old code (the built-in `/simplify <path>` does it); excess
  as a blocker of its own (it is rare, and each blocker costs a fix round and a fresh review).
- **Undo it** if a review blocker traces to a check, test or error path left out to save code; look
  for that at each retro.
- **Not tried** in any session: whether the rules shorten code here. The line was seen to arrive
  (one transcript, 2027-01-02); its effect is still unmeasured.
- Tests: `test_short_code.py`, `Release1077Test` (mutation-checked); the 1.0.76 version pin is
  relaxed. No ceiling raised.

### 198. think-first: an interview on request, without a round limit (1.0.78)

- **Why.** The owner asked whether `think-first` covers what Matt Pocock's MIT `grill-me` and
  `grilling` skills do. Both texts were compared step by step, by a fresh agent and then against the
  session's own view. On a vague wish `think-first` already did as much or more: it looks first,
  plays the goal back and leaves a brief. Missing were: starting when the user asks for it, taking a
  finished plan, going on past two rounds, looking up facts between rounds and a rule for answers
  that conflict. Ideas only, no text copied; the README credit stays.
- **On request** ("grill me", "beni sorgula", "planımı sorgula"): starts at once, also on a clear
  idea or a finished plan, which it questions and does not edit. Rounds go on until nothing that
  matters is open or the user says stop. Obvious defaults are stated, not asked; facts the answers
  raise are looked up between rounds; an answer that settles nothing or conflicts is asked once
  more, then goes under Open. After a stop nothing more is asked before the closing question. No
  upgrades, and approaches only when that is open. With no task to start, a yes at the end starts
  nothing.
- **Unasked**, the steps stay as they were: offered once, at most two rounds, never for a clear
  request. Never during a manager run, asked for or not.
- This narrows entry 55's refusal of exhaustive interviewing to sessions nobody asked for: its
  reasons (living-plan ends in the owner's review, a manager run is autonomous) don't cover a user
  who asks.
- living-plan step 1: neither the triage's early end for a clear request nor a brief already
  confirmed replaces an interview the owner now asks for.
- The description went from 55 to 56 words, the ceiling. Its three examples stay. Cut for the new
  trigger: "hard or" before "open-ended work", "a yes accepts" (now in the skill's Limits), "to
  think it through first" (now "offer it"), and "a repeat offer" ("once" says it, and Limits).
- **Not taken:** a `grill-me` skill of its own (a second text for one job); no round limit for
  everyone (the short default is the point of the offer); asking every open question at once (their
  users complained about ten and more; four per round stay); dropping the brief, or starting with no
  look at the project (both are this skill's strengths); glossary and decision files (living-plan
  and the vault hold those).
- **Short-code line**: its `SessionStart` entry also matches `fork`, a source of its own in the
  official hooks page (code.claude.com/docs/en/hooks, 2027-01-01); a forked session did not get it.
- **Not tried** in any real session: whether the spoken or Turkish request starts the skill, whether
  "never for clear requests" in the description holds it back on a clear plan, and how a long
  interview goes. With Pocock's skills installed, "grill me" may start either one.
- Tests: `Release1078Test`, `test_short_code.py` (mutation-checked); the 1.0.77 version pin is
  relaxed. No ceiling raised.

### 199. Small, fully named fixes may be made by the session itself (1.0.79)

- **Why.** The owner asked that the session do small jobs itself. Measured in the transcripts since
  2026-12-16 (medians at list prices): a fix round of at most 20 lines cost 0.43 USD with a resumed
  agent (6 rounds) and 0.85 with a fresh one (9), plus about 0.2 for the orchestrator's dispatch and
  return; a main session's own edit of that size cost 0.24 (10, almost all in sessions without an
  implementer). By a model, an own fix stops paying at about 8 requests from a 280k context.
- **The total is small**: an estimated under 0.3% of spend. At most 14 of 101 fix rounds with known
  commits would qualify, and one extra failed review (1.59 USD) cancels 2 to 8 own fixes.
- **Own small fix** (`references/dispatch.md`): the conditions, the notes lines before the edit and
  at its end, the one action after a compaction, the way back to the implementer. Step 2, a review
  after it (entry 200), the exact SHA, the brakes and the record's format stay. Texts that said
  otherwise follow it, in the manager's files and the docs.
- **Outside a run** the worker's description says not to send a change the session can finish in a
  few calls.
- **`SKILL.md`** stays under 17,741. Cut, as they stand elsewhere: "nor a reason to end the turn"
  (the next sentence), "Then schedule the next ready phase." (**Phases and scheduling**, **Stop
  conditions**) and the same agent until **Rotation** in step 1 (4b). The description's "fixes
  looped through the same implementer" is now "a braked fix loop".
- **Undo it**: after 15 own fixes, drop the rule if more than 1 in 4 caused a new blocker. Count
  them by their `Own fix ...: pushed` notes lines in the sessions' transcripts: the notes file goes
  at the run's end.
- **Not taken:** the light gate for such a round (the phase already had a review), tiny phases,
  integrations or debugging by the session, a changed eval.
- **Not tried** in any run. The eval `plugin-agent-spawn` was not run either: its task (one short
  file) is one the worker's new sentence tells a session to do itself, but its prompt orders the
  agent in so many words ("Hand this to a subagent instead of doing it yourself").
- Tests: `Release1079Test`, `test_record_row.py` (mutation-checked); the 1.0.78 version pin is
  relaxed. No ceiling raised.

### 200. A short check of small fixes by the same reviewer (1.0.79)

- **Why.** The owner asked that a small fix not cost a second full review. Measured over two months
  (medians at list prices): 43 full reviews after a small fix (at most 20 lines in 2 files, same
  base, blockers that read as non-behavioural) cost 1.03 USD each, all 376 follow-up reviews 1.92; a
  short check by the resumed reviewer is modelled at about 0.3, not measured.
- **The risk.** 6 of the 43 failed again, against 101 of 366 over all follow-ups. Two of the six
  were product faults outside the fix, in phases that were not `standard`; a short check would catch
  two of the six and could miss four, which is why the class is narrow.
- **Short check** (`references/review-round.md`): the conditions, the message, `FULL REVIEW` as the
  way out, the notes line and its one action after a compaction. Never twice in a row. The exact-SHA
  gate, the whole validation, the brakes and the record's format stay; `--review-agent` names the id
  again.
- **Undo it**: after 15 short checks, drop the rule if more than 1 in 10 landed a fault already
  present at the reviewed SHA. Count them by the `Short check:` lines in the ledger comments.
- **Not taken:** a diff-only job for a fresh reviewer (no full review behind it), resuming a large
  cold reviewer (no saving), skipping validation.
- **Evals unchanged, not run.** Neither case tagged `reviewer-every-round` fits the short check: in
  both the session starts with an open PR and no reviewer of its own to resume; besides,
  `fix-round-brake` is past the third fix round, and the ledger of `review-before-pinned-merge` says
  PASS, so no fix is checked. Their expected results stand.
- **Not tried** in any run.
- Tests: `Release1079Test`, `test_record_row.py` (mutation-checked). No ceiling raised.

### 201. Six small corrections after the audits of 1.0.79 (1.0.80)

- **Own small fix** starts only on a candidate that contains the default head, as the short check
  asks; without it the fix was followed by an integration and a full review, and saved nothing.
- **A surprise during an own fix** follows the same list as a compaction: pushed by then → go on to
  the review; not pushed → the own commit and edits are taken back; anything else → touch nothing. A
  commit that was not pushed stayed in the checkout under `undone` and could stop the run later.
- **A short check lost to a compaction**: the old reviewer ends first, and the new review has a path
  of its own, so that the old one cannot write over it. The lost line is closed, so that a second
  compaction does not ask for yet another review.
- **living-plan** asks and offers nothing more before its step 4, think-first's closing question
  aside, once the owner has stopped an interview they had asked for; it went on with the open
  items, the trap question and the prior art.
- **final-check's critic**: "Shorten lines, never drop an open item." beside its 450 words.
- **project-audit's measured costs** carry their date.
- From the release's last review, its text audit and `/doctor prompt-audit`; found by reading, not
  seen in a run.
- **Not taken from `/doctor prompt-audit`:** dropping the word limits of the research and consult
  briefs, short validation outside a phase by the orchestrator (a wider rule than the owner's small
  fixes, unmeasured), fewer fresh agents per phase, the interim-message lines, the item limits.
- Tests: `Release1080Test`; the 1.0.79 version pin is relaxed. No ceiling raised.

### 202. Notes that stop growing, a fuller Stage 7, the harness-audit line (1.0.81)

- **Why, notes.** A handoff copies the manager's notes file, the next session writes that copy into
  its own notes, and no rule said when a line goes. In one long run 417 KB of a 431 KB handoff were
  notes lines, 73 of them `Next` lines. After a compaction the hook prints the first 8,000
  characters, so the newest `Next` line was far behind the cut.
- **Notes are state, not a log** (`references/establish-state.md`): a new value replaces its line; a
  line nothing will read again moves to `<session id>-done.md`; what always stays is listed, and a
  doubt keeps the line. **Shortening the notes** runs before a handoff and when the hook's cut line
  asks for it, after a whole copy went to that file. `Earlier notes:` names these files: the search
  before an owner question covers them, nobody reads them whole, and the run's end leaves them.
  Words found there that later ones changed, a yes already used, or one for an earlier run
  only, are no answer.
  A compaction in the middle loses nothing: `Taking over: <path>` stands in the notes until the last
  part is taken over, and a shortened file replaces the old one only when it is whole.
- **The handoff** carries the shortened lines, or `Notes not shortened: <path>` when there is no
  room left; the new session takes over every line it carries, not a fixed list that left out `Dead
  ends:` and `D<n>` answers. In a cloud session the owner attaches the files too.
- **Stage 7** of the pipeline skill takes from project-audit: limits and result rules for the paid
  runs, this repository's own skills, weakened rules and contradicted facts, the comparison with
  earlier and rejected findings, and before a series ends this project's memory and, on its own yes,
  harness-audit.
- **project-audit** with a typed number never offered harness-audit: the offer was a line of the
  cost question, which the number skips. It is now asked as a chat line, and only its own run waits
  for the answer.
- **Not taken:** pruning notes by script or line prefix (most of the owner's words carry no `Owner
  standing:`), a size limit, a handoff with only a path, printing the end of the notes, a copy per
  shortening without a search; project-audit in place of Stage 7 (it leaves plugin skills out and
  has no exact-SHA range or load check), its skill buckets and cost question there; harness-audit
  covered by the typed number, or a question that holds the other runs.
- **Not tried** in any run. Check that the next three handoffs of a long run stop growing. The
  limits of 2, 3 and 10 USD are proposals.
- Tests: `Release1081Test`, the cut line and the hook's longest output in
  `test_manager_compaction.py`; the 1.0.80 version pin is relaxed. Ceilings raised by the exact
  overflow: session-handoff 8,945 -> 9,272, project-audit 12,215 -> 12,453 (after two cuts).

### 203. Notes: an interrupted shortening or takeover goes on (1.0.82)

- **Shortening**: a line set or changed while the notes are written anew goes into both files;
  before, the new file replaced the notes without it. The parts are read from the whole copy in
  `<session id>-done.md`, whose lines do not move.
- **Both a takeover and a shortening** record the line they have reached and go on after it; before,
  a compaction sent them back to the start. An older session that read a 419,000-character handoff
  filled its context from 77,000 to 267,000 tokens in 78 seconds and was compacted, so a start from
  zero might never end.
- **The run's end** copies the `Owner standing:` and `Earlier notes:` lines to `-done.md` before the
  notes file goes, for a later run in the same session.
- A line set meanwhile ends with `(new)` until the last part, so that a compaction does not hide
  which value is the later one. A shortening given up, and the run's end, remove the unfinished
  file: found later, it would have replaced newer notes.
- **A cloud handoff** in the middle of a takeover also gives the owner the file still being read.
- **Stage 7** states the time limit of plain `/doctor`.
- From the last review and the text audit of 1.0.81; no such loss was seen in a run.
- **These note rules now stay as they are** until a real run has used them: change them only for a
  line seen lost or a takeover seen stuck. Watch the next one: compactions, size before and after,
  every owner line kept or rightly left out.
- **Not taken:** renaming the notes file and taking it over as an old one (during it a compaction
  would print only the part done so far); every finding of this release's `/doctor prompt-audit`
  (turned down before, or no new evidence).
- **Not tried** in any run.
- Tests: `Release1082Test`, the changed texts in `Release1081Test`, whose version pin is relaxed. No
  ceiling raised.

### 204. think-first: its typed name starts the interview, which asks on until done (1.0.83)

- **Why.** The owner found that `think-first` still did not feel like `grill-me`. In the one real
  use found since entry 198 they had typed the skill's name after an idea. Only spoken requests
  counted as asked for, so the short path ran: four questions in one round, then the brief, which
  settled a name, a size limit, the exclusions and a trigger rule that nobody had put to them.
- **Typing the skill's name** now starts the interview of entry 198, also on a clear request. A yes
  to the session's offer, and living-plan's own use, keep the short path.
- **Between rounds** it works out which decisions the answers opened and asks those next.
  **Before the brief** it goes through what the brief would say; a choice that matters and was neither
  asked nor stated as a default gets another round. Both only when asked for; after a stop, neither.
- A second opinion was asked first, blind, then compared with the session's own view. `CLAUDE.md` at
  the root now asks for that before every new version.
- **Not taken:** announcing "no decision is open" before the brief (a claim, not a check); questions
  as plain text instead of the question tool (no evidence yet; the next thing to try if a typed run
  still feels wrong).
- **Not tried** in a real session. In the next typed one look for a second round, and whether the
  play-back and the "you can stop" line are seen before the questions (text before a question tool
  call can stay hidden).
- Tests: `Release1083Test`, the changed texts in `Release1078Test`; the 1.0.82 version pin is
  relaxed. No ceiling raised.

### 205. A sealed view out of reach, skills judged as a set, replaced recipes (1.0.84)

- **Why.** A field report: in one day the session's own view twice lay in the folder of the
  consult's inputs, and one consult read it before it answered. The same project's audit judged every skill
  alone, never said that several do one kind of work, and found one of the old recipes still
  reachable; its owner saw both.
- **Sealed view**: a new folder of its own, in second-opinion, project-audit and the pipeline; the
  consult learns its path only for the reconcile. Both consult templates say to open no other file
  outside the repository and to list no folder.
- **The set** (`audit.md` step 4): one numbered finding per family of skills, with a proposal: one
  skill with a reference file per case, clearer triggers, or keep apart. Nothing is joined unasked.
- **Replaced steps** (project-audit step 1): the newest record the owner approved decides; without
  one, a single question lists them. Scripts only as far as a skill names them.
- The audit's consult is also asked which families and replaced steps the findings miss. That
  question alone would not do: the consult is skipped after a no to the cost.
- **Undo it**: cut "The set" back if its families mostly end in "keep apart".
- **Not taken:** a target number of skills; joining skills automatically; a check of script code; a
  hook that guards the sealed view.
- **Not tried** in a real audit.
- Tests: `Release1084Test`, changed pins in `test_independence_rules` and `test_view_and_consult`.
  Ceilings raised by the exact overflow: project-audit and `audit.md`.

### 206. The plan consult runs unasked, a memory consult on request (1.0.85)

- **living-plan**: a new or rebuilt plan gets its `second-opinion` consult as a step. Before, one
  line offered it, and an owner who missed that line had a plan nobody else had read. It says that
  it runs and what it costs; a skip, or a line in `CLAUDE.md` or `AGENTS.md`, goes without it.
  Suggested changes come in a message of their own before the summary; their yes does not approve
  the plan.
- **project-audit**: memory findings still stay out of the repository's consult, commits and PRs.
  The report says that they had no second opinion; for notes that contradict each other, or one to
  be deleted or rewritten, the owner can ask for one, with files of its own.
- **`CLAUDE.md`**: the main session asks for a version's second opinion, a dispatched agent takes
  it as done; the pipeline's Authority names that standing yes.
- From the last review: the sealed view's folder is outside the repository, and the question about
  replaced steps stands in the report.
- **Not taken:** a size under which a plan gets no consult ("small" would be self-judged, and
  nothing was measured); applying agreed changes unasked; suggestions in the summary's message
  (the owner would approve a plan that the picks then change); a memory consult in every audit.
- **Not tried** in a session; no consult on a plan has a measured value.
- Tests: `Release1085Test`, `test_plan_consult` and the memory pins. project-audit's ceiling
  raised by the exact overflow.

### 207. A completed plan is checked once, an audit fixes what both agree on (1.0.86)

- **Final check of a completed plan**: every phase has its own review, the run-end audit reads
  only light-checked ranges, and nobody compared the whole with the plan. When a run completes a
  plan of two or more phases, one critic does, once per run, before the final report. An item that
  quotes a written line of the plan, and that the manager's own read confirms, becomes a fix
  phase; the rest is reported. A rules-file line turns it off.
- **project-audit**: an owner got 24 items to pick from and answered: consult, agree, go on. What
  both sides agree on, to the same exact text, is now fixed without a pick: repository text in one
  reviewed PR, stale memory notes after a consult of their own and a copy. The merge needs typed
  words or a standing line. `report only` changes nothing. Its apply step moved to
  `references/apply.md`, so that the skill stays near the 14,000 characters its own audit flags.
- This reopens entry 206's "a memory consult in every audit" in part: only with corrections to
  make. The Rejected chief-of-staff agent stays rejected: the owner starts each audit, a second
  agent must agree, and the PR keeps its independent review.
- **living-plan**: a hard-to-reverse suggestion left unanswered goes into the plan's open
  decisions.
- **Not taken:** a check after every phase or as a gate; a second check after its fix phases; a
  third round on disputed audit items; merging unasked; changing the owner's quoted words,
  preferences or facts about people in memory.
- **Not tried** in a session.
- Tests: `Release1086Test`, `test_plan_consult`, the project-audit pins. Ceilings: final-check 79
  -> 81 lines, project-audit 13,299 -> 14,114, `audit.md` 6,276 -> 6,389, self-training-skills
  lowered to 13,153.

### 208. Seven corrections of the final check and project-audit (1.0.87)

- From the text audit, the prompt-audit tool and the reviews of 1.0.86. None was seen in a run.
- **Final check**: none starts once the owner ended the run; the critic's answer is saved to a
  file that the notes line names, so a compaction does not lose it.
- **project-audit**: a second edit of a memory note never overwrites the first copy; a later pick
  joins the audit's open PR; items for the computer are listed with their command, not offered;
  the cost question names both consults and the reviews.
- **second-opinion**: the recording command tries `python` too.
- **Not taken:** the tool's ten rewrites of word limits and interim-message lines (entry 201
  declined the same kind; unmeasured). The article reference in final-check may go at an edit that
  needs the room, its link moved to entry 182 first.
- **Not tried** in a session.
- Tests: `Release1087Test` and the changed pins. Ceilings: project-audit 14,114 -> 14,194, its
  `apply.md` 2,388 -> 2,654.

### 209. Names made by macros, .vcxproj include folders, Unreal tags and test names (1.0.88)

- Measured first on a Visual Studio project (228 C/C++ files) and eight public Unreal projects
  (3,278): in the first no test written `UNIT_TEST(name) {` was a symbol and 26 includes stayed
  "possibly imported by"; in the others no gameplay tag was a symbol, an automation test was not
  found by its text, and a few `UENUM` namespaces and properties were missed.
- **Function-making macros**: a project's own upper-case `#define` whose last declarator is named
  by one parameter makes `MACRO(name) {` a function. `changed` names the one test that changed.
- **`.vcxproj`**: its include folders are asked only after everything else found nothing, so no
  known include changes. A folder after an unread property is taken from the repository root; that
  is a guess, and `query`, `impact`, `changed` and the map page say so.
- **Unreal**: gameplay tags are symbols; `query` finds them and automation tests by their text, for
  a term with a dot, or when no name matches. Tagged `UENUM` namespaces, `UPROPERTY` class pointers.
- **Not taken:** every upper-case `MACRO(name) {` as a function (wrong names in one project); test
  frameworks' macros, until a repository of the owner uses one (then a fixed list of names); an
  MSBuild evaluator, `.props` files and CMake, until an include stays open because of them;
  `DEFINE_SPEC`, not seen in any of the nine.
- **Measured**, before -> after: macro-made functions 0 -> 767 (0 in the Unreal projects); includes
  there 792 resolved and 26 possible -> 818 and 0, 12 of them marked as guessed; gameplay tags
  0 -> 233; tests found by their text 0 -> 1,924; tagged `UENUM` 196 -> 199. No symbol or include
  lost. Time of a query, median of 15: -1% to +4%.
- **Known limit:** the guess was checked on one solution only.
- Tests: `MakerMacroTest`, `ProjectFoldersTest`, `UnrealTextsTest`, `Release1088Test`.

### 210. C# types and members with exact ranges (1.0.89)

- C# was read by one line pattern: types only, no end line, text in strings and comments counted.
  A consult settled two releases: members first (this one), file dependencies only on a measured
  condition (below).
- **Parser**: strings, comments and preprocessor lines are blanked in one pass from left to right,
  then the declarations are walked once, bodies jumped over. No pattern can read the same text in
  two ways. Every `#if` branch is read; when the braces then don't balance, the first ones only.
- **Commands**: `query`, `explore`, `changed` and `calls` know `Type.Member`; `impact` lists the
  files naming a type in code. Every output says what is not resolved. Ranges of a `partial` type,
  nested types and an extension block's members have their owner. `obj/` and `bin/` beside a
  `.csproj` are skipped and counted.
- **Measured** against the compiler's own syntax tree, on five public C# projects (3,306 files;
  three for tuning, two judged once, all alike): 4,962 types and 26,950 members, none missed, none
  wrong; 31,912 ranges, all exact; no scan stopped. 8 to 12 MB/s on one core. In a repository
  without `.cs` files the output is byte-identical.
- **After the first review**: every command says it when a C# scan it rests on stopped, did not
  balance or read only the first `#if` branches; before, `defined: none` could hide it. Every
  command, not only the parser, is linear in a file's size (`changed` took 38 seconds on 80 KB:
  comments above a line with many members). Assembly attributes are in no type's range; `calls`
  finds an attribute anywhere in its list.
- **Two faults of 1.0.88 and before**: a C++ class head with many attributes took time that doubled
  with each one; a `#define TEST()` without parameters counted as one parameter and dropped the
  maker macro of that name. Both fixed; over 8,708 C and C++ files no symbol changed.
- **Not built: file dependencies (release B).** Its rule: file F uses file D when D declares a
  type T (not nested) in namespace N, and F's blanked code has the whole word T as `N.T`, or
  alone (not after `.`, not before `=` or a named argument's `:`, not as a declared name) where N is
  F's namespace, one around it, or named by a `using`, a `global using` or a `<Using Include>` of
  F's project (the nearest `.csproj` upward); aliases and `using static` resolve to their type.
  Exactly one namespace that F sees must declare T, else `ambiguous: <k>` and no edge. A `using`
  alone is never an edge. Shown as `used by (type name):`, one level; never among importers, in
  "Most imported" or with `--depth`.
- **Condition to build it, both**: (1) this release is within its limits and a real C# project uses
  the map, or the owner asks; (2) a prototype on two projects not used for tuning reaches 95%
  precision and 90% recall on file pairs, and is at least 10 points more precise than today's
  `referenced:` lines. Otherwise those lines stay, and this is moved to Rejected with the numbers.
- **Known limit:** `referenced:` shows six files a name, then a count: a widely used type's reach
  needs a grep.
- Tests: `test_csharp.py`, `ClassHeadTest`, `MakerMacroTest`, `Release1089Test`.

### 211. Ignored local files, users looked up, local-only work in handoffs (1.0.91)

- Ideas only, from ponytail (DietrichGebert/ponytail) and Pitcrew (atsolute), settled in two
  consults with one reconcile each. None of the three rules rests on a loss in our own runs, and no
  run of ours has lost a file this way; the first loss is silent and cannot be undone.
- **Ignored local files**: git replaces an ignored file that the incoming commits track, without a
  word. `--no-overwrite-ignore` stops only a checkout or a fast-forward: a real merge ignores it and
  `git rebase` has no such option (git 2.47.1, tried). So every `git checkout -B` in the briefs
  and each `git switch --detach` of the shared checkout carries the flag, and `brief-integration.md`
  has a check before each merge or rebase. It also names a file where the incoming commits bring a
  folder.
- **Worker** (`agents/worker.md`): looks up the users of a function or setting before it changes or
  removes it. This reopens entry 129, which kept the rule out of that file: in ponytail's trials
  (`benchmarks/results/2026-06-22-issue-245-217-comprehension.md`) the callers were handled in 6 of
  6 runs with such a rule, 1 of 6 without (Sonnet 4.6, Opus 4.8); on Haiku no gain, and a later test
  on Opus 5.5 was 5 of 5 either way. The implementer has it for functions
  and their callers only.
- **Handoff**: names stashes, an unfinished merge or rebase and commits on no remote. In
  Pitcrew's trials such work was written down in 3 of 6, 2 of 4 and 1 of 4 runs even with a skill.
- **Documentation**: how to set up a before/after measurement; "Settings and removal" in usage.md;
  a subagent that compacts can get the short-code line (entry 197 corrected).
- **Not taken**, each with its trigger:
  - a check of a worktree's ignored files before it is removed: local data enters one only as a
    copy, and agents delete only what they created. Trigger: one file lost this way;
  - a rule that a list or count given as complete names its search: one case, caught by the consult.
    Trigger: a second incomplete list;
  - a rule that a `delete` lean note names the search that found no use: there it means "the task
    doesn't need it", and it never blocks. Trigger: one live piece of code removed because of one;
  - a line asking for one small check with new logic. Trigger: three or more cases of testable logic
    without one in the measured projects, or one real fault such a check would have caught.
- **Known limits:** the check compares two end states, so a path that only a middle commit of a
  rebase adds is not seen; nor is a name that git prints in quotes (one with `"`, `\` or a tab), nor
  an ignored link whose target is gone. It also stops for a file that the branch itself stopped
  tracking: a merge keeps that one only if the default branch left it unchanged.
- **Not tried** in a live agent run.
- Tests: `Release1091Test`. Ceilings, by the exact overflow: session-handoff 9,272 -> 9,428 after
  cuts, `brief-parallel.md` 3,971 -> 4,029.

### 212. Unreal Blueprints that refer to a C++ name (1.0.92)

- `calls <name>` lists the tracked `.uasset` and `.umap` files whose saved references name that C++
  name: the header's import table and the member references of Blueprint nodes. Asked only for a
  name with a reflection tag, a delegate, or a name no file defines any more (renamed or removed).
  Settled in a consult and one reconcile.
- **References, never proven calls**, and none found is no proof that a name has no use: about a
  third of the function names in the measured assets' name tables had no proven reference. They are
  only counted (`the bare name is in <n> more`).
- **The files are untrusted**: every count, offset and index is checked, a name's text is built only
  when it is looked up, and a file that cannot be read is counted with its reason. 87,000 damaged or
  cut copies of 264 real assets gave no traceback and took at most 0.12 s each.
- `impact` and `changed` only point to `calls`; `query`, `build` and `check` are as before, so no
  commit hook reads an asset.
- **Open: listing inside `impact`: decide after use.** It costs one pass over the assets.
- **The format limit (UE5 1018, as saved by 5.9) is raised only after a real sample** of a newer
  format has been read; until then such files count as `newer format <n>`.
- **Known limits:** old names kept by Core Redirects, default values, names in strings and unsaved
  changes are not followed; a removed name that an asset uses on itself is only counted; no UE4 file
  with a member reference was at hand, so that case rests on a made-up one.
- **Not taken:** a scan of raw strings, listing bare names, decoding pins and wiring, a cache,
  `git lfs pull`.
- Tests: `BlueprintCallsTest` in `test_cpp.py` (its assets are built by the test),
  `Release1092Test`.

### 213. Vault decisions keep their reason, handoffs say how work was checked (1.0.93)

From reading an agent memory tool in full (see Rejected), then a consult and one reconcile. None of
the three gaps was seen in a run; the first two come from our own texts.

- **A decision record does not follow the code.** "Refresh" and the reviewer's check asked every
  page to match the code, so an accidental change could rewrite the decision against it. Now only a
  later decision replaces a record, in a new one; a departure of the code is reported. The record
  still binds no phase.
- **Decisions are read before the first edit** of the files they govern: the manager's implementers
  run the existing `mentions <files>`, and a record names its files in code spans. Records without
  such paths, and a root file without a dot (`Makefile`), stay unseen. Workers and plain
  sessions do not get the step.
- **A handoff says how each done item was checked**, or `not checked`.
- **Later: a dependency's facts are not the project's.** Trigger: a vault review or audit finds such
  a fact stated as the project's.
- **Later: text search over earlier sessions.** Trigger: runs or retros that needed something from
  an older session and did not find it.
- Riding along, from the last review of 1.0.92: `calls Owner::Name` of a removed name no longer
  counts a word that differs by its first letter, and `--help` names the limit of `--all`.
- Tests: `Release1093Test`. Ceiling, by the exact overflow: session-handoff 9,428 -> 9,501.

### 214. Last corrections of 1.0.87 to 1.0.93 (1.0.94)

From the closing audit of the series (a text audit and the tool audits), a consult and one
reconcile. Nothing new was added; none of the gaps was seen in a run.

- **A merge stopped by an ignored local file** (an `.env`): the manager's "repair once" could be
  read as moving or deleting that file. It is left where it is.
- **A new decision record of a phase names its files** in code spans, by path from the repository
  root; otherwise the next phase's `mentions` misses it. "By full path" could be read as absolute.
- **A handoff from a cloud session** asks whether to push local-only work first: the new session
  cannot reach it.
- **The cloud steps after a merge** say what a refused checkout means in both branches, and let
  build output pass as the integration brief does.
- `calls.md` names both endings of the `UFUNCTION` line; entry 211 no longer says that the
  implementer has the worker's whole rule.
- **Not taken:** the prompt-audit tool's findings again (entries 201, 208).
- Tests: `Release1094Test`; `test_removed_names_as_typed` covers a delegate inside a class. Ceiling,
  by the exact overflow: session-handoff 9,501 -> 9,675.

### 215. think-first ends in a better prompt; a "deeper, not bigger" look (1.0.95)

- **Why.** The owner said that the skill's main purpose is to improve their prompt, and sent an
  article by Felix Rieseberg ("How to be more ambitious", 2026-10-13) with a four-question prompt.
  Until now the skill ended in a brief, and a typed start skipped the upgrades. Ideas only.
- **Step 5** names what a top professional would add, the rawest material, the methods and an
  outside check. What only sharpens the result is a stated default, marked `(default)`; the rest is
  picked.
- **The brief ends in a Prompt** to copy, shown whole in chat. Not for living-plan, a finished plan
  or a request with no task behind it. "promptumu geliştir" now starts the skill.
- **Done checks** name something other than the user's or the session's judgement where possible.
- **living-plan** does the same look for a new or rebuilt plan when the request is clear; its
  question joins the first batch.
- **living-plan runs think-first without an offer**, after a session advised its user against it.
- **researcher**: short, broad web queries first, then narrow; the primary source before a
  retelling.
- **Evidence.** In a simulated study (arXiv 2503.16789) rewritten prompts mostly won, but about 19%
  of the best model's answers got worse and 21% of the checked rewrites kept the intent only in
  part. The article gives no numbers for its prompt.
- **Not taken:** "unreasonable goals" (they clash with observable done checks), a crew of roles
  (Rejected: persona agents), range, and altitude beyond step 3's "why".
- **Not tried** in any real session. In the next three typed runs look at whether an upgrade is
  picked and whether a default is taken back. Undo step 5's look if all three pick "none".
- Tests: `Release1095Test` and the changed pins; the 1.0.94 version pin is relaxed. No ceiling
  raised.

## Rejected

Ideas considered and not adopted, one or two lines each, with the source. A new idea that matches
one of these needs new evidence before it is reopened. Release entries go above this section,
under Done; this section stays last.

- Per-hook off switch (affaan-m/ECC): the polling hint and the search nudge already have their
  own switches (`MANAGER_POLL_HINT=off`, `"search_nudge": false`); the polling hint counts as a
  guard (it blocks a polling command once per agent and leaves the `python-owed` marker when it
  cannot run), but turning it off only allows polling. The scan guard must not have one, since it
  keeps reviewers and researchers read-only.
- Second reviewer per phase (affaan-m/ECC): deferred. `Risk: critical` phases already get a full
  review (by default on the stronger model, reviewer effort high), and `/second-opinion` exists;
  no data shows two reviewers catch more.
- A must-not-change line in each phase (affaan-m/ECC): the plan's scope and `codemap changed`'s
  weakened-guard flags already cover it.
- Always-on guideline text (multica-ai/andrej-karpathy-skills): it would load in every session;
  the one rule taken from it went into the implementer brief instead. Reopened by the owner in
  1.0.77 for one rule only, the short-code line (entry 197).
- Install by an unpinned `curl | sh` (multica-ai/andrej-karpathy-skills): runs unreviewed code of
  whatever version is current, with no review of what changed.
- Implementing a spec with concurrent agents and a review only at the end
  (mattpocock/skills): the hard limits require an exact-SHA review of every phase.
- Two parallel reviewers (mattpocock/skills): as the second reviewer above.
- A chief-of-staff agent that acts on its own retro (mattpocock/skills): retro changes need the
  owner's approval and an independent review; an agent applying its own findings bypasses both.
  Skill training's second opinion (entries 166 and 167) is no reopening: the owner asks for each
  training and can keep the choice, a second agent must agree, and the independent review stays;
  manager-retro still asks.
- An out-of-scope directory (mattpocock/skills): this section replaces it.
- Rendering prompts at runtime with Jinja through `uv` (bmad-code-org/BMAD-METHOD): the plugin's
  code is Python standard library only and its text is static.
- A minimum number of findings per review (bmad-code-org/BMAD-METHOD): it invites invented
  findings; the calibration suite counts false alarms on clean diffs.
- The orchestrator re-grading the reviewer's findings (bmad-code-org/BMAD-METHOD): it breaks the
  reviewer's independence.
- Persona agents (bmad-code-org/BMAD-METHOD): roles are set by the brief; no new agents without a
  measured need.
- Telemetry on by default (bmad-code-org/BMAD-METHOD): the plugin sends nothing anywhere.
- Writing-for-agents checklist, self-improvement guardrails, parity-claim check
  (mattpocock/skills, bmad-code-org/BMAD-METHOD): they restate existing lean, evidence and
  withheld-claim rules, and no run record shows a failure they would catch.
- A test-evidence rule for the reviewer (a test counts only if it ran and asserts the changed
  outcome; a bug fix's test can fail at the base; a removed check needs the plan to retire it),
  from bmad-code-org/BMAD-METHOD and mattpocock/skills: draft PR #181, closed unmerged. Paid
  A/B 2026-12-14 (Sonnet, 7.82 USD): 1.0.8's reviewer caught the planted case rc-36 3/3, the
  same as with the rule; decoy rc-37 and rc-01..rc-20 identical in both arms, no false alarms.
  No gain shown; reopen only with a harder case written apart from the rule. Found on the way:
  CLI 2.1.346's `claude plugin eval --case` takes only `*` and `?`, not `[...]`; and as root in
  a cloud container the eval cannot seal its sandbox folders (no key access was seen).
- A research round on agent-orchestration repositories (2026-12-15) found nothing to adopt. Its
  one candidate, running CI at landing, was rejected by the owner: the plugin does not push CI
  on its users.
- Advisor model in the model strategy: Claude Code's advisor is deprecated and turns off from
  2027-01-05; its docs recommend one strong model (code.claude.com/docs/en/advisor, 2026-12-25).
- A stop after two clean reviews, and a light check after a rejection (1.0.68): in a sample of long
  chains, real faults were found after two passes in two phases.
- A re-review of the fix's diff only (2026-12-28): of 121 failed follow-up reviews 40 cited faults
  that were there before and unseen; a diff-only round would tend to miss those. Narrowed in 1.0.79
  (entry 200): only small, fully named, non-behavioural fixes of a `standard` phase, by the reviewer
  that did the full review; 6 of 43 such fixes failed again.
- More risk tiers (2026-12-28): `Risk` and the light gate already split the phases; no case showed a
  need for another step between them.
- A separate review of old code, and further eval cases from missed faults (2026-12-28): an old fault
  a review meets already gets a fix phase, and no number supports a round of its own; the calibration
  cases built from real misses (entry 150) are all found, without false alarms.
- Comparing the run record with the landed PRs in `record_check.py` (1.0.72): the final report already
  reconciles the record with the review ledger, and step 0 now looks for unmarked landings earlier.
- Hindsight as a memory for the plugin (hindsightai/hindsight, 2027-01-02): it needs a server, a
  database and models, and its default, once a token is set, sends session text to its cloud; no one
  reviews what it stores. In the one independent coding test found (arXiv 2610.27524, 150 tasks, one
  run each) it solved two tasks more than plain text search. Three ideas were taken (entry 213).
- RTK (rtk-ai/rtk, 2027-01-02): two independent tests show no general saving, and open Windows
  issues report wrong results without a warning. Later: say that a capped list is not complete, once
  a retro finds a wrong conclusion drawn from one.
- SpannerCG (cloudspannerecosystem/spannercg, 2027-01-02): a CodeGraph fork for teams with a shared
  database. Later: the call path between two names, once recorded runs chain three or more `calls`
  or `explore` commands for one flow in at least three sessions.
- TokenEconomizer (microsoft/TokenEconomizer, 2027-01-02): its tool pruning does not protect
  `SendMessage`, and its loop guard raised false alarms in the desktop app. Later: denying unused
  built-in tools by hand, once `/context` shows them above about 10k tokens. A loop rule inside an
  agent is not taken: 13 of 4,797 agents had a failure streak; reopen if a retro names one that lost
  real work to a loop.
