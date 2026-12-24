# Parallel phases

Read by the manager skill when the owner asks for parallel phases, and again after a compaction
while the `Parallel phases:` working-notes line stands. **Integration method**, **Exclusive
resources** and **Rotation** are in `dispatch.md`.

**Parallel phases** (the exception to **Sequential phases**; only when the owner asks for them).
They need a permitted integration (**Integration method** not none) and no single designated
push branch; otherwise tell the owner they run sequentially. If both hold, first tell the owner in
one line that parallel phases shorten wall-clock time but cost more tokens, since each landing
makes the other open phases integrate again, more often the more run at once; go on only on a
yes, kept as a working-notes line `Parallel phases: <ids>; agents: <n | no number>; floor: <free
memory the owner gave | none>; owner: "<words>"`. Until the owner answers, the sequential order
continues. A wave is every phase started until none is open; a phase that is blocked or whose
landing waits for the owner isn't open. Per wave:
- **Limit.** At most 3 ready phases at once, each in its own clone or worktree, never the shared
  checkout (a worktree: the briefs' `brief-worktrees.md` rules), each dispatch's `Project` naming
  it. If the owner gave a number, it replaces the 3 and counts running agents: implementers and
  reviewers together, resumed ones too; one that has returned doesn't count. With an
  agent number reached start nothing; without one, at 3 open phases only a new phase waits, and
  reviews and fix rounds of open phases go on. A limit from **Memory low** counts like the owner's
  number. Never stop an agent to make room.
- Each dispatch's `Rulings` list the paths the phase expects to touch; phases whose paths overlap
  run one after another.
- **No waiting.** Act on each return by itself: its review, its fix round after CHANGES REQUIRED
  or its landing starts at once, never held for the rest of the wave.
- **Start order**, when a slot is free: first waiting work of open phases, the closest to landing
  first (a review before a fix round); then the ready phase that the most unfinished phases depend
  on, directly or not; a tie → the lowest-numbered. The lowest-numbered-ready order (**Phases and
  scheduling**) yields to this and to the land order below only inside a wave.
- Each is a normal `manager-plugin:implementer` dispatch (never `manager-plugin:worker`) with the
  implementer brief's fields plus `Parallel: yes` (the reviewer's too; both briefs then read
  `brief-parallel.md`), its own branch and PR, and its own review (or light gate), exact-SHA
  verdict and landing. Project-specific rules go into the `Rulings` field, never into a separate
  brief that replaces the implementer brief.
- The plan stays out of the phase PRs: `Plan records: none`, no status line. A phase counts as
  `done` for scheduling (**Phases and scheduling**) once its PR is MERGED and the landed-tree check
  (4a) passes. Its status line and plan-row text (from its report) and any Plan records go only
  into the wave's plan-only PR after its phases land (`references/plan-only-pr.md`: normal
  review, the strategy's cheapest allowed model). Generated code-map pages stay in the phase PRs.
  Write each run-record line in the same turn as that landing's ledger comment, through
  `scripts/record_row.py` with the phase's agent ids (`references/run-record.md`).
- Land order, when several candidates may land: least path overlap with the other open phases
  first, then the smallest diff (`git diff --shortstat`).
- Each landing makes the other open phases stale. One still being implemented or fixed takes the
  new head in at its hand-over (`brief-parallel.md`): no `INTEGRATE` line, not counted. Any other:
  the same implementer integrates it when step 2 or 4a step 3 finds it stale, not at every
  landing, with its own `INTEGRATE` ledger line, counted under **Brakes**.
- **Base SHA.** At step 2, after the fetch, a parallel phase's base SHA is `git merge-base
  origin/<default> <candidate>`, never the reported one; the dispatched base must be an ancestor
  of it. Use it for the scope check, the light gate and the reviewer's dispatch. If it moved, list
  the rules files again as on it (`references/establish-state.md`, item 3).
- **Locks.** Only for a resource that the project rules or the owner name and that keeps no state
  between steps (a build, static analysis, a browser, a stack each phase runs under its own
  names). Add to the `Rulings` of both dispatches `Lock <resource>: <path>`, the same absolute
  file path for all, outside every repository:
  `<home>/.claude/manager-runs/notes/<run-id>-lock-<resource>`.
  Everything else (a shared database, one shared stack, a port, a resource nobody named):
  **Exclusive resources**. On each return, list this run's locks and read each one's line
  (`<phase> <role> <process id of the holder's script>`). One whose agent no longer
  runs (a replacement has another process id) is left over once, checked in this order, that script
  is dead (`kill -0 <process id>` fails) and its step's process is gone. Remove it only with this
  one command, which spares a new holder:
  `[ "$(cat "<lock>")" = "<the line you read>" ] && rm "<lock>"`. Alive, can't tell, or empty (its
  line not written yet, or a full disk) while agents run → leave it; it counts as held. With no
  agent running, one still empty after a minute goes with `[ -s "<lock>" ] || rm "<lock>"`; one you
  can't tell about is an environment problem (`verify-candidate.md`).
- **Memory low.** With a floor the project or the owner gave: read free memory before each dispatch
  or resume; below it start nothing while another agent runs, and read it again at each return.
  With or without a floor, when an agent reports a step that failed for lack of memory, the limit
  becomes the number of agents running at that moment, the reporting one included, less one, at
  least 1, for the rest of the wave; write it into the `Parallel phases:` line as `agents: <n>
  (memory; owner's: <n | no number>)`. With no agent running one may always start; a step
  that fails so with one agent alone is an environment problem (`verify-candidate.md`). Never drop
  a test for it.
- **Environment back.** After a crash of something agents share (Docker and the like) and its
  repair, tell each running agent that uses it, once: `<name> went down and is back; re-run the
  step it broke.` A returned reviewer lacking only that validation: `review-round.md`, **Validation
  `not run`**.

**Clean integration** (parallel phases, merge integrations only: a rebase integration always gets
a fresh review). After such an integration by merge, your own check replaces the fresh review when
all hold (any miss or doubt → a fresh review, as in 4a step 3):
- `git rev-list --first-parent --count <reviewed>..<new>` is 1, and `git rev-list --parents -n 1
  <new>` gives `<new> <reviewed> <default-head>` (the default head the implementer integrated);
  a fix commit after the merge (`brief-parallel.md`: validation on the integrated tree failed)
  fails this, so that candidate gets a fresh review;
- git 2.38 or later (`git merge-tree --write-tree` exists; else a fresh review): `git merge-tree
  --write-tree --name-only <default-head> <reviewed>` exits 0 and its first line equals `git
  rev-parse <new>^{tree}`. With a `Code map` command, compare instead with `git diff --quiet
  <first line> <new> -- . ':!<map>' ':!<map dir>/'` (`<map>`: `.codemap.json`'s `map` at `<new>`,
  `<map dir>`: it without `.md`), and an exit 1 counts only when every conflicted path it lists
  is under those two; the report's `conflicts:` line must agree;
- the implementer's reported full validation at `<new>` passed (commands with exit codes; with a
  `Code map` command, `<code map> check` among them), as for the light gate.

Post the `INTEGRATE` line, then `review-ledger <run-id> round <k>: PASS (clean integration) at
<new>; reviewed <reviewed>; blockers: none` with one more line in the same comment: `Light check:
validation implementer; light range base <sha>` (the base as for a light check), and land as in
4a, pinned to `<new>` (it stands for the reviewed SHA). The landed change joins the **Light
range** (`references/review-round.md`), so the next full review or the run-end audit covers it.
