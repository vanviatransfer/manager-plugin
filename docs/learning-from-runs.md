# Learning from runs

Back to the [README](../README.md). Moved from the README; the text is unchanged
apart from link paths, the repository name and headings moved up one level.

The run record is optional and **off by default**. Type `/manager-plugin:manager-retro on` once to
turn it on (`off` turns it off again, `status` says which it is; all three work in any session, and
since 1.0.65 also when you ask for exactly that in words, outside a manager run). That writes a flag file,
`manager-plugin/retro` in the Claude config folder (`CLAUDE_CONFIG_DIR`, else `~/.claude`), outside
every repository. In a cloud environment, where that file doesn't persist, set `MANAGER_RETRO=on`
among the environment's variables instead. On your own machine the variable can also come from a
shell profile or from `env` in a Claude Code settings file: look there when `on` or `off` has no
effect, since the variable (`on` or `off`) overrides the file. While it is off a run writes no
record and doesn't run `usage.py` (one small shell command at the start of a run reads the switch).
Turning it off deletes nothing: records already written stay.

While it is on, each manager run appends a compact record (header: repository name, plugin
version, model strategy, and since 1.0.29 a cloud session's id; then per phase: risk, models,
rounds, agent context sizes, verdicts, blocker classes, skipped validation, fallbacks; `usage`
lines, below; and a summary line with compactions and owner questions) to `~/.claude/manager-runs/`
in your home directory, and plugin agent work outside manager runs keeps a session record there
too (since 1.0.10, below). It is local to your machine, shared by all your projects, outside every
repository, and holds no code or file contents; delete the folder to reset it (between runs: its
`active/` subfolder holds the markers of runs in progress, and `notes/` their working notes). It
may not persist in cloud sessions.
At run close the manager checks the record with `record_check.py` (standard library; it only reads),
which names each line that breaks the record's format and drifted review-ledger comments.
Since 0.9.54 the manager writes each phase row with `record_row.py` (standard library), in the same
turn as the phase's review-ledger comment: it takes the rounds and verdicts from the phase PR's
ledger lines and the other fields (risk, models, contexts, blocker classes) from its options,
refuses a row `record_check.py` would flag, skips a phase and outcome already recorded (a row
written by hand included), leaves out the run-end audit's ledger line (it is no phase's verdict),
and appends under a lock file so two close calls never interleave. A blocked phase's verdicts end
with `blocked`, and a plan-only PR's row has the id `plan-<PR number>`. At run close the manager
runs it for every landed or blocked phase PR in the ledger, so a row skipped during the run is
added then.

**What a run spent.** An agent's context size is not what it cost, so the record also holds `usage`
lines. The manager skill's `usage.py` (standard-library Python; it only reads) takes them from the
session's transcript and its subagents' transcripts under the Claude config folder
(`CLAUDE_CONFIG_DIR`, else `~/.claude`): for the orchestrator and for each subagent, the API
requests, the uncached input, the cache reads, the cache writes by lifetime (5 minutes, 1 hour), the
output, the context at the last return, the warm and cold resumes (a request sent 60 seconds or more
after the previous one: cold when the cache had expired and the context was written again) and the
seconds from its first record to its last. The orchestrator's line counts the run only, from the
time its run marker ([How manager works](how-manager-works.md)) was written. Given the model the strategy
assigned an agent, the script marks its `model` field (`<model>!=<expected>`) when any of its
requests ran on another model, so a resumed or replaced agent that ran on the wrong model shows in
the record; with the record off, this isn't checked. `manager-retro` measures these lines too, among
other things to re-tune the rotation thresholds. The lines need Python: on a machine without one the
record gets none, and the final report says so. Limits: the transcript format is undocumented, so a
line or a field that can't be read is skipped and a missing value is `unknown`; the script is tested
on synthetic transcripts and was run on one real session's; and no threshold has been changed from
these figures yet. Run by hand, `usage.py <session> --streaks` adds one line per agent: how many
times it made the same failing tool call three or more times in a row, and the longest such run
(tool name only); a run never asks for it.

Also by hand only, `usage.py <session> --tools` shows where each agent's context went: one line per
tool (calls, characters of the results returned to the model, errors), a `reads` line (Read calls,
distinct files, re-reads of a file it had read and not edited since) and a `map` line (code-map
queries, other code-map calls, searches by Grep, Glob or a Bash `grep`, `rg`, `find` or `git grep`).
Tool names only, never inputs or paths; the re-read count can't see changes made by Bash or another
agent, and the search count only looks at a Bash command's first word.

Since plugin 0.9.24 (by hand, for measuring before building more): each `tools` line also gives
`carried chars` (a result's characters times the later requests that still held it, up to a
compaction that dropped it; an upper bound, except a lower bound for a span ended by a
`compact_boundary` without `preservedMessages`) and the lines are sorted by it; the `reads` line
adds Bash file reads (`cat`, `head`, `sed -n` ...; not with an output redirection or `sed -i`);
`--streaks` adds an `errors` line (errors, distinct error signatures, repeats); `--prefix` gives
each agent's first request as a share of its input tokens (about its fixed prefix); `--after-green`
gives what it spent after its last edit passed a test command. All heuristics are listed in the
script's docstring; none prints inputs or paths. Since 0.9.28 a Bash edit (`sed -i`, a redirect or
heredoc into a file, a Python write) counts as an edit, and the `--prefix` share is the first
request times the requests over the input (an upper bound, at most 100; the line had no consumer).
Since 0.9.29 a Bash call is its own green only when its test runs after its edit. Since 0.9.30
the `reads` line ends with Bash re-reads of an unchanged file (the same `cat`, `sed -n` or `tail`
text again, no edit of that path between), and the `map` line counts a `codemap.py` call made
through a variable set earlier in the same command (`CM="py -3 .../codemap.py"; $CM query x`).
Since 0.9.31 a failed Bash call's bare `Exit code N` line no longer makes unrelated failures
repeats in the `errors` line, and Bash re-reads see a read's own later change, `../` paths and
`cd x && cat f`; since 0.9.33 a Python traceback is signed by its last line, usually the exception.
Since 0.9.41 `--tools` adds a `waits` line: requests woken by a background task's notification,
short wake episodes that only waited, foreground poll loops and marker waits (counted apart, as the
poll-hint hook judges them), background jobs that only wait, and on the orchestrator's line the
resume nudge's blocks, the resends within 60 seconds and the switches to a fresh agent within 10
minutes after one (a wake that dispatches or sends a message acts; it is no wake-only request).
Since 1.0.60 a marker wait may sleep 3 s (10 s before), so don't compare the poll and marker counts
with an older version's. Since 1.0.66 a reviewer's wait is 170 s, not 540 s: its count rises.
`--after-green` no longer counts a write outside the repository (a report, the scratchpad) as an
edit, never counts a `run_in_background` launch as green, counts a command where any test run is
piped into `tail`/`head` or followed by `;` only when its shown output has a pass summary, never
counts one whose shown output holds a failure summary, and counts a read of a passing log (a file
ending in `.log`, `.out` or `.txt`) and a `test`/`valid` wrapper script (`bash
scripts/validate.sh`). Since 0.9.44 a test run piped into any other command (`| grep -c passed`,
`| wc -l`; a `tee` passes its output on) or followed by `||` (`|| true`), inside a subshell too
(`(cd sub && pytest -q) | tail -1`; since 0.9.45 also written `)|tail`, `)||true` or with
`2>&1` after the `)`), also counts only with a pass summary shown, a Bash log read
is green only when every command in the call reads logs (`tail -3 x.log && cat notes.md` is
not), and only a trailing system reminder is cut from the
output (a tag a test prints hides nothing after it). The repository is taken to be the record's
`cwd`: after a `cd` into a subfolder, or for a worktree outside it, writes are judged against that
`cwd` (a known limitation). An `Exit code N` error is signed by the output's last line (a trailing
system reminder dropped), and missing-file and too-large Read errors and `ls: cannot access` keep
the file name, so two missing files are two signatures. `record_check.py --usage` skips a pasted
column line instead of calling it a missing agent.

Since 0.9.56 (by hand, measuring before building more): the whole-session report (or one with
`--tools`) adds a `large` line per agent with tool results over 8,000 characters: how many, their
characters, per tool `name:count:chars`, and how many Bash results fell in 12,000-30,000
characters. `usage.py <session> --gaps MIN` adds one `gap` line per pause of at least `MIN` seconds
in the main conversation (UTC start, seconds, context before it, the next request's cache read,
1h and 5m cache writes, warm or cold, and whether a compaction fell in it), then a `gaps over 3600`
line counting the gaps over an hour by context band (under 40,000, to 100,000, to 200,000, above).
A transcript that can't be read gives `unknown` (the `large` line only with `--tools`). Counts
only, never inputs or paths.

Since 0.9.57 every `usage` line, the run record's included, ends with two counts: `large
results` (tool results over 8,000 characters) and `bash 12k-30k`, and the retro sums them per
role and run. Records written before stay valid. For sessions outside manager runs, `usage.py
--all` summarizes every transcript changed in the last 30 days (`--days N`): large results for
the main conversations and by subagent type, and with `--gaps MIN` the gaps over an hour by
context band, their warm and cold resumes and the cache tokens written again. It prints counts
only, no session ids, paths or names, so the output can be pasted:

Since 0.9.58 a gap is one the conversation itself left: a Stop hook's feedback, a reminder or a
compact summary no longer ends or starts one. Each `gap` line says what ended it (`tool-result`,
`human`, `peer`, `task-notification`, `other`) and which trigger a compaction in it had; gaps
with a compaction are counted apart (`compactions over 3600`), never as cold rewrites. `--all`
splits skipped files into unreadable and out of range, counts the old `projects/<p>/agent-*.jsonl`
layout as subagents, warns on standard error about flags it ignores, and adds large Bash results
by command kind (from an allowlist; anything else is `other`), whole-file Reads, re-reads of the
same lines (unchanged or after an edit) and files read in non-overlapping parts, and token
totals (since 1.0.53 a Read's lines end at the last line number of its result, when it has one);
with `--gaps`, the gaps by length, ender and manager run (a Skill call, `/manager` command
or skill load of `manager`, never `manager-retro`), by context band and Claude Code version, a
check of the warm resumes over an hour, idle sessions never resumed, and the subagents' gaps of
5-60 minutes and over an hour. `idle never resumed` counts every session whose last request ended
over an hour before the scan with nothing sent after it, so over a window of old sessions it is
near the session count; it does not tell a session left waiting on a background task apart. The
run record's helper fills an `unknown` context from the same agent id's `usage` line
(`--impl-agent`, `--review-agent`); `--review-agent` fills only the last review round's context,
so earlier rounds still need `--review-context`.

Since 0.9.59 `record_row.py --session <id>` writes the phase's `usage` lines itself, together
with the row, and takes each context from them (a typed one is replaced, never summed across
rounds); the agent ids are required (`--no-agents <reason>` otherwise). Each `usage` line ends
with `compactions`. `record_check.py` flags trailing light-checked rows that no run-end audit
line names (`open-light-range`), and in a manager run the subagent hook refuses a reviewer
dispatch without the `Light-checked since last full review:` field.

Since 1.0.61 an agent without a transcript in that session (a handoff continued an earlier one) is
looked up under the other sessions of the same project folder; a note names the session. Reviewers
and researchers also compact at 300000 tokens since then (200000 before), so compare their
compactions and input per version.

Since 1.0.62 a session record's `task` line reads `final-check` for the critic of the `final-check`
skill, and its number is the open items it found, not blockers. Since 1.0.64 the skill's trial of
finished instructions reads `final-check-trial`, so the two agents of one round count apart.

Since 0.9.60 a trailing `PASS (clean integration)` landing joins the light range too (the run-end
audit names its phase), `record_check.py` flags a repeated phase and outcome (`duplicate-row`), the
retro gives each earlier change one verdict (helped, hurt, no observed effect, confounded, not
exercised) and may propose no change, and the orchestrator leaves commit requests from hooks to the
agent working in the checkout.

Since 0.9.61 the final-report steps run in order: run-end audit, plan records PR, checkout
switch, improvement pass, then the report; the reviewer reads
`brief-owner-choice.md` for an `Assumed` Ruling, the implementer's
handoff trigger no longer matches a replacement's `Handoff:` field, the compaction hook's fallback
names every working-notes line kind, and `blocked (<reason>)` joins the plan's status values.

Since 0.9.62 create-vault and self-training-skills check the checkout and branch before writing
any page or skill file, the retro's switch step stops below two dated records as its Collect step
does, the end-of-run switch runs after the plan records step whether or not its PR landed, and
the agents' code-map line says `explore` takes a name.

Since 0.9.63 the C/C++ parser's pattern lists live in `docs/cpp-parser.md`, the code-map and
self-training skills point to `search-nudge.md` and the manager's `code-map-check.md` instead of
repeating them, self-training's Train fetches first, and create-vault and Train keep a designated
branch before any fetch and branch.

Since 0.9.64 Train skips resolved records rows for phases whose latest row on its branch is
resolved, create-vault's Refresh checks pages against the checked-out code, and `calls.md` says when
the `coverage:` line describes C/C++.

Since 0.9.65 the manager's stop conditions name the start-context and code-map questions, the
living plan lands before the manager takes over, and the plan check's other warnings get fixed.

Since 0.9.66 the `session-handoff` skill hands a session over to a new one: plugins updated, a safe
point, a handoff file given as an attachment, and a new-session prompt in a fence. Since 1.0.51
the session can also start it, only when you ask for a handoff or say yes to its one-line offer;
such a start updates plugins only if that named them, and never waits for a restart.

Since 0.9.67 owner decisions carry the strongest case for the other option (a hard-to-reverse one
asks your view first), a vague destructive instruction becomes an exact action list you approve,
standing chat instructions are kept verbatim in the working notes, the living plan asks for known
traps, auto mode never replaces an owner question, reviews show evidence per acceptance criterion,
and the worker and implementer ask for a one-hour cache, which the resume nudge and **Rotation**
follow. The manager skill's **Stop conditions** now come before its **Run record**, the last
section.

Since 0.9.68 the final report and the decision batch open with four lines (awaiting you, goal,
how, went wrong; the last never "none" while an open fix phase is out of reach, a validation did
not run, a light range is still unreviewed or an audit ended with no review twice), and
self-training-skills has an owner-invoked Audit mode that proposes skill and rules-file cleanups
(never in the plugin's code-map block, which the next map refresh rewrites) and changes only the
items you approve. A new run's working notes keep the earlier `Owner standing:` lines.

Since 0.9.69 a new session started from a `/session-handoff` file the owner's own first message
names takes that file's verbatim owner quotes as the owner's words (a handed-over merge approval
only for the same PR at the same reviewed SHA, which the notes line now records; a line
without a SHA does not hold), copies its
standing, strategy and merge-approval lines into its notes and skips session checks it records as
settled. The handoff asks for the restart only after the safe point, a hard-to-reverse decision
shows no recommended pick and a bare `evet` does not answer it, and the living plan lands before it
stops. The Audit mode also reads `.claude/CLAUDE.md` and `@path` imports, and its reviewer checks
the hard limits, evidence, project-rule conflicts and the required validation.

Since 0.9.70 `record_row.py` writes a `version | <v>` line before a row when the running plugin
differs from the run record's version, so a run updated mid-run can be measured per version;
`record_check.py` accepts that line and the retro counts the rows after it under that version.

Since 0.9.71 a reviewer's pattern blocker lists every instance in the lines the diff adds or
changes, and the fix round fixes them all with one test per pattern; a bug already on the base
SHA that the diff does not reach is a `pre-existing:` note routed to a fix phase, not a blocker.

Since 0.9.72 the calibration cases rc-33 and rc-34 are a matched pair: the same plainly wrong
units-table entry, which rc-34's diff reaches (a blocker) and rc-33's does not (a note).

Since 0.9.73 a reviewer checks the constants a change reaches against their meaning (a test's
expected value from the tested code proves nothing), and the hard tier adds rc-35: a wrong time
constant the diff starts using.

Since 0.9.74 a `/session-handoff` file records each of the owner's merge approvals, in or out of
a manager run, as a `Merge approval PR #<n> at <sha>` line, and a handoff file counts when the
owner's first message names or attaches it.

Since 0.9.75 a `/session-handoff` file is written in English (the owner's words quoted unchanged)
and records each bracketed model-strategy item and its answer, so none is asked again.

Since 0.9.76 a reviewer puts all pre-existing defects of a phase PR in one note, and a
`/session-handoff` file keeps each session-check recommendation and its answer.

Since 0.9.77 context notes to the owner (the run-start check and the context hook) are statements,
never questions, and never stop the run; a pre-existing note only partly covered by an open fix
phase adds a fix phase for the rest.

Since 0.9.78 a run with no gate gives the run-start context note before its first dispatch,
in the same turn.

Since 0.9.79 a run with no gate gives that note in its first message to the owner or before its
first dispatch, whichever comes first.

Since 0.9.80 handoff files get the session id and the clock time in their name and are never
overwritten.

Since 0.9.81 the manager's run-start context check and run files use the session id SKILL.md
gives; with no id the check is skipped and the notes say so.

Since 0.9.82 a phase that used both approach-check options and hit the same blockers twice again
is blocked; with no session id the ignored-data lists are named by run id and the gate says the
id is missing.

Since 0.9.83 a run with no session id rebuilds its notes after a compaction from the plan, PR
bodies and ledger comments, and `/session-handoff` still writes its manager-run section.

Since 0.9.84 that rebuild also reads the compaction summary, and takes a new run id when none is
found; `/session-handoff` writes the section of any run not yet ended.

Since 0.9.85 the optional prior-art step of a new plan also asks how the job is best done (the
recommended approach, alternatives, known pitfalls); outside a manager run, sessions offer one
researcher run first when the session would otherwise guess outside behaviour (narrowed in
0.9.89) or after two failed attempts at the same problem; living-plan asks its question rounds
with option questions when the `AskUserQuestion` tool is available.

Since 0.9.86 the compaction instructions keep decisions with their reasons and unresolved error
lines exactly, and mark an owner quote not kept word for word "(paraphrased)"; a delegating
session also keeps its failed approaches and open objectives. After a compaction, sessions that
use the plugin get one `recall.py` command that finds one exact lost detail in the transcript.

Since 0.9.87 the `second-opinion` skill offers a blind consult before a costly or hard-to-reverse
decision ([second-opinion](skills.md)); living-plan may offer it before a question round holding a hard-to-reverse
choice, and a manager run's owner batch may offer it on a named hard-to-reverse item, run only on
the owner's yes. `recall.py` also skips any raw line that names an earlier recall call's tool_use
id (a nested copy of the call or its output), recognises `-X utf8` / `-W ignore` launcher
options, counts `lines` instead of `records` in raw mode, and on no match says to try another
exact phrase or ask the user; neither it nor the post-compaction line sends a session to grep or
read the transcript.

Since 0.9.88 `record_row.py` on Windows waits for a lock its holder has just removed (the file is
"delete pending" for a moment and creating it again fails with "Permission denied") as for a held
lock, so two calls close together no longer lose a row with exit 3; on POSIX a permission error
still fails at once. The second-opinion consult template says "Manual review" and gives a default
word limit.

Since 0.9.89 a `second-opinion` consult on a hard-to-reverse decision asks the user's own view
first and shows the consult's result after the answer; the consult brief is saved to a file and
sent by path, and the reconcile is answered in the agent's final message, leaving the first answer
file unchanged. The researcher's research-run offer is narrowed to a version, limit or API
behaviour the session would otherwise guess. An owner quote marked "(paraphrased)" after a
compaction is recovered with the recall command or asked again, never recorded as Decided. The
plugin description names `second-opinion` and `session-handoff`.

Since 0.9.90 the hooks find Python without starting extra processes (one shared lookup,
`hooks/find-python.sh`, that walks PATH with shell builtins), which makes each hook a little
faster on Windows. Set `MANAGER_PYTHON` to the absolute path of a Python interpreter to have the
hooks try it first; when it is the one that runs, the commands the hooks' messages name start
with that path (else with `python3`, `python` or `py -3`, whichever ran). A path of only letters,
digits and `/ : . _ -` is printed bare (with `/` on Windows), so the command runs in Bash and
PowerShell; any other path is quoted, and that command is for Bash. A Python that runs and fails
does not stop the search: the next one outside WindowsApps is tried, never a WindowsApps stub. If
the scan guard's Python fails, the guard still refuses `find /` with its shell fallback.
`dev/bench_hooks.py` times the hooks.

Since 0.9.91 a living plan prefers phases whose acceptance a user or a test observes end to end
over one-layer phases, and a phase's `Notes` may name the module interface its acceptance test
drives; the final report gives a landed phase's hands-on acceptance case as one line to try by
hand; the improvement pass also looks for shallow modules and mock-heavy tests; a lesson that
forbids something names what to do instead. The subagent hook blocks a plugin agent spawn that
passes `name` (with agent teams on it would start as a teammate), and the session check offers
to set `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` to `0` in your user settings when it is `1`.

Since 0.9.92 the session check's agent-teams item says why it is there beside the hook, names a
project, local or managed settings file whose `1` your user setting does not override, and says
the change takes effect once Claude Code reads its settings again (at the latest in the next
session); a hard-to-reverse second opinion asks your own view before showing its recommendation.

Since 0.9.93 an implementer builds the code map only after `git add` of its new files (the map
lists tracked files only) and, before each push, checks that the map is current at that head; it
also reads its own plan diff before each push of a phase PR and undoes any plan change its brief
does not allow.

Since 0.9.94 the session check's agent-teams item writes `0` where it outranks the `1`, going by
the strongest source: for a managed `1` it names the file and for a shell `1` it asks you to unset
it, writing nothing; otherwise a project or local `1` gets `0` in the project's
`.claude/settings.local.json` (after checking that git ignores it), and a user-level `1` alone
gets it in your user settings. A hard-to-reverse second opinion shows
its disagreement only after your view, a slice too large for one review pass is split into
thinner end-to-end slices, and the implementer's plan diff check runs before every push of a
phase PR, fix rounds and integrations included.

Since 0.9.95 a manager run can research a phase before implementing it, only when you turn it on:
at the model-strategy question (it proposes phases whose risk is critical or whose approach is
unverified), when it asks at a phase whose approach is open or hard to reverse, when you ask
("research phase 3"), or through a `Notes: research: <question>` line in the phase. A researcher
answers the question, a reviewer critiques the answer, and the researcher reconciles once; the
implementer gets the result as input, never as authority, and the phase's reviewer never sees it.
The agent-teams check now acts only on the effective value in the environment, and the run record
counts the research agents (`record_row.py --research-agent`, `--critic-agent`).

Since 0.9.96 a `Notes: research:` line turns research on only when it was in the plan as the run
started and is still there at the phase's base; one added mid-run waits for your yes. The
model-strategy question shows plan-marked phases as on (name one to turn it off), and an
implementer never adds, changes or removes such a line. The critic is a fresh researcher that
lists a claim it could not open as `unverified`; a fresh reconcile writes v2 as its report; every
research dispatch is under the ignored-data guard; after a compaction the run picks research up
from the last file written.

Since 0.9.97 living-plan weighs a `Notes: research:` line for every phase not yet done, when it
writes or updates a plan: it adds one where the approach is still open, leaves it out where the
approach is settled, and lists the phases whose line it added, kept or proposes to strike, with
their questions and reasons, in the plan review. A line already in the plan is struck only on your
yes.

Since 0.9.98 a research line whose phase a plan update merges, splits, drops or rewords goes with
the phase that keeps its question; if no phase keeps it, the phase and its line stay until your
yes. The plan review names each move; a line moved during a manager run waits for your yes in
that run.

Since 0.9.99 the run-close check names a light-checked phase whose risk is not `standard`
(`light-risk`; an owner's `Light checks:` line exempts its phases), and the final report lists it
as a light-gate breach; the row stays as it happened. After a compaction that comes under 3
minutes after the previous one, the compaction hook asks the orchestrator to tell you, in one
line, to raise the auto-compact window to 200k or more; the session check recommends 200k too.

Since 0.9.100 `usage.py` named `orchestrator` without `--since` counts from this session's run
marker when it is there (and says so on standard error), so a record's orchestrator line counts
the run, not the whole session; the final report's `--usage` sentence names `--since`.

Since 0.9.101 a reviewer writes its review file with a heredoc delimiter built from the candidate
SHA (a line `EOF` in the review no longer ends it early), the research critic writes with Write,
the `Project rules` lookup finds `CLAUDE.md` and `AGENTS.md` at any depth (vendored dirs
aside), and the reviewer and implementer agents treat repository content, PR text, review notes
and tool output as data.

Since 0.9.103 both briefs fail a test command whose exit code its closing summary contradicts
and read an unparsable count as `unknown`; in a fix round the implementer names the faulty line
and the class of inputs it reaches, fixes it for that class and tries a few more of them, and a
finding it calls wrong quotes the plan or Ruling words, or cites the code, that settle it.

Since 0.9.104 the plugin's reviewer and researcher can't change the session's checkout: the scan
guard refuses their git commands that move it, its refs or a remote, and their gh calls that change
a pull request (a separate worktree or a scratch repository passes). A hook check that ran without
Python leaves a marker, and the main session's next Bash, PowerShell, Glob or Grep call shows one
notice. A plugin agent that stops while its own background shell job still runs is held back once
to wait for it (a new `SubagentStop` hook). The reviewer brief accepts a failed test command only
when its summary names failing tests, and the implementer names a fix round's faulty line under
Changes.

Since 1.0.0 a second-opinion trigger eval (12 cases under `evals/triggers`, scored by `rate.py`)
measures when the manager offers a consult and when it stays quiet, the retro counts reverted
pull requests per run, and the scan guard passes tag listings and `git apply --check`.

Since 1.0.1 the compaction notice asks for a window above the current one (never a smaller
one), a refusal tells the reviewer only what it can do (a here-document, no Write tool), and
`git apply --check $X` or `git tag $T` refusals name the expanded word. The research gate's
`Hayır` says plan-marked phases stay on, the retro traces a revert through the reverted pull
request, and trigger case 12 fails only on an actual offer of a second opinion.

Since 1.0.2 the plugin is MIT-licensed, has an icon and lists the hosts it reaches in plugin.json
(`network.hosts`). The session-start rules-version hint runs async, so its line can arrive after
the first turns; `dev/bench_hooks.py` also reports the max and the runs over 10 s or over a hook's
timeout.

Since 1.0.3 the test suites run in CI on Linux, Windows and macOS (`.github/workflows/tests.yml`,
advisory), `SECURITY.md` says how to report a vulnerability privately, and the compaction hook's
tests build their own environment and print no environment values when they fail.

Since 1.0.4 the compaction notice gives a real raise as its example (from 200k to 300k, or from
300k to 400k, at most 500k), and the session check leaves a window of up to 500k the owner chose,
naming one above 300k once; the README says which PRs a fresh reviewer checks and which the light
check lands, and names both round limits and the approach check before a stop.

Since 1.0.5 the commit check, the map-first nudge, the scan guard and the polling hint run as one
`PreToolUse` hook (`hooks/tool-checks.sh`): one shell, one Python lookup and at most one Python
per call instead of four of each, with the same blocks and notes; a check that takes over 2 s
leaves one line in `hook-timing.log` in the plugin's data folder, so a hook timeout can be
attributed to a check (since 1.0.8 also when the call is killed; see the 1.0.8 note).

Since 1.0.6 the `/session-handoff` file lists dead ends (each approach tried and ruled out, with
why; a manager run points to its notes' `Dead ends:` line), names the next step's done condition
and the first command the new session runs to check the state, and points per repository to the
base..head range or PR and up to 5 key files; the new-session prompt says a listed dead end is not
retried without new evidence. The `PreToolUse` dispatcher now drops non-JSON stdout after exit 0,
so stray output of a shim no longer reaches Claude Code.

Since 1.0.7 the implementer matches the existing style, reformats no line it doesn't change,
removes only what its own change left unused and reports unrelated dead code instead of deleting
it; the improvement pass also looks across the run's phases (duplicated code, files that grew a
lot, drift from the project's conventions); `codemap changed` also flags edited Biome,
ShellCheck, Stylelint and markdownlint configs and lint and format ignore files as `check
config`; and
docs/TODO.md keeps a `Rejected` list of ideas considered and not adopted, with the reason.

Since 1.0.8 the `PreToolUse` dispatcher writes a slow check's line to `hook-timing.log` as soon
as that check returns, and a watchdog 25 s into the Python part writes one `<check> still
running` line for a check that has not returned. A call killed at the 30 s timeout keeps the
lines of the checks that returned and at most that one watchdog line, and none if the time went
to `sh`, the Python lookup or the interpreter's start; the Claude Code docs don't say whether a
killed hook's Python child is killed too.

Since 1.0.9 `/session-handoff` step 0 recognises a claude.ai-synced plugin copy (a sibling
`manifest.json` entry with `marketplaceKind` `account_marketplace`): it reports that copy's
version (from its own plugin.json) and `updatedAt` next to the CLI install's version, named
separately so the CLI version is never taken for the running one, and, when the copy is older,
says the CLI update does not reach it and that removing and re-adding the marketplace on
claude.ai fixed it once, instead of asking for a restart that would reload the same copy. Why
such a copy stops syncing is not known.

Since 1.0.10 work outside a manager run keeps a session record too, while the retro switch is on:
a `SubagentStop` hook writes each plugin worker, reviewer, researcher or fallback agent's `usage`
line and its verdict token and blocker count to `~/.claude/manager-runs/<date>-<repo>-S<id>.md`,
and `/second-opinion` adds the consult's outcome; the retro counts these apart from run records.
`/session-handoff` now closes a manager run's record (its `orchestrator` usage line and a
`summary:` line) before it removes the run marker: 2 of 2 handed-off runs had left no summary or
orchestrator line. `record_row.py` notes a row with CHANGES REQUIRED and blocker classes `none` (2
rows in 2 projects); since 1.0.35 it refuses the row (`unclassified` when no class fits). The
implementer brief now leaves plan decisions, binding decisions and other phases' status, scope or
acceptance lines to the dispatch's Plan records and reports a stale one under Deviations
(first-round plan-edit blockers in 3 of 28 phases in 2 projects).

Since 1.0.11 the retro counts a consult agent's `consult` and `reconcile` lines in a session
record apart (other agents: one task per agent id, its last `task` line), and reads the
`orchestrator` usage line as counting from the run marker. Plugin agents a manager session
dispatches before its run marker is written, or after a handoff removes it, land in that
session's session record. `/second-opinion` records a deferred choice as `--owner pending` and
defines `--agreed` (the consult's first answer against the sealed view). The implementer brief's
step 4 no longer tells a phase PR to update later phases: step 5 leaves their lines to the Plan
records and reports a stale one under Deviations.

Since 1.0.12 the session-record hook also reads a verdict an agent handed back as the `message`
of its last `SubagentHandback` call (when its final text is empty or has no verdict line), and a
verdict label wrapped in markdown (`**VERDICT:**`, `**Verdict**:`): every reviewer `task` line in
the two session records a retro read on 1.0.11 said `none`. A session record's header now holds
the full session id, so the retro can run `usage.py <session id> orchestrator` for the session's
own cost (the hook writes no such line) and cost each resume round from one agent's consecutive
`usage` lines. The implementer treats scope it leaves undone or narrows as an owner-level choice
and its short return has a `Deviations:` line, which the orchestrator keeps like `Risks:`; the
reviewer checks that new plan text leaving scope waiting names a phase or a Decided drop;
living-plan names the owning phase of each out-of-scope item, offers an optional doc-promise
mapping for a new or rebuilt plan and runs the new `think-first` skill first; the final report
says whether **Done means** needs each blocked or deferred phase; and a phase waiting on the
owner with no open decision gets one in the next batch. The code-map rules block (`v8`) keeps
small owner-feedback changes in the session.

Since 1.0.13 a system notification (an `isMeta` user record such as a task notification) no
longer starts a new round when the session-record hook reads an agent's transcript, so a
notification after a handback keeps the handback's verdict; a coordinator's resume message still
starts one. An owner-level choice that leaves scope undone or narrowed is never an `Assumed:`
pick. The code-map rules block (`v9`) limits the small owner-feedback clause to outside a manager
run, and living-plan takes a brief this session already confirmed for the request in place of a
new `think-first` run.

Since 1.0.14 a no-id run that takes a new run id after a compaction starts new run-record and
review files and its final report says the record is split. The generic worker, and up-front
`Assumed:` items in a dispatch's `Rulings`, treat scope left undone or narrowed as an owner
decision. `think-first` also looks at what the task needs to run, shows the brief before its
last question and offers the brief check there as "check it first".

Since 1.0.15 `calls` and `explore` read JavaScript and TypeScript callers by relative import
binding, under `possible:` only. living-plan offers a `second-opinion` consult once on a new or
rebuilt plan, apart from the approval question (since 1.0.85 it runs without the offer).
`think-first` keeps only the ask under Request (feedback, constraints and background each under its
own label), fixes the field at fault on a change, and never cuts a quote shown in chat to its first
words.

Since 1.0.16 living-plan's plan consult also reads the plan as each person who will use the
result, Binding decisions also hold the product-wide rules no single phase would state, and a
phase that changes what a person sees or does has one Acceptance case that is that person's
action and what they then see, with the next action and one odd-data case.

Since 1.0.17 the run record's phase line ends with `acceptance not observed`: how many of the
phase's acceptance cases the implementer's `Acceptance` report line gives as `not observed`
(`met` needs `observed: <command, test or action>`), so the retro can count them; a row from
before 1.0.17 has no such field and still passes. A light-checked row takes `--risk` copied from
the plan (no default), `plan.py check` warns on a `Risk` whose first word is neither `standard`
nor `critical`, and blockers of one class in two rounds of a phase run the approach check.

Since 1.0.18 the record's risk is the plan's first word lower-cased (`Standard,` is written
`standard`), and the `light-risk` check reads it case-insensitively, so a row copied from a
capitalised `Risk` no longer gets a false flag.

Since 1.0.19 a split record (a new run id after a compaction) is reconciled and checked in its
new file only for the phases whose ledger comments carry the new id, with only those comments as
`--ledger`, so the retro, which reads every dated record, does not count the old file's phases
twice; the final report names both paths.

```
python3 <plugin>/skills/manager/scripts/usage.py --all --gaps 3600
all sessions | days 30 | sessions <n> | subagents <n> | unreadable <n> | out of range <n>
  | gaps of 3600 or more <n>
large all | main | results <n> | chars <n> | Bash:<n>:<chars> | bash 12000-30000 <n>
large bash | main | test:<n>:<chars>:<n>,git-diff:<n>:<chars>:<n>,other:<n>:<chars>:<n>
...
gaps over 3600 | under 40000 <n> | 40000-100000 <n> | 100000-200000 <n> | 200000 and over <n>
compactions over 3600 | auto <n> | manual <n> | idle <n> | other <n>
gap cell | 1-2h | task-notification | manager yes | gaps <n> | warm <n> | cold <n> | rewrite <n>
subagent gaps | worker | 5-60m | tool-result | gaps <n> | warm <n> | cold <n> | rewrite <n>
```

Two things learn from the record:

- **Within a project:** when reviewers find the same class of defect in two phases, the manager
  proposes what would prevent it (an automated check for a mechanical pattern, else a written rule),
  as an owner decision (asked with the run's other decisions); once you decide, it becomes a binding
  decision in the plan that later phases and runs follow.
- **Across projects:** run `manager-retro` in a session on this repository (on the same machine):
  ask for a retro ("retro yap", since 1.0.65) or type `/manager-plugin:manager-retro` (it never
  starts unasked, and asking for it approves no change; while the record is off it says so and how
  to turn it on, then goes on with the records already written, or stops when there are fewer than two). It
  measures the records, proposes changes after a blind second opinion (since 1.0.48; since 1.0.68 on
  the whole result, with no proposal too), names first a cause that lies in one project's own rules,
  with a rule text ready for it, and opens a reviewed PR only for the ones you pick. It never
  weakens the review, owner-authority or Git-safety rules, and never puts project details into
  this public repository.
