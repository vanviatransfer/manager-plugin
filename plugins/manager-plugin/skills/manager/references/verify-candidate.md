# Verifying the report and the candidate

Read by the manager skill at loop step 2, every time a report or a candidate is verified.

After an **Own small fix** there is no return: only the git and PR checks below.

The return must have every field of the brief's short return (the full report when `Report file`
was `none`); if any is missing or inconsistent, ask the same implementer once for exactly those
fields. From the report file, read only the part a decision needs. A short return whose `Risks:`
or `Deviations:` line is not `none`: keep those phases as one working-notes line (the final
report reads those sections).

Fetch as `references/github-backends.md`, **Fetching a branch**, says, and run step 2's checks
all in one Bash call (the fetch, the PR read and the git checks; on MCP the PR read is its own
call):
- `gh pr view <n> --json number,state,headRefName,headRefOid,baseRefName,mergeable`;
- the four checks the skill lists.

The scope check: vault pages and the generated code-map pages pass this check, never the living
plan or the project rules files such as `CLAUDE.md` and `AGENTS.md`; the reviewer judges whether
the diff requires them; a setup PR: only vault and map files, `.codemap.json` and the
`AGENTS.md`/`CLAUDE.md` `rules-hint` edits. One records row in the records file of a skill the
phase's `Notes` cite passes too.

A parallel phase's base SHA: `references/parallel.md`, **Base SHA**.

After an integration (4a), the base SHA becomes the default head the implementer integrated, once
`git merge-base --is-ancestor` confirms it is in the candidate; list the rules files again as on
it (`references/establish-state.md`, item 3).

`BLOCKED` (technical) → a resource held by another agent: `references/dispatch.md`
**Exclusive resources** (wait for the holder, then resume), never a blocked phase; an environment
or tooling problem you can repair (never an ignored local file in an integration's way: leave it):
repair once and resume the same implementer; otherwise mark the phase `blocked (<reason>)`, one line
(kept for the final report and the plan's next PR). A fixable verification problem → send the
implementer back once with the exact problem.

`BLOCKED` whose only reason is that the phase is too big for one PR → re-dispatch once with a
Ruling that splits that same phase into sequential steps within its existing acceptance, never a
wider scope or changed acceptance, delivered as commits on the same phase branch and PR; a step
boundary is a round boundary for `references/dispatch.md` **Rotation**, so a step whose
implementer runs low on context goes to a fresh one on that branch. A step's return goes to the
next step without review; review (step 3) comes only after the last step; a fresh step
implementer gets no `Fix round` field, the same Ruling (its Rulings carry `Step <k> of <n>`),
and `Handoff` per **Rotation**'s cache rule; the Ruling tells each earlier step to return
`step <k> of <n> done` under Deviations, and each step, the last included, to end its last
commit message with that line and the Ruling's step list, verbatim. The PR is reviewed once, on
the phase's full acceptance, as usual. Keep `<phase>: re-split step <k> of <n>` (k: the last finished step) as a
working-notes line, written as `step 0 of <n>` at the re-split with the Ruling's step list under
it, and updated at each step's return (a phase is still re-split only once); an open PR at k < n
resumes with step k+1 from that list, never review. A second size-only `BLOCKED` → mark the phase
`blocked (<reason>)` as above.
