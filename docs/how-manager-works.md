# How `manager` works

Back to the [README](../README.md). Moved from the README; the text is unchanged
apart from link paths, the repository name and headings moved up one level.

The main session becomes a thin orchestrator that runs the plan one phase per PR:

1. a fresh **implementer** subagent implements the phase and opens a PR;
2. a fresh, independent **reviewer** subagent reviews that PR at its exact head SHA, running
   every required validation itself in one background script while it reads the diff by path;
3. on CHANGES REQUIRED, the same implementer fixes (until it rotates, below), or the manager itself
   for a small, fully named fix (**Own small fix**, below), and a new reviewer re-reviews, or the
   same one for a small fix (**Short check**, below);
4. on PASS, the manager merges, pinned to the reviewed commit, and moves to the next phase. If the
   default branch moved and the candidate doesn't contain it, the candidate is integrated,
   re-validated and re-reviewed first; only a reviewed tree lands.

Limits that keep a run's tokens down (the thresholds are design choices still to be checked
against run records, not measurements):

- **Fix rounds:** at most 5 per phase by default (a plan's or project's own limit wins); only rounds
  after a CHANGES REQUIRED review count, retry rounds included. At the third round, and when two
  reviews in a row report the same blockers while rounds are left, the manager asks whether the
  approach is wrong rather than the last attempt. "The same blockers" is exact, not a prose
  comparison: the re-reviewer, given the previous blockers by number, marks each one `still present
  as B<k>` (its own blocker for that defect), and the brake trips when all are still present and
  they cover all of its blockers. An owner decision that unblocks a phase a brake had stopped
  restarts that phase's counts. Since 1.0.68 a phase that such a brake stops first gets one
  read-only consult from a reviewer new to it (why it did not pass, which way out is best), then one
  question to you in plain words; landing with an open blocker is never an option.
- **Integration rounds** (bringing a candidate up to a default branch that moved): at most 5 per
  phase, counted separately (a plan's or project's limit on review attempts wins); a 6th needed
  blocks the phase as "default branch moving faster than the phase can land", with no consult. The
  review-ledger marks these rounds `INTEGRATE`, so the two counts stay apart.
- **Short reviewer return (0.9.56):** the reviewer writes its full review to a file under
  `~/.claude/manager-runs/notes/` named by run, phase, round and SHA (the manager keeps the path in
  its notes) and returns only the verdict, both SHAs, each validation command with its exit code,
  `Checkout untouched`, a one-line `Not checked`, the blocker titles and the path. Since 0.9.67
  the full review lists each acceptance criterion `met` / `not met` with its evidence (file:line,
  test name, or a command and its output line); one it could not check goes under `Not checked`,
  never silently met, and `Blockers: none` is a normal result. A fix round
  reads the full blockers from the file; a later reviewer gets the titles only and never opens
  another review file. A manual review answers the same way unless its dispatch names its own
  answer form; when the write fails the reviewer returns the full review. The file is written
  with a quoted heredoc whose delimiter is `END_` and the reviewed SHA (`<<'END_<candidate-SHA>'`),
  so nothing in the review expands and no review line can end it early.
- **Rotation:** `subagent_tokens`, the figure the Agent tool reports, is an agent's context size
  at its last request, not cumulative usage. A subagent's prompt cache lasts 5 minutes by default
  (1 hour for the worker and implementer since 0.9.67, when Claude Code honours it), so resuming an
  implementer later than that re-writes its whole context, while a fresh one pays only its start.
  At a round boundary the next round therefore goes to a fresh implementer when the current one's
  context is about 150k or more, or above about 100k with its last return older than that cache
  lifetime (1 hour only when its last request wrote a 1-hour cache). The fresh one gets the PR,
  the blockers and the SHAs in its dispatch, never a transcript; while the cache is still warm the
  old one first writes
  a short `Handoff:` note (branch, candidate SHA, blockers fixed and open, next step). Round
  counts no longer trigger it. The numbers behind the two thresholds are in `docs/TODO.md`
  (item 11).
- **Own small fix (1.0.79):** the manager makes a fix round itself, without an agent, only when the
  review names place and change for every blocker, none needs a reproduction or a new test, and the
  fix is at most 20 added + deleted lines in 2 files of a `Risk: standard` phase (never a migration,
  dependency, lockfile, CI, security or project rules file, nothing under `.claude/`), and the
  candidate contains the default head. Never as the third or a later fix round, nor right after one
  of its own. Two notes lines, before the edit and after the push or undo, tell a compacted session
  which one is unfinished. It counts as a fix round, and its result is reviewed at its exact SHA, by
  a new reviewer or a **Short check**.
- **Short check (1.0.79):** the reviewer that refused a candidate may check the fix itself, in place
  of a new full review: `Risk: standard`, place and change named for every blocker, none needs a
  reproduction or a new test, at most 20 added + deleted lines in 2 files only at those places (map pages not counted), no
  file an **Own small fix** excludes, same base, the default head contained, not the third or a
  later fix round, and its context small or warm enough to resume. It reads the fix and what it
  touches, runs the whole required validation at the new candidate and gives a verdict for that SHA;
  it may answer `FULL REVIEW` instead. Only once after a full review: when it refuses, the next
  review is a full one by a new reviewer.
- **Series mode:** up to 3 ready, independent, same-shape `standard` phases may run on one
  implementer one after another, each from the default head on its own branch and PR. Every PR
  still gets its own fresh reviewer, exact-SHA verdict and landing, never one verdict for several.
  The series stops at a rotation, a blocked phase, an owner decision or a phase the owner wants now.
- **Size-only re-split (1.0.28):** an implementer that returns `BLOCKED` only because its phase is
  too big for one PR gets one re-dispatch that splits the same phase into sequential steps within
  its existing acceptance, as commits on the same branch and PR (a fresh implementer per step when
  context runs low); the PR is reviewed once on the full acceptance, and a second such `BLOCKED`
  marks the phase blocked. Since 1.0.29 a step's return goes to the next step without review, and
  a fresh step implementer gets no `Fix round` field, the same Ruling, and `Handoff` per the
  rotation's cache rule. Since 1.0.32 the working-notes line `<phase>: re-split step <k> of <n>`
  (written as step 0 at the re-split, with the step list) is updated at each step's return, so
  an open PR found before the last step resumes with the next step instead of a review. Since
  1.0.34 each step's last commit message also carries its `step <k> of <n> done` line and the
  step list, so a resume without that notes line, or with a stale one, reads them from the PR.
- **Batched phases (0.9.42):** tiny changes (copy, markup, a one-line fix) are never a phase of
  their own; the plan folds them into the next phase in the same area or into one batched phase.
  During a run the manager may merge up to 3 not-started, ready, consecutive, independent phases of
  the same area and `Risk:` level, expected to be small, into one batched PR. The phases keep their
  ids, both agents read each listed phase, and the PR marks them all done with one change-log line,
  both given in the dispatch's `Plan records`; unlike series mode, the batch is one PR that lands on
  one review or the light gate.
- **Parallel phases (0.9.53):** only when the owner asks, after a one-line note that parallel phases can
  shorten wall-clock time but cost more tokens (each landing makes the others integrate again). At
  most 3 ready phases at once, each in its own clone or worktree, with non-overlapping path lists,
  each a normal implementer dispatch with `Parallel: yes` (both briefs then read
  `brief-parallel.md`). Phase PRs leave the plan alone; their statuses collect, unreviewed, in one
  open plan-only PR, and a merged phase counts as done for scheduling. Since 1.0.72 that PR also
  takes the rows for work the owner asks for mid-run, in sequential runs too. It is reviewed and
  landed as a whole when a waiting row is next to start (at once if the owner wants it now), 5 rows
  wait, 3 landed phases are not marked in the plan, or the run or its parallel phases end; no work
  starts from a row before it lands. Since 1.0.73 a ready phase the owner wants now goes before the
  usual order, without interrupting an open phase; and when the owner ends the run, nothing more
  starts or lands: what waits stays in its file, the final report names it, and a new session looks
  for it.
  What arrives while it is in review waits in the specification file of the next one, opened right
  after the landing. After an integration by merge, a **clean
  integration** (merge integrations only: one merge commit on the reviewed head, `git rev-list
  --first-parent --count` 1, its tree equal to `git merge-tree --write-tree` of the default head and
  the reviewed SHA, generated code-map pages aside, and green validation) replaces the fresh review;
  it joins the light range. Each phase PR rebuilds its own code-map pages. Since 0.9.54, when the
  full validation on the merged tree fails, the implementer may add fix commits after the merge;
  they forfeit the clean integration, so that candidate gets a fresh review. Since 1.0.55 the
  rules live in their own file (`references/parallel.md`), read only while the mode is on. A number
  of agents the owner gives replaces the 3 phases and counts running implementers and reviewers
  together. Nothing waits for the rest of the wave: a returned phase gets its review, fix round or
  landing at once, before any new phase starts. An implementer integrates a moved default branch
  once, at hand-over; the manager computes the base SHA itself with `git merge-base`. Named
  resources that keep no state between steps (a build, a browser) are shared through a lock
  file held for one step; shared databases and stacks keep one holder at a time. Below a
  given memory floor no agent starts beside another; with or without one, a step that failed for
  memory lowers the number of agents for the rest of the wave. One agent may always run. After a
  shared service comes back each running agent that uses it is told once. Since 1.0.56, where a
  project rule allows an integration only with the owner's approval, the manager first offers to
  ask for it; without a yes the phases run one by one, and a plain ban is never questioned. A
  locked step of several commands runs as one script file, so the lock covers all of it (since
  1.0.57 never as a command string for another shell, since 1.0.58 not as input or a script file
  for one either: each can hide a failure), each
  agent keeps its temporary files in a new folder of its own. Since 1.0.57 the owner can type
  `/paralel [agents|kapat]`; the command and plain words lead to the same rules
  (`references/parallel-settings.md`). The first use asks one question with a proposal from the
  machine's memory; the answer is saved per project and machine outside the repository, so later
  uses start without a question. The file is never an approval: an integration that a rule reserves
  for the owner needs their words in this run, or a Decided entry; both are kept with the rule's
  quote and hold only while the rule still reads so. `kapat` finishes the open phases and then goes on one phase at a time.
  Since 1.0.58 a yes to the parallel question covers nothing else asked in the same message, a yes
  to the landing-method offer below lets a waiting request go on without typing it again
  (`kapat` drops it), and the code-map pages, vault pages and skill-records row a brief requires
  never count as outside a phase's paths. Since 1.0.59 a `/session-handoff` file carries parallel
  phases and the integration approval on into the new session as far as the owner's words reach,
  asking again only when the approval's exact words are lost or no longer match a rule; the manager
  tells the values and the token cost once. A condition that fails while they are on ends them as
  `kapat` does.
- **Landing-method offer (0.9.53):** where the project's method would force a rebase or
  fast-forward landing while force-pushing is forbidden or refused, and the repository allows
  squash merges, the manager asks the owner once whether to land by squash for this run (a stale
  candidate then integrates by merging the default into the same PR); never where an explicit rule
  forbids squash merges or merge commits on PR branches.
- **Thin coordinator (0.9.53):** the manager runs the loop's own checks itself; validation, test
  runs, integrations, debugging and investigation go to an agent, except an **Own small fix**'s one
  targeted test. Output stays capped (targeted `grep`/`head`/`tail`, `--stat`, `--oneline`); agents
  report once, at the end; each completion notification is handled in one turn of batched checks.
  Since 1.0.32 an investigation that a few targeted reads or one short read-only command answers is
  done inline.
- **Owner questions batched (0.9.53):** undecided owner-level choices are asked in one message
  before a phase is dispatched. A choice an agent meets mid-phase that is reversible and
  plan-consistent (`brief-owner-choice.md`) is taken provisionally and reported under `Assumed:`;
  the manager asks those in one batch at the end of the wave or run (A = keep, B = the
  alternative, which becomes a follow-up phase). Irreversible, spending, credential, security and
  legal choices still stop the phase with `NEEDS_OWNER_DECISION`.
- **Already answered? (1.0.67):** before a question to the owner is recorded or asked, the manager
  searches its notes, since 1.0.81 also the earlier-notes files they name, and the whole plan on the
  default branch for your earlier answer and keeps one `Searched` notes line. A dated,
  uncontradicted answer found there is applied, not asked again (also a later one that says it
  replaces an earlier one); one with no date, contradicted, or covering only a part is quoted in the
  question.
- **One-line waits (0.9.56; 0.9.55's silent runs before):** no per-phase or progress reports to
  the owner during a run; one report at the end (the final report or the decision batch), which
  since 0.9.68 opens with four lines: awaiting you, goal, how, went wrong. A turn
  that ends while waiting on a subagent or job carries at most one short line (what finished,
  what started), never an interim report, summary or repeat. The manager writes more before the
  end only for a blocker that needs the owner now or an approval a rule requires (such as
  starting an environment agents may not start), and answers the owner's questions (an
  interrupted turn counts as one) at once; the owner can ask for one line per landed phase. A
  message never ends the turn: only the stop conditions do. Since 1.0.68, from a phase's fourth
  review on, that line also says the review's number, how much of the limit is used and what the
  last review found, in plain words; it is no question and the run does not wait.
- **Shared-service safety (0.9.53):** implementers, reviewers and workers never write to, migrate,
  seed, reset or drop a database, cache or service they did not create (local development
  databases included), except through the project's documented validation and test commands
  against the test database or stack they name.
- **Light review tier (0.9.42):** a phase may land on the manager's own light check instead of a
  reviewer only when the diff is small (added + deleted lines <= 20, no binary file), every
  changed file is a light file (docs, markup, locale data; the same list the worker's `Review:`
  line uses), no test file was deleted, validation is green at the candidate (the implementer's
  report, plus CI check-runs where the project has CI), the dispatch carried no plan change,
  setup or owner record (a plan-only PR never qualifies), the diff's plan edits are only the
  phase's status line and those records, the phase had no earlier review round (no ledger line
  but `INTEGRATE`) and the phase is `Risk: standard`; any
  doubt means a normal review. `CLAUDE.md`, `AGENTS.md` and anything under `.claude/` are never
  light files. Its ledger line keeps the standard shape:
  `review-ledger <run-id> round <k>: PASS (light check) at <sha>; blockers: none`, posted (since
  0.9.44) before the PR lands, so a session that ends in between loses no range. The next full
  reviewer gets the light-checked range (`Light-checked since last full review: <base>..<end>`)
  and re-reviews it as a group: a real defect there becomes a fix phase, never a blocker of the
  PR under review, and a failure blamed on the range counts so only when the same test also
  fails at the range's end. The manager adds a fix phase through a plan-only PR; one the run
  cannot reach, and an audit whose validation did not run, go into the final report. A run that
  ends with light-checked changes and no full review after them
  dispatches one fresh reviewer as a run-end audit of that range before the final report; it
  lands nothing and gives no PR a verdict, and its ledger line goes on the last light-checked PR.
  Since 0.9.44 an audit whose validation did not run posts `<verdict> (validation not run)` (for
  projects without CI it is the only independent check of light changes) and leaves the range
  open: the next full review or the next run's audit covers it. A new session restores an open
  range from the merged PRs' ledger lines, back to the last landing review or run-end audit
  whose validation ran (merged PRs without a ledger line are skipped; at most the 50 most recent
  merged PRs are read), and says in the final report when the scan stops at that bound without a
  closing verdict; within a session the working notes win.
  In the run record a light row has rounds `0`, verdicts `PASS (light check)`, review context `0`
  and model rev `none`; the audit gets a `usage` line only, and its context counts in the review
  total. Since 0.9.53, light checks the owner orders for a set of phases or by a rule
  are kept as a `Light checks: <scope>` working-notes line with the owner's words; a light check
  outside that scope and outside the gate is an owner question. Since 1.0.28 the retro counts
  revert escapes per gate (the reverted PR's last `PASS`: light check, clean integration apart, or
  full review) as well as per run.
- **Short returns and split briefs:** the implementer writes its full report to a file outside the
  repository and returns only what the manager checks (result, PR, branch, base and candidate SHA,
  a one-line validation summary, one line of risks, any blocker, the report path); the manager
  reads from the file
  only what a decision needs and still checks every fact against `git` and GitHub. Rare cases in
  the skill and the briefs live in reference files read only when their trigger applies.
- **Section-only plan reads:** at the start of a run the manager reads the plan's headings and
  every phase's `Status`, `Depends on` and `Risk` lines, with the decisions and the
  model-strategy record, not the phases' text. A phase's section is read when the phase is
  scheduled, by the command the implementer and the reviewer use too:
  `git show <base-sha>:<plan> | plan.py phase <id>` prints that section with the constraints, the
  binding decisions, any `## Invariants` (1.0.28: properties every phase must keep; a broken one
  is an unmet acceptance criterion), the `## Phases` preamble, the open owner decisions and the
  model-strategy record. `plan.py` reads the plan from standard input and takes no path, so a phase is always
  read from the plan as the base commit has it, never from a working tree. Without Python the
  briefs' `awk` command does the same read without the last two.
- **A skill that fits after a compaction:** after a compaction Claude Code re-attaches only the
  first 5,000 tokens of each invoked skill (its skills documentation, checked 2026-11-21), and
  the manager skill had about 35,000 characters. It now has under 18,000: the invariants and the
  loop's skeleton (the steps with landing, brakes and stop conditions) stay in it, and each
  step's detail is in a reference file that the skill names with its trigger, read at that step
  and again after a compaction. Tests hold that ceiling, and one each for both briefs and the
  `code-map` skill.
- **A run carried across a compaction:** the plan, `git` and the review ledger hold the durable
  state; what is in flight (the run's id and model strategy, owner answers not yet in the plan,
  the current phase's PR and SHAs) is a few working-notes lines, kept in one file per session
  outside every repository (`~/.claude/manager-runs/notes/<session id>.md`) and changed a line at
  a time (a standing instruction you give in chat is one verbatim line there), never printed
  whole in the conversation. Since 1.0.81 that file is state, not a log: a new value replaces its
  line, and a line nothing will read again moves to `<session id>-done.md` beside it, which is
  searched, never read whole; before a handoff, and when the file was cut after a compaction, the
  manager shortens it by that rule. During a run, one hook tells a compaction's summary that the
  notes are in that file, a second prints the file after the compaction and tells the session to
  re-read the skill and the references whose triggers apply, and a third watches the orchestrator's
  own context: when it grows 100,000 tokens past its own start (its first dispatch since the last
  compaction, or since the run started) the manager, at the next phase boundary, brings the notes
  file current, tells you in one line that you may interrupt (Esc; best when the next agent returns,
  so no fresh implementer or reviewer is lost), run `/compact` and say "continue", and goes on
  without waiting. The three hooks and their limits (after real compactions of manager runs the
  SessionStart hook has printed the notes; the PreCompact hook was not checked) are described with
  the other hooks, below.
- **Agent caps:** the plugin's agents set `autoCompactWindow` (300000; reviewer and
  researcher 200000 before 1.0.61) and `maxTurns` (implementer, worker and fallback 500;
  reviewer and researcher 300). The window is a ceiling: when the parent session's window is
  smaller, the smaller one wins (an agent on another model than that window is saved for: not
  measured). `maxTurns` caps one run of an agent: each resume (a fix round sent
  with SendMessage) starts with a fresh budget, so it bounds a run, not a whole phase. Claude
  Code's plugin-agent loader accepts both fields; their effect on real runs is unmeasured.
- **Reviews that block only on grounds:** a reviewer's blocker must cite its ground: an unmet
  acceptance criterion, a reproducible bug, a security or data-safety issue, a project-rule breach,
  a missing required test, an out-of-scope change, or a plan or record misstatement. Anything else
  is a note, and a review carries at most 3 notes, each with a concrete consequence and a suggested
  action. In a phase PR, a bug already at the base that the diff does not reach is a `pre-existing:`
  note, not a blocker.

Before a new run starts, the manager recommends a model strategy (Sonnet, Opus or a mix, with a
one-line reason) and waits for the owner's choice, unless the owner set a standing policy; it never
picks or escalates a model on its own. The plugin's agents name no model: they run on the session's
model unless a dispatch sets one. Effort is `medium` by default and `high` for the reviewer of a
`critical` phase, unless the strategy or the owner says otherwise.

The same question also offers an optional **improvement pass**, off by default and on only when
the owner says yes (a `standing` strategy may carry it too). With it on, once per run, after the
last phase is closed and only if a phase landed, one read-only Opus reviewer agent (effort `high`;
it can run validation and probes, as in item 33 of `docs/TODO.md`, but writes nothing) reads
everything the run landed (the diff and log from the run's start, the plan's goal, constraints and
binding decisions, the reviewers' carried-forward notes), may run the project's validation and small
probes in a scratch clone, and reports at most 7 ranked improvements with `file:line`, evidence, an
action, value and cost, in its answer (it has no Write tool). The final report lists them under
"İyileştirme önerileri" with the pass's token use; nothing goes into the plan unless the owner picks
it through the normal plan route, and a failed pass is one line, never retried. Its cost is an
estimate, not a measurement: about 100-200k tokens at Opus. The pass is purely additive: on or off,
every strategy (all Opus, all Sonnet or mixed) gives each phase's implementer and reviewer exactly
the model and effort it gives without it. The setting is recorded as a suffix of the plan's strategy
line (`; improvement pass: on|off`; an older line without it means off). The per-PR reviewer stays
the gate, unchanged.

Plan and vault text (the `living-plan` and `create-vault` skills, and what the implementers write
during a run: status lines, plan records, plan-only PRs, vault pages) is in English when new or
changed; owner quotes stay verbatim, and unchanged text is not translated unless the phase says so.
This is the owner's standing policy and the one place where it wins over a project rule: a rule
naming another language for plan or vault text doesn't apply to it, and reviewers don't flag it.
The same holds for the skill files, lessons and records that `self-training-skills` writes.
Everything else in a project's rules still wins, and the manager talks to you in your language.

Phases are scheduled by their declared dependencies: an owner decision or a stuck phase blocks only
what depends on it, and everything else keeps running; the open decisions are asked as a batch at
the end, each with a recommendation and one line giving the strongest case for the other option (a
hard-to-reverse one asks your own view first; one that depends on another open decision
waits for a later round), and a bare `evet` (yes) accepts every recommendation. A vague destructive
instruction ("clean up", "delete", "close") first becomes an exact action list for your approval,
one approval per listed action; auto mode never replaces a question the manager asks you. Every
subagent report and verdict is checked against `git`/GitHub facts (PR head, ancestry, changed files,
reviewed SHA) before anything
lands. Owner answers are recorded in the plan with
their exact words and unblock dependent phases, so they are never asked twice. Fix rounds have
brakes, and state lives in the living plan, `git` and GitHub (plus one review-ledger comment per
review), so a run survives compaction and can be resumed by a new session without redoing work. The
implementer and reviewer are the plugin's own tool-restricted subagents (`agents/`): their
allowlists narrow the tools available to them instead of inheriting every tool, plugin and MCP
server (the reviewer gets no Edit/Write or GitHub MCP write tools; staying read-only still comes
from its brief). Measured once, this lowers their start tokens to about a seventh of
general-purpose's (numbers below). All five plugin agents also set `omitClaudeMd`, so none gets the
session's `CLAUDE.md` files injected (in a session that spans several repositories, those can be
another project's); each reads the rules files of the repository it works in (`CLAUDE.md` and
`AGENTS.md` at any depth, vendored dirs aside, `.claude/rules/*.md` and the files they import
with `@path`, and `REVIEW.md` at the root, read as on the base):
the implementer and the reviewer the ones the manager lists in their dispatch's `Project rules`
field, as on the phase's base commit, the others as their instructions say.
A third one, `manager-plugin:researcher` (read and search tools,
web search and fetch, Write for its report; staying read-only comes from its instructions), is for
research an orchestrating session delegates (evaluating a repository or a library, reading docs):
use it instead of `general-purpose` so the research agent doesn't inherit every skill and MCP tool.
The manager loop dispatches it only for a phase's research step. A fourth,
`manager-plugin:fallback`, replaces `general-purpose` when the implementer, reviewer or
researcher type can't work in an environment (e.g. differently named GitHub MCP tools): it inherits
the session's tools but drops skills, subagents, built-in tools no role uses (tasks, worktrees,
plan mode, messaging, skill and plugin search) and the known MCP servers no role uses (mail,
calendar, drive, docs, browser and remote-session tools;
other connectors you add are still inherited, though its instructions forbid using them), so
connectors you need in other sessions stay on. Only if no plugin agent type is available does the
manager use `general-purpose`. Unused MCP servers still load into the main session: at a run's start
the manager names the ones the project won't use and gives you `/mcp disable <name>` for each (this
project only; `/mcp enable <name>` undoes it).

Outside the manager loop too, with or without a living plan: when a session sends an agent, the
plugin's restricted agents replace `general-purpose` — `manager-plugin:worker` for a task that
changes files (implement, fix, refactor, docs, tests, a PR) or runs code to measure something
(not one the session can finish in a few calls: since 1.0.79 the worker's description says so),
`manager-plugin:researcher` for read-only research, `manager-plugin:reviewer` for an independent
review. For long or costly work, write the worker's brief to a file and send its path: a stopped
worker can be relaunched with it verbatim, and the worker commits WIP at milestones on its own
branch, reads the brief first, runs a job of about 5 minutes or less in the foreground with an
explicit Bash `timeout`, and starts a longer one detached (`nohup`/`setsid`, `Start-Process` on
Windows) with a log and an end marker, then hands back with a command that checks it (0.9.38: a
background job dies when a synchronously dispatched agent hands back, measured on Linux; both
detached forms verified on Windows in 0.9.46, where they wake no one). Its
hand-back ends with a `Review: not needed (...)` or `Review: recommended (...)` line: not needed
only for a small change (<= 20 lines) to light files (docs, markup, locale data; never the
project's `CLAUDE.md`, `AGENTS.md` or `.claude/` files) with no test deleted and validation
green. A researcher's brief beyond a one-line lookup goes to a file too: one main question,
the decision it feeds, what is known and a scope one report can hold; what only code
execution or a computation beyond read-only commands can answer goes to a worker instead, and a
researcher says up front when research can't answer it. When you ask for a worker or researcher the
session judges unnecessary, or sees a cheaper path for, it says so in one line, worded so a yes
takes its alternative, and waits. Measured once in one session: `worker` started with about 9k
tokens, `reviewer` about 10k, `fallback` about 14k and `general-purpose` about 77k; the built-in
`claude` agent about 38k (measured once in one project, 1.0.52).

A `PreToolUse` hook (`hooks/`) enforces this in every session where the plugin is enabled: a
`general-purpose` spawn (also one with no agent type, which defaults to it) is blocked, and the
model is told which agent to use instead (`worker`, `researcher` or `reviewer`; `implementer` is
only for manager phases, which the manager dispatches with a brief). A request containing
`[general-purpose: <reason>]` passes, for work that needs a tool the restricted agents don't have;
another plugin or skill that dispatches `general-purpose` needs one retry with that marker.
Since 1.0.53 the built-in `claude` agent type is blocked the same way, with the same marker as the
way out; `claude-code-guide` and other types with "claude" in their name pass.
Since 0.9.91 it also blocks a plugin agent spawn with a `name`: with
`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` on, a named spawn starts as an agent-teams teammate, which
loads `CLAUDE.md`, MCP servers and skills the plugin agents leave out (address the agent by its id
instead). The hook writes nothing, touches none of your settings files and goes away with the plugin. It is a plain
`sh` script; on Windows it runs in Git Bash, and where Git Bash (or `grep`/`sed`) is missing it
fails open (`onFailure: continue`), so spawns are allowed and nothing is blocked. The hooks that run
a Python script find it from their own path with `/` or `\` separators, so a `C:\...` path works
too. They try `python3`, `python`, then `py -3`, except that a `python3` or `python` under a
`WindowsApps` folder (on Windows often a Microsoft Store stub that only fails, slowly) is tried only
after `py -3`. A second `PreToolUse` check, on Bash, is the code-map commit check above: it does
nothing unless a repository's `.codemap.json` opts in, and fails open the same way. It writes
nothing either, with one exception that comes from git: to see what `git add` would store for a
rebuilt map page, the check has git run that page's clean filter, and a filter that stores what it
cleans (git-lfs, when the map pages are LFS-tracked) then adds the page's object under
`.git/lfs/objects`, the one that `git add` stores anyway; nothing else is written. A third, on Grep,
Glob and Bash, is the code-map "map first" nudge above, with its "skills first" branch: it does
nothing in a repository without a code map or a marked self-training skill, and fails open the same
way. A `SessionStart` hook (startup, resume, clear) reads the repository's `AGENTS.md` and
`CLAUDE.md` and, when their code-map rules block is older than the plugin's template, adds one line
to the session's context: unless a manager run is starting or under way (its setup PR does this),
the session asks the user once, at its next reply, whether to run the `rules-hint` command that
updates the block and commit the change, and runs it only on a yes (since 1.0.42, where
`rules-hint` would refuse, the line asks about an edit by hand instead: as `rules-hint --check`
says for a symlink or a folder, or first repairing broken markers or a file that is not UTF-8);
otherwise it prints nothing.
Since 1.0.2 it runs async, so a slow start no longer holds the session and the line can arrive
after the first turns. It writes nothing and fails open
too.

**One hook for the shell and search tools** (since 1.0.5). The commit check, the map-first
nudge, the scan guard and the polling hint were four `PreToolUse` hooks until 1.0.4, so one Bash
call started four `sh` processes, four Python lookups and up to four Pythons (each costly on
Windows). Since 1.0.5 one entry (`hooks/tool-checks.sh`, matcher Bash, PowerShell, Glob and Grep,
30 s, the commit check's timeout; the nudge, scan and poll checks had 10 s each until 1.0.4)
runs them in that order: one `sh`, one lookup and at most one
Python (`hooks/tool_checks.py`), started only when one check's quick sh test says the input could
concern it. Each check runs only for the tools its own hook matched, with the same messages and
once-per-session records. The first check that blocks gives the one line and the later ones don't
run, so their once-only blocks are not used up; otherwise the scan guard's note is the output. A
check that crashes takes no other down: it fails open, and a guard check (commit, scan, polling)
leaves the `python-owed` marker below, as one whose Python is missing does; when the scan check
can't run, the sh fallback below still refuses a `find` of a root. A check, or the Python part as
a whole, that takes over 2 s appends one line to `hook-timing.log` in the plugin's data folder
(`CLAUDE_PLUGIN_DATA`): UTC time, check name, milliseconds and tool name, no command text and no
path; the file keeps its last 200 lines. A check's line is written as soon as it returns (since
1.0.8). A watchdog timer, 25 s after the start of the Python part, writes one `<check> still
running` line for a check that has not returned by then. A call that Claude Code kills at the
30 s timeout keeps the lines of the checks that returned and at most that one watchdog line (the
Claude Code docs say the hook is cancelled, not whether its Python child is killed). The record
times the Python part only, from the import of `tool_checks.py`: not the start of `sh`, the
Python lookup or the interpreter's start, so a timeout spent there leaves no line. The
old script names (`codemap-commit-check.sh`, `codemap-search-nudge.sh`, `scan-guard.sh`,
`poll-hint.sh`) remain as thin wrappers that run one check, for the tests.

**Scan guard** (`PreToolUse` on Bash, PowerShell, Glob and Grep; the scan check of
`hooks/tool-checks.sh`, with `skills/code-map/scripts/scan_guard.py`). It refuses (exit 2, one
line) a command that recursively scans a filesystem root, a drive root or the home folder:
`find`, `ls -R`, `du`, `tree`, `grep -r`, `rg`, `ag`, `ack`, `fd`, PowerShell's `Get-ChildItem`/`gci`/`dir`/`ls -Recurse`, `cmd /c dir /s`,
`forfiles /s` and `where /r` on `/`, `/c`, `/cygdrive/c`, `/mnt/c`, `C:\`, `~`, `$HOME`,
`$env:USERPROFILE`, `/home`, `/Users`, `C:\Users` or `/root` (any drive letter, any case; a
Windows home also as `/c/Users/x`, `/cygdrive/c/...` or `/mnt/c/...`; a root spelling followed
only by `..`, such as `~/..`, too), also inside `bash -c`, `eval`, `powershell -Command`, a
decoded `-EncodedCommand`, `iex`, `cmd /c`, pipes, chains, subshells, `$( )` and backticks (a
here-document's body is text, even one fed to a shell); a scan with no path (or `.`) when the cwd
is such a root; Glob or Grep there, or a Glob pattern such as `/**/x`. A depth of 0 or 1
(`find -maxdepth`, `rg` and `fd --max-depth`, `-Depth`, `tree -L`) is a listing and passes. A
whole-disk scan can run for hours and exhaust memory (on Windows it twice held millions of handles
after its agent was gone). The line names the absolute code-map `query` and `skilltrain.py query`
commands and a search limited to the repository. Every other search passes, the repository's, the
scratchpad's and the plugin folder's included. It has no off switch; `"search_nudge": false`
doesn't touch it. A refused command doesn't use up the map-first nudge's block. For an allowed
recursive scan in Bash that isn't under `timeout`, it adds once per session a non-blocking note:
prefix `timeout 120`. In PowerShell and cmd, `find` (find.exe) and `tree` (tree.com) switches such
as `/i` or `/f` and the Git Bash spellings `/c`, `/mnt/c` are no roots. Without Python it refuses
only a Bash command that starts with a `find` whose first path is exactly a root, and otherwise
fails open. A Bash or PowerShell command over 64 KB is not scanned (parsing it would outlast the
hook).
Since 0.9.104 the same hook is a read-only guard for the plugin's reviewer and researcher (the
input's `agent_type`, which Claude Code sets for a subagent's tool calls). It is an accident
guard: it catches a cooperative agent that by mistake changes the session's shared checkout or
its pull request, and it is not a security boundary. It refuses (exit 2, one line) these git
commands: `checkout`, `switch`, `reset`, `rebase`, `merge`, `pull`, `stash` (not `list`,
`show`), `restore`, `clean`, `commit`, `push`, `cherry-pick`, `revert`, `am`, `apply` (not
`--check`, `--stat`, `--numstat`, `--summary` without `--apply`), `tag` (not a listing: no
options, `-l`, `--contains`, `--points-at`, `-n`, `--merged`, `--no-merged`, `--sort`),
`update-ref`, `add`, `rm`, `mv`, `checkout-index`, `read-tree`, `update-index`, `bisect` (not
`log`, `view`, `visualize`), `sparse-checkout` (not `list`), `submodule` (not `status`,
`summary`), `notes` (not `list`, `show`, `get-ref`),
`remote add|remove|rm|rename|set-url|set-head|set-branches|prune`, `symbolic-ref` with a value,
a `config` write (`--get`, `--list`, `-l` and one name pass), a `fetch` into a local branch
(`main:main`; a destination written as `refs/remotes/...` passes even with an expanded
source), `branch -d/-D/-f/-m`, `worktree remove --force`, a subcommand that is not git's own
after `-c alias.*`, and for the researcher `worktree add`. It refuses them when the target (the
`-C` path, `--work-tree` or `--git-dir`, else the folder after `cd`, else the cwd) is in the
session's checkout (the repository of the project folder) or can't be told (an expansion such as
`-C "$d"` or `cd $(...)`, a path it can't resolve); a read in such a folder passes, and so does a
change in a named folder outside the checkout (a scratch repository, a separate worktree). It
also refuses these gh calls: `gh pr merge|comment|review|create|edit|close|checkout|ready|reopen|
lock|unlock`, `gh issue comment|create|edit|close|reopen|delete|lock|unlock|transfer|pin|unpin|
develop`, `gh release create|edit|delete|upload|delete-asset`, and `gh api` with a method other
than GET or HEAD or with fields (for `gh api graphql`, a `mutation` operation or a query it can't
read: `-F query=@-`, an unreadable `@file`, `--input`; a read query passes), unless `-R` or
`--repo` (the last one) names a repository that none of the checkout's remotes is (`owner/name`,
`host/owner/name` or a URL, any case, with or without `.git`; a match or a value it can't tell
counts as the session's). Git's global options are skipped, `--help` passes, `git.exe`, full
paths and upper case count. A word the shell expands (a variable, `$(...)`, backticks, an
unquoted glob or brace; PowerShell `$x`, `$(...)`, `@x`; cmd `%x%`) counts as unseen where it
could turn a read into a change: the command name followed by a change word, the git subcommand
or its verb, the target folder of a change, a `git branch`, `git worktree remove`, `git apply`
or `git tag` word, the gh subcommand or verb, a `gh api` method, option or leading endpoint, the
GraphQL query and the `-R` value; such a refusal names the expanded word and says to write it
out. Single-quoted text is read as written. Known gaps it does not catch: a command
substitution in an unquoted here-document body (bodies are read as text), a `<<X` inside quotes
that hides the lines after it, `GIT_DIR`/`GIT_WORK_TREE` in the environment, `cd -`, ref, config
and remote changes made from a linked worktree of the session's repository, and verbs not listed
here (such as `gc`, `reflog expire`, `branch <new>`, `gh repo edit`, `gh workflow run`). The
line says no part ran, names the allowed route (the reviewer: a detached `git worktree add`
outside the checkout; the researcher: `git show`, `git log`, `git diff` or a scratch clone) and
how to reword a command that only mentions these words (a here-document body, and for the
researcher also a file it writes; the reviewer has no Write tool). When no working Python is
found, the guard checks (this one, the commit check and the polling hint) pass and leave a marker,
`python-owed`, in the plugin's data folder; the main session's next call through this hook shows
one notice (`systemMessage`) that some checks were skipped, clears it and leaves
`python-owed-shown`, so the notice shows once until a guard's Python runs again. It never blocks.
Since 1.0.0 the shell part starts Python for a reviewer's or researcher's git or gh command with
no expansion character (`$`, backtick, `%`, `@`) only when it holds a change word, so a plain
`git status` or `git log` costs no Python start.

**Script paths at start** (`SessionStart` on startup, resume, clear and compact, and
`SubagentStart` for every agent type; `hooks/agent-paths.sh`). In a repository with a
`.codemap.json`, a manager-plugin rules marker in `AGENTS.md`/`CLAUDE.md` or a marked
self-training skill, it adds one line to the session's and every subagent's context: the absolute
`codemap.py query` and `skilltrain.py query` commands, and never to search the disk for them.
Since 0.9.86, after a compaction only (`SessionStart`, source `compact`, a readable transcript),
in such a repository, in a manager run (its marker) or in a session that dispatched a plugin
agent, one more line: the runnable `skills/manager/scripts/recall.py "<transcript>" "<text>"`
command, to find one exact detail the summary lost (literal, case-insensitive; newest 8 matches,
`--max` up to 20, 150 characters either side, 4,000 characters in all). It reads only the
`user` and `assistant` message text, tool inputs and tool results (`mode fields`), skipping its
own earlier calls (a shell command that runs it, with its result); on no match, one raw scan of
each line (`mode raw`: every record type, including those fields mode skips; each hit tagged
with its record type; a term with a quote, backslash or newline may miss there, and the last line
then says so).
Since 0.9.55, a session opened above its repository (no repository upward from its folder) gets the
same line when exactly one folder one level down is such a repository, and one line naming up to 3
of several (each with its commands, then `and <n> more`, and to cd into the one in use); non-hidden
folders only, no recursion, symlinks and folders whose path can't be quoted on one line skipped. The
scan is bounded as a whole: at most 2,000 directory entries listed, 200 folders examined, and
nothing after 3 s, each folder's marker check and commands included (checked between folders; one
folder's own check is not cut short); about 0.06 s for 200 measured on Linux. The rules-version hint
(`codemap-rules-version.sh`) looks one level down the same way; an unreadable `AGENTS.md` or
`CLAUDE.md` in one of those repositories is skipped, never silencing the others. Elsewhere it prints
nothing. The line carries only paths, no instruction about the work, so it doesn't touch a
reviewer's independence. The rules block in `AGENTS.md`/`CLAUDE.md` keeps naming the skill, never a
path: a plugin path is machine- and version-specific.

**Short-code line** (`SessionStart` on startup, resume, clear, compact and, since 1.0.78, fork;
`hooks/short-code.sh`; every session, in a repository or not; since 1.0.77). It adds one fixed line to the main session's
context, for code it writes itself: the least that does the job, reuse first, nothing unrequested,
and never a check, test, error path, security, accessibility or a hot path's speed cut to save
lines; the user's and the project's own rules win. It is a plain shell script: no Python, nothing
read. `MANAGER_SHORT_CODE=off` among the environment's variables turns it off. Subagents don't get
it when they start; one that compacts can get it then (seen in one transcript, 2027-01-02). It
changes nothing for them: the plugin's agents have the rule in their own texts: the worker and the
implementer write that way, a plan's scope holds only what the goal, a binding decision or the
owner's words need, and in a manual review code the task doesn't need is at most one note, while
code outside the dispatch's scope can still block. Existing code is shortened with Claude Code's
built-in `/simplify <path>`, on a branch of its own with the tests green first (not tried on a whole
unchanged folder).

**Resume nudge** (`PreToolUse` on SendMessage; `hooks/manager-resume-nudge.sh` with
`skills/manager/scripts/resume_nudge.py`; every session, not only manager runs). A subagent's
prompt cache lasts 5 minutes, or 1 hour where its agent file asks for it and Claude Code honours
that, so a message that resumes one after its turn ended can re-write its whole context. When
the message's target agent (`tool_input.to`, else `recipient`) has ended its turn (its last request
calls SubagentHandback or stopped for a reason other than a tool call) and
that request held 150,000 tokens or more, or more than 100,000 with the return older than its cache
lifetime or untimed (3,600 s when that request wrote a 1-hour cache, its usage's
`cache_creation.ephemeral_1h_input_tokens` above 0, else 300 s; the manager's **Rotation**
numbers), the hook blocks the message once per return of that
target (its last request's message id; exit 2, one line: the target's context and age, that a resume
re-reads all of it on every request and, once the cache has expired, re-writes it, and to prefer a
fresh agent with a brief file or handoff note); sending the same message
again goes through. A message that starts with `Handoff:` (the Rotation rule's request for a handoff
note) always passes. It reads only the end of the target's transcript (`<session
transcript>/subagents/agent-<id>.jsonl`, a layout seen on Linux and Windows, not in Claude Code's
docs), keeps its once-per-return marker in the search nudge's folder under the OS temp dir, and is
silent with no Python, no transcript, a running target, a non-agent target (a pipe, a session, a
name) or any error. `MANAGER_RESUME_NUDGE=off` among the environment's variables turns it off.

**Polling hint** (`PreToolUse` on Bash and PowerShell; the poll check of
`hooks/tool-checks.sh`, with `skills/manager/scripts/poll_hint.py`; every session, 0.9.39). It
blocks once per agent (session, agent id and transcript; exit 2, one line) a command that waits by polling: a foreground
`until`/`while` loop that sleeps, a `for` loop that sleeps and tests a file or log (a retry of a
download or push is none), two such loops in one command, a PowerShell loop with `Start-Sleep`, and
a `run_in_background` command that is only a wait loop (at any timeout; a background job that does
real work passes). A subagent's line says to run the job in the foreground with the Bash tool's
timeout set, or to detach a longer one with a log ending in an end-marker line and hand back; the
main session's (no `agent_id` in the input, since 1.0.40) says to run the job itself with
`run_in_background`, or to wait with the Monitor tool. Repeating the command runs it. Two foreground forms pass (an owner decision): one marker wait inside `timeout N`
with N <= 600 s, every sleep >= 3 s, testing a marker or summary file (`grep`, `test`, `[ -s`,
`ls`, `cat`, `tail`), as the implementer brief's `timeout 540 sh -c 'until grep -qx <marker> <log>; do
sleep 15; done'` (the reviewer brief's: `timeout 170`, one per message, since 1.0.66); and a service readiness wait inside `timeout N` with N <= 300 s, every sleep <= 5
s, probing with `curl`, `wget`, `nc`, `pg_isready`, `redis-cli ping` or `docker` health/inspect. A
plain foreground `sleep N` has no rule: it is no poll loop, and since Claude Code 2.1.349 a long one
runs and moves to the background at its timeout. The parse is a light
tokenizer, not a shell: quoted text and here-document bodies are data, except the script of `sh -c`,
`bash -c` or `pwsh -Command`, which is code; only a lone `&` after the loop's own command detaches
it. The hook runs Python only when the input names a sleep and a loop keyword, and fails open (no
Python, bad input, any error). PowerShell is untested at runtime. `MANAGER_POLL_HINT=off` among the
environment's variables turns it off.

**Background-job check** (`SubagentStop`; `hooks/stop-jobs.sh` with
`skills/manager/scripts/stop_jobs.py`; 0.9.104). Claude Code kills a foreground agent's
still-running background shell job when the agent stops (measured: within a second), so its result
reaches no one; when the agent runs in the background, the job goes on and its end wakes the agent
after its report was sent. When the plugin's implementer, worker, reviewer, researcher or fallback agent stops while a
`shell` task that it started is `running`, and `stop_hook_active` is false,
the hook blocks the stop once (`decision: block`): wait for the job and report its result
first, or stop a helper such as a dev server. A second stop (`stop_hook_active` true) goes through; a `subagent`
entry (a background agent lists itself) never counts. The input's `background_tasks` lists the
whole session's jobs, so since 1.0.39 only a job whose start is in a tool result of the agent's own
transcript counts; without a readable transcript or a job id, every running one does. The sh script
starts Python only when the
input names a plugin agent, a shell task and a running one; it writes nothing and fails open.

**Session record** (`SubagentStop`; `hooks/session-record.sh` with
`skills/manager/scripts/session_record.py`; 1.0.10). Work outside a manager run (worker, reviewer,
researcher and second-opinion loops) feeds the retro too. With the retro switch on, when the
plugin's worker, reviewer, researcher or fallback agent stops in a session with no manager-run
marker, the hook appends that agent's `usage` line and a `task | <agent> | <role> | <verdict> |
<blockers>` line (the verdict token and the count of `B<n>.` lines from its final message, nothing
else of it; since 1.0.62 a final check's `Open: <n>` gives `final-check` and `<n>`,
and since 1.0.64 its trial of finished instructions `final-check-trial`) to
`~/.claude/manager-runs/<date>-<repo>-S<first 8 characters of the session id>.md`;
the `second-opinion` skill adds `outcome` lines (consult agreement, reconcile, the user's choice;
research ideas adopted) through the same script. The sh script starts Python only for those agent
types with the switch on; it prints nothing, never blocks and fails open. A stop the
background-job check holds back (the agent stops again later), a session without a valid id and
an `outcome` inside a manager run write nothing. Plugin agents that a manager session dispatches
before its run marker is written, or after a handoff removes it, land in that session's session
record, which the retro measures apart.

Three more hooks act only inside a manager run. Once a run's model strategy is settled, the
manager writes a marker file, `~/.claude/manager-runs/active/<session id>`, and keeps the run's
working-notes lines in `~/.claude/manager-runs/notes/<session id>.md` (both outside every
repository; the notes folder holds no marker), and removes both when the run ends (`-done.md`
stays); the hooks test for the marker and stay silent in every other session, in subagents and on
any error. A notes file that can't be written leaves the manager stating each line once in the
conversation, when it is set or changes, and the hooks fall back to the summary.

- `PreCompact`: its output becomes extra instructions for the compaction's summary. With a notes
  file: the notes are in that file and come back after the compaction, so the summary keeps only
  a line not yet in it. Without one: keep the run's working-notes lines verbatim (the run id and
  model strategy, the rules files and rulings sent with every dispatch, owner answers not yet in
  the plan, the phase in flight with its PR, branch and SHAs). Both keep any subagent result
  not yet acted on and uncommitted work, and leave out code, file contents and diffs in the
  repository and plugin skill or brief text. Since 0.9.86 every form also keeps each decision
  with its reason and each unresolved error line exactly as printed, and marks an owner quote
  not kept word for word "(paraphrased)".
  Outside a manager run (since 0.9.52), a session whose transcript (`transcript_path` in the
  hook input) dispatched one of the plugin's agents gets instructions of the same kind: keep
  verbatim the owner's decisions and standing instructions in their exact words, every subagent
  still running or whose result was not yet acted on (agent id, role, task, brief path, state,
  findings not yet sent to a fix round), the work in flight (repository, branch, PR, base and
  head SHAs, review round and verdict), the paths of brief, report and working files,
  uncommitted work, failed approaches ("tried X: failed because Y") and open objectives with
  their completion conditions (since 0.9.86), and open questions; leave out code, file contents,
  diffs and brief or skill text; end with re-reading the brief and report files the next step
  needs. A plain `grep -q` of the transcript decides it; any other session stays silent.
- `SessionStart` with matcher `compact`: one line after the compaction, to re-read the manager
  skill and the references whose triggers apply, and never to work from a summary of a file;
  since 0.9.99, when the transcript's compaction marks show this compaction came under 3 minutes
  after the previous one, one line asking the orchestrator to tell you to raise the auto-compact
  window (advice only); then the notes file verbatim, whole lines up to 8,000 characters (a
  longer file is cut, and a last line says so, names the line to read on from and, since 1.0.81,
  asks the manager to shorten the file), so the notes return without a summary's paraphrase.
- `PostToolUse` on the Agent tool: after an Agent call ends (a subagent returns; a background
  one, `run_in_background`, is assumed to end at its launch, which is not verified), it reads the
  orchestrator's last requests from the end of the session's transcript since its last
  compaction and, when the context crosses the budget (since 0.9.50 relative: since 0.9.51 the
  input tokens of the first request after the last compaction, or from the transcript's start,
  that called the Agent tool, so the manager's re-reads before its first dispatch are in the
  floor; no such request yet → silent; + 100,000; the last request above the budget, the
  previous one that called the Agent tool at or under it; the environment variable
  `MANAGER_CONTEXT_BUDGET` sets an absolute budget instead), adds one line: at the next phase
  boundary, never mid-phase, make sure the notes file is current, without printing the notes,
  then tell the owner in one line, without stopping or waiting, that they may interrupt (Esc),
  run `/compact` and say "continue" to resume from the notes. It keeps no state: the
  transcript tells it whether it spoke at the previous Agent call;
  with no earlier one since the last compaction in the end it reads, it speaks. Several
  subagents spawned in one message get the line once, at the hook of the message's first Agent
  call (by the hook input's `tool_use_id`). This one needs Python (`python3`, `python` or
  `py -3`): without it the hook says nothing.

None of the three writes anything. Their limits: they are tested through their scripts with
synthetic hook input. Inside a live session they have fired once (Claude Code 2.1.330, with a
marker written by hand, a lowered budget and a manual `/compact`, not a manager run): all three
spoke, and the summary took the note on a leftover marker for a fact and wrote that no run was
in progress, so 0.9.1 words that note as a condition. After real compactions of manager runs the
SessionStart hook has printed the notes; the PreCompact hook was not checked. A summary can still
drop a line, which is why a resumed run is rebuilt
from the plan, `git` and the review ledger and not from the notes alone; the notes file is only as
current as the manager keeps it; an Agent call that runs no `PostToolUse` hook (denied, or
failed before it ran) can leave the next crossing silent, the first call of a batch included;
and a marker left behind
by a run that ended without removing it keeps the hooks speaking in that session (the two
context lines say how to remove it, if no run is in progress any more).

Everything runs in one turn with subagents, so it works the same in the Claude desktop app, the
terminal and cloud sessions.

Not with the manager: tools that inject instructions into every subagent or into the project's
`CLAUDE.md` break the reviewer's independence, e.g. ponytail (its SubagentStart hook) and graphify's
`claude install` / `hook install` (a `CLAUDE.md` block and hooks that reach subagents and write
`graphify-out/` into the checkout). Don't enable them in repositories the manager runs in.

Requirements: Claude Code, `git`, and GitHub access for the project's repo through either an
authenticated `gh` CLI (typical locally) or the GitHub MCP tools (typical in Claude Code cloud
sessions, where `gh` is often present but not logged in). The manager checks `gh auth status` at
start and falls back to MCP automatically; merges stay pinned to the reviewed SHA on both
(`--match-head-commit` / `expectedHeadSha`). In a cloud session limited to one designated push
branch, every phase reuses that branch and reconciles it with the default head after each merge
(a lease-pinned reset, or a merge when the project forbids force-pushes).
