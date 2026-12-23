# Train decided by a second opinion

Read at Train step 6. Train's steps hold except where this file says otherwise; the hard limits
hold, with only the two exceptions they name for this flow.

## Asking instead

Step 6 ends the turn, the owner picks, and nothing below applies:
- inside a manager run;
- when the owner wants to choose the changes: they say so in this conversation (for this training
  only), or the root `CLAUDE.md` or `AGENTS.md` says so, in any wording, e.g.
  `- Skill training: ask me which changes to apply`. Write that line only when the owner asks.

## The owner's call

Leave these out of the consult and apply none of them:
- a change to or removal of a rule cited `(owner: ...)` or resting on an `owner-reported` lesson,
  or of that lesson's status;
- anything against an owner verdict, or whose merit is taste or quality;
- a proposal that was declined before;
- removing a step where the skill asks the owner;
- `--migrate --force`, and a lesson only the owner can re-confirm;
- anything you are unsure belongs here.

Every other proposal the hard limits allow is a candidate, also a stale lesson, a clean `--migrate`
(run in step 7, not in step 3) and a size prune: there, agreement replaces the owner's choice that
`evidence-rules.md` and `lessons-format.md` ask for.

## Flow

1. Finish steps 1-6 for every skill the owner asked for. No candidate → no consult; go to 3.
2. Run the second-opinion skill's Procedure 1-4 without an offer: one consult for all skills, by a
   `manager-plugin:reviewer`.
   - Inputs: the owner's request; each skill's `stats` output; the resolved rows with their
     sources (they are not committed yet); each candidate's exact text (its lesson rows too), with
     the records and lessons for and against it, quoted. No recommendation or view of yours.
   - Sealed view: per candidate, apply or not, and why.
   - Question, per candidate: apply as written, apply a smaller edit (give its text), or not.
3. Do step 7 with the agreed changes as the chosen ones, then step 8.

**Agreed**: after the one reconcile, both sides say apply, to the same final text, and
`evidence-rules.md` is met. A text the consult changed counts only if you accept it exactly.
Silence, "later", a condition or a new idea is no agreement; a candidate without a clear
verdict is open. Only when no candidate got a usable verdict, or no consult is possible, ask
(**Asking instead**).

## Records

- Applied: step 7's entry, with `— decided by: second opinion` right before `— records: <n>`. The
  consult is no verifier outcome: never cite it as evidence.
- Anything not applied: one more entry, last, with the next version and the same `records:` count:
  `v<n> <date>: open — records: <n> — items: <change> (no agreement); <change> (owner's call)`,
  or `(failed review)` (**Landing**). Never write `expect:` or `records:` inside an item.
- No proposal at all: `v<n> <date>: no change — records: <n> — reason: no proposal`.
- An open item is not declined: no Declined lesson, no `owner declined`, no `owner-reported` label.
  The owner's later yes → steps 7 and 8, with a new entry; their later no → the Declined lesson.

`<cmd> check` fails after these entries → stop and report.

## Landing

Step 8 with a new reviewer, never the consult's agent; give it the owner's request too. Its extra
checks: nothing under **Asking instead** held, the skill edits and lesson rows are exactly the
agreed ones, and no owner's call was applied.

A change that fails the review is dropped, never reworded: its edit, its lessons changes and its
changelog entry leave the PR, and it goes into the `open` entry as `(failed review)`. The records
rows stay, so every entry left keeps its `records:` count; with no change left, the `open` entry
alone lands. Step 8's new reviewer and limit of 3 rounds hold.

Merge, pinned to the reviewed SHA, only on the owner's request or, in place of it, their standing
merge rule in the default branch's root `CLAUDE.md` or `AGENTS.md`.

With the retro switch on, record the consult as second-opinion step 5 says, with `--owner pending`.

## Report

First the applied changes, each with why. Then the open items, numbered, with both sides' reasons,
for the owner to decide.
