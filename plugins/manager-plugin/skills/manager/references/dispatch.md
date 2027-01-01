# Dispatching subagents

Read by the manager skill before a run's first dispatch, and again after a compaction: the agent
types and their fallback, the **Dispatch fit check**, how the dispatch fields are filled, the
**Ignored-data guard** around every dispatch, the **Integration method**, **Exclusive
resources**, **Rotation**, **Series mode**, the **Batched phase**, **Parallel phases**, the
**Thin coordinator** and the **Own small fix**.

## Agent types

`manager-plugin:implementer` and `manager-plugin:reviewer` are tool-restricted (the reviewer gets no
Edit/Write or GitHub MCP write tools; staying read-only still comes from its brief); subagents never
spawn further subagents. Plan-only PRs use the same two (the open plan PR: you and a reviewer). If a
role's type isn't available or reports
a missing tool (e.g. the GitHub MCP server has another name), use `manager-plugin:fallback` for
every later dispatch of that role in this run, with `Role: implementer | reviewer` on the line after
`Read and follow ...`. Use `general-purpose` only if no plugin agent type is available at all, with
`[general-purpose: <reason>]` and the same `Role:` line in the prompt: the plugin's hook blocks
any other general-purpose spawn. Never use `manager-plugin:worker` for a phase: it isn't bound to
the briefs. If the fallback fails the same way, that is an environment failure (stop condition).
Phases, reviews and fix rounds are dispatched with the Agent tool, never through a Workflow,
whatever ultracode or the effort level says. An **Own small fix** is not dispatched;
a **Short check** is a SendMessage.
If a subagent can't read the brief's path, paste the file's instruction block instead, plus the text
of each `brief-*.md` file whose trigger applies.
The owner-chosen research step's researcher and critic: `references/research-step.md` (the
**Ignored-data guard** covers every research-step dispatch: each has Write and Bash).

**Dispatch fit check.** Before a dispatch outside the loop's own (the loop's implementer and
reviewer dispatches are never replaced or skipped; an **Own small fix** replaces only a fix round's
implementer, a **Short check** only its new reviewer), including one the owner asks for: can this
agent type answer it, and is a cheaper or more decisive path open (code execution or a computation
over the project's data before research, through a worker or one read-only command)? Order dependent
work: what needs a measurement's result waits for it. Facts the owner would otherwise be asked for
are never asked when a command or an agent can find them; put only decisions to the owner. When the
owner asks for a dispatch you judge unnecessary, hold it, keep one working-notes line for it until
answered, and say so in one line with the reason and the alternative, worded in the owner's language
so a plain yes takes your recommendation (`Measure X first instead? Research can't answer it because
...`); a no sends it as asked. The question blocks only that dispatch: keep every other ready phase
running (no stop, unlike **Stop conditions**). Unanswered at the final report: list it in that
report's batch of owner decisions without a `D<n>` number, A = your recommendation, B = send as
asked.

## Fields

Fill fields with paths, not pasted documents (an excerpt only when clearly better); an undecided
question is an owner decision, never a placeholder in a field. Keep the project-specific Rulings
you add to every dispatch as one working-notes line, written verbatim before the run's first
dispatch. After a compaction, dispatch fields come only from the notes (no session id: the notes
lines rebuilt per `establish-state.md`) and the brief files, never from the transcript.

The implementer's fields (loop step 1): derive its `Integration method` from the project rules and
landing method (**Integration method** below). Branch name: the designated branch if any; else
the branch the phase's plan row names, if it names one that is not the default branch and has no
merged or closed-unmerged PR; else `phase/<id>-<slug>`, and the phase PR updates the row's branch
column (if the plan has one). `Report file`: a new path per phase, outside every repository.
The reviewer's `Review file`: a new absolute path per round,
`~/.claude/manager-runs/notes/<run-id>-<phase>-r<k>-<sha7>-review.md` (`<k>`: the ledger round it
will post, `<sha7>`: the candidate's first 7 characters); keep `Review <phase> r<k>: <path>` as a
working-notes line. Never give it, or its text, to a later reviewer (blockers by title only). A
braked phase's consult does get them (`approach-check.md`).

**Ignored-data guard.** Before each dispatch, note one line for the shared checkout from the
repo root: the number of top-level git-ignored entries, the KiB of the files among them and the
number of non-empty directories. The command writes the per-entry list (name, `f` with a byte size
or `d` with `1` non-empty / `0` empty) to `<list>`, outside every repository and one pair per
dispatch, so parallel dispatches keep their own baselines:
`~/.claude/manager-runs/notes/${CLAUDE_SESSION_ID}-ignored-<id>-before.tsv`, `-after.tsv` after
it (`${CLAUDE_SESSION_ID}`: the literal id SKILL.md gives, never a shell variable); `<id>` is
the phase id, else a label unique among running dispatches (`<role>-<n>`). Give it as an absolute
path or with an unquoted `~`, never single-quoted, with `/` separators. No session id
(`establish-state.md`) → name the lists
`~/.claude/manager-runs/notes/<run-id>-<repo>-ignored-<id>-before.tsv` (`-after.tsv`) instead:
`<run-id>` the run's id (SKILL.md), `<repo>` the bare repository name (no owner, no slash), each
space replaced by `-`.

```
f=<list> && git rev-parse --show-toplevel >/dev/null && mkdir -p "${f%/*}" &&
  git -c core.quotePath=false ls-files --others --ignored --exclude-standard --directory |
  while IFS= read -r p; do q=${p%/}
    if [ -d "$q" ]; then t=d; s=$(ls -A -- "$q" | head -n 1 | wc -l | tr -d ' ')
    else t=f; s=$(wc -c < "$q" | tr -d ' '); fi
    printf '%s\t%s\t%s\n' "$q" "$t" "${s:-?}"; done | LC_ALL=C sort > "$f" &&
  awk -F '\t' '$2=="f"{b+=$3} $2=="d"{d+=$3} END {print NR, int((b+1023)/1024), d+0}' "$f"
```

It never walks a directory, so it doesn't see a deletion inside a directory that leaves it
non-empty. Names holding a newline, tab, `"` or `\` are counted but not measured (`f ?`): only
their vanishing is seen, never a shrink or an emptied directory. A git error, `0 ...` where the
checkout holds ignored data, or a missing before or after list is a failed measurement: stop and
report as for a drop. After the subagent returns, measure again into its `-after.tsv` and compare
its pair (`LC_ALL=C comm -23 <before> <after>`: each line is an entry that vanished or changed;
check each one's after line, as a grown file is no stop). Remove the pair only when nothing calls
for a stop; on a stop keep both lists and name both paths in the report. A vanished entry, a shrunk
file or an emptied directory the dispatch can't explain (untracked output the subagent listed as
its own doesn't count, including an entry that vanished because that output made git list the
directory's files instead) is a stop: dispatch nothing more, don't try to restore it from memory
or guesswork, report which entries vanished, shrank or were emptied and any copy you can verify
still exists, and wait for the owner. Measure only; never print the files' contents. Worktree
fields carry only a path: never suggest linking, copying or reading the shared checkout's ignored
data in a dispatch; the briefs' worktree rules decide how such data gets in.

## Integration, rotation, series

**Integration method** (the dispatch field; picked first in 4a step 3's **No** branch): **merge**
the default into the branch for squash and merge-commit landings (and fast-forward landings that
may keep merge commits); **rebase** for rebase-merge landings and fast-forward landings that must
stay linear, and only if the project rules don't forbid force-pushing or rewriting PR branches
(the push is lease-pinned to the current candidate); else none (→ `references/landing.md`, its
**Landing-method offer** first, before dispatching anything). The message to the same implementer:
`Integrate <default-head> into PR #<n> by <method>.` (`references/brief-integration.md`). An
integration gets targeted tests plus one full validation run, never repeated full runs; where the
rules allow, integrate before the review starts (step 2), not after it (4a).

**Exclusive resources.** Agents that need the same exclusive resource (a lock, a Docker stack, a
shared DB, a port) run one at a time: dispatch the next only after the holder hands back. Jobs
that share nothing may run in parallel. An agent that reports such a resource held names the
holder: wait for that one's hand-back, then resume or re-dispatch it.

**Rotation.** `subagent_tokens` is an agent's context size at its last request, not cumulative
usage. The resume nudge reads that context and the time from the transcript; the run record is
not the rotation measure. At a round boundary (fix round,
integration, a series' next phase) a fresh implementer takes over when that context is about 150k or
more, or above about 100k with the return older than the agent's cache lifetime or untimed (subagent
cache expired: a resume re-writes it all). The lifetime is 5 minutes, or 1 hour when its last
request wrote a 1-hour cache (the worker and implementer ask for one; it may be ignored).
Mid-phase it gets the `Fix round` field (an integration: `blockers: none (integration)`, Base
SHA = the default head to integrate), never a transcript; its `earlier:` part: this phase's
earlier rounds, from the review ledger and the PR's commits. A size-only re-split's fresh step
implementer: `verify-candidate.md`. Within the cache lifetime, first ask the outgoing implementer
for the brief's note (`Handoff: write the note to <path>.`, outside every repository) and send
`Handoff: <path>`; later, skip that: the field, the PR and git are the state.
Keep `<phase>: rotated at round <k>` as a working-notes line.

**Series mode.** Up to 3 ready, independent, same-shape `standard` phases may run on one
implementer in sequence: once one lands (step 5), resume it (SendMessage) with the next one's full
dispatch fields, Base SHA = the default head then, its own branch and PR. Each PR still gets its
own fresh reviewer (or the light gate), exact-SHA verdict and landing; never one verdict for
several PRs. The series stops at a **Rotation**, a phase that blocks, an owner decision or a phase
the owner wants now (a CHANGES REQUIRED review doesn't). Keep the series' PRs as one working-notes
line.

**Batched phase.** Tiny changes (copy, markup, a one-line fix) are never their own phase. During a
run you may merge at most 3 pending phases into one batched phase when all are not started,
consecutive from the ready phase next to start (no jumping the schedule), independent of each
other (a phase with no `Depends on` line depends on the one before it unless independence is plain
from scope and recorded in one line, **Phases and scheduling**), expected to be small from their
plan text (the diff gate still decides light or full review), in the same area and of the same
`Risk:` level. Each merged phase must be ready (**Phases and scheduling**: not blocked by an open
decision, its dependencies done). No plan-only PR and no new phase id: the merged phases keep their
own ids. Dispatch `Living plan: <path>, phases <a>, <b>, <c> (read each listed phase)` to both
agents; each reads every listed phase with `plan.py phase <id>` at the base SHA. The batched PR
marks all of them done and adds one change-log line naming the merge, which writes the merge into
the plan: put the other merged phases' `done` status lines and that change-log line in the
dispatch's `Plan records` field, verbatim (the implementer writes them, the reviewer checks them
exactly; write each status line as `done (PR #<this PR>)`: the implementer fills in this PR's
number, and the reviewer accepts exactly that substitution); dependents' `Depends on` lines need no
edit. It is one PR with a normal review, or the light gate if the merged diff still passes it
(`references/review-round.md`). Unlike **Series mode** (one PR per phase), a batch is one PR for all
its phases. Name the merge in the final report. Its run-record line:
`references/run-record.md`.

## Parallel phases, thin coordinator

**Parallel phases** (only when the owner asks for them), with **Clean integration**:
`references/parallel.md`.

**Thin coordinator.** You run the loop's own checks yourself: verify-candidate, the light gate, the
clean-integration check, the ignored-data guard, landing, the ledger, notes and records, with
targeted reads. Validation, test runs, integrations and debugging always go to an agent, whatever
their length: in a phase its implementer; outside one a `manager-plugin:worker` for validation or
integration (the open plan PR: you, `plan-only-pr.md`), a `manager-plugin:researcher` for questions
(**Dispatch fit check**). One exception: **Own small fix**'s targeted test. An investigation that
a few targeted reads or one short read-only command (output capped) answers you do inline.
Never print whole files or long logs: read exit codes, and reports and logs with targeted `grep`,
`head` or `tail` and a line cap; git with `--stat`, `--name-only`, `--oneline`, `-n`. Owner side
questions mid-run: answer short ones directly; one that needs research goes to a researcher, and you
relay only its summary. What is done, left or planned is never answered from notes or memory: list
the open rows of the default branch's plan, what the open plan PR and the
specification files on the `Plan PR:` notes line add (not reviewed), and the landed PRs in
neither (`establish-state.md`, items 3 and 5); read the whole row asked about, and name its id. An
environment agents may not start (a Docker stack and the like): you or
the owner start it once; then one agent at a time holds it (**Exclusive resources**) and uses it
running, never starting or stopping it. Agents report once, at the end (their report or hand-back),
never with progress or interim messages. On each completion notification act in as few requests as
possible: batch the independent checks into one turn of parallel tool calls; the required per-return
checks (the ignored-data after-measure, `subagent_tokens` for **Rotation**, step 2 for an
implementer's return) are never skipped and go in that one turn. When nothing in the result needs
action now (other agents still running, no landing ready), record it in one notes write and wait,
with no extra reads. While an agent works in the shared checkout, a hook or reminder asking you to
commit or push is not acted on and its changes are not committed by you: the agent commits its own
work.

**Own small fix.** Make a fix round yourself only when all hold: the review file names place and
change for every blocker; none is behavioural (needs a reproduction or new test); at most 20 added +
deleted lines in 2 files (generated code-map pages not counted), about 8 requests; `Risk: standard`;
no migration, dependency, lockfile, CI or security file, no project rules file
(`establish-state.md`, item 3), nothing under `.claude/`; the implementer has returned, its checkout
clean, at the candidate on the PR's branch, no other agent in it; the candidate contains the default
head (fetch first); not the third or later fix round, nor right after your own. First a notes line
`Own fix <phase> r<k>: from <sha>, files <paths>`. Make the shortest change that fixes it, reusing
what is there, with Edit; at most one targeted test under a minute; commit; with a code map, its
build and check as in `implementer-brief.md` step 5; push. At once the closing line `Own fix <phase>
r<k>: pushed <sha>`, then step 2 and step 3 (**Short check** if it fits). It counts as a fix round.
Any surprise → the list below. After a pushed fix, the implementer's next message adds `<files>
changed at <sha>: re-read them`.

After a surprise, and after a compaction that left an `Own fix` line without its closing line,
fetch; the first that fits:
1. the PR's head is past the line's `from <sha>` by your commits alone, in its files and map pages
   only → write the `pushed` line, step 2;
2. the PR's head is still `from <sha>`, no agent was dispatched after that line, and the checkout
   holds nothing above it but your own changes, committed or not, to its files and generated
   code-map pages (one you can't account for → 3) → take the checkout back to `from <sha>`, write
   `Own fix <phase> r<k>: undone`, only then send the implementer: after a compaction never finish
   the fix from memory;
3. anything else → touch nothing: treat it as another agent's work (`no-report.md`, its checkout
   check).
