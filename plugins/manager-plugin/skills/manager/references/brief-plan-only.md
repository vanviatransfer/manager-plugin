# Plan-only PR

Read when the dispatch has a `Plan change` field. The plan has no section for this phase id:
besides the constraints and binding decisions, read its goal and scope and the parts the Plan
change touches, by heading (`grep -n '^#'`; the reviewer at the base SHA).

**Implementer.** The PR holds exactly the Plan change, nothing else (a specification: draft from
it, adding no scope, decision or acceptance beyond it). The phase-PR plan, vault and skill-record
edits and the code-map build don't apply. Plan text you draft is in English, even where a project
rule names another language (the owner's standing policy; owner quotes stay verbatim, in the
owner's words); don't translate unchanged text unless the Plan change says so.

**Reviewer**, instead of the phase-PR review: blocker if the diff isn't exactly the Plan change (a
specification: the draft doesn't realize it, adds scope, decisions or acceptance beyond it, or lacks
a phase's objective, scope, `Depends on`, risk, acceptance or validation), an entry fails
**Sources**, or the diff touches anything else or contradicts the plan's goal, scope or binding
decisions (what the Plan change changes in these on quoted owner words is no contradiction). The
Plan change stands for `Plan records`, landed statuses included, whatever that field says. No
`<code map> check`.

**Sources.** What gives authority rests on the plan or on quoted owner words, else it is a blocker:
a row's scope or acceptance (a fix phase's apart), a Decided move, a changed goal, scope, invariant
or binding decision, anything called the owner's choice. Every other entry (a status, an open
decision, a fix phase no wider than the defects found, a note, a model record) names in the
specification what raised it, whatever that is: a blocker only if it names nothing or the named
source contradicts it. A source you can't or may not read goes under `Not checked`, never a blocker.
