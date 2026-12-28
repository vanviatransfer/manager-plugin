# Approach check

Read by the manager skill at a phase's third fix round, and when the same-blockers brake trips
with fix rounds left (**Brakes**); also when two rounds of a phase report blockers of one class
(`review-round.md`). A brake blocked the phase → **A braked phase**, below.

Ask whether the **approach** is wrong rather than the last attempt: (1) same approach with a
sharper brief, or (2) a materially different approach inside the approved design — each at most
once per phase, within the model strategy (see "Not enough model"); (3) a design change is an
owner decision. Both used and the same-blockers brake trips again → stop fixing that phase
(**Brakes**): block it, naming (3) if a design change is the way out. Both used and the brake
not tripped → ordinary fix rounds within **Brakes**' limit.

Environment, permission or tooling failures (network, auth, disk) are not evidence against the
approach: repair once or report; never abandon a sound approach over them.

## A braked phase

For a phase stopped by its fix-round (or review) limit or by the same blockers. One stopped by its
integration rounds needs no consult: record its Open decision at once.

Other ready phases go on, where **Sequential phases** lets them. Once per phase, before asking the
owner, send a fresh `manager-plugin:reviewer` that reviewed no round of it (the phase's reviewer
model and effort) a read-only consult: why did it not pass, and which is best: same way, another way
inside the design, a smaller phase, a design change? This is a step of the run, not the
`second-opinion` skill, whose limits are for its offers: take only
`${CLAUDE_SKILL_DIR}/../second-opinion/references/consult-template.md`, with no offer and no
reconcile. Fill it with the plan section, candidate SHA and review files, never your view; save it
outside the repository and dispatch `Manual review (a consult): read the brief at <path> and follow
it exactly.` It lands nothing, grants no round and gets no ledger line; keep one notes line,
`Consult <phase>: <its answer's path>`. No answer → ask without it.

Then record one Open decision (`owner-decisions.md`: **Already answered?** first, then its form; a
hard-to-reverse one gets its recommendation after the owner's own view), without file, test, class
or round names: what works, what still goes wrong for the user, two or three options with gain, loss
and likely time, a recommendation. Never offer landing with an open blocker.
