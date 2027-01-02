---
name: think-first
description: Use when the user asks to be grilled ("beni sorgula") on an idea or plan, or to improve their prompt ("promptumu geliştir") (start now), or for open-ended work they cannot fully state (a vague goal, a fuzzy feature); offer it once, in one line. Never for clear requests, small tasks, lookups, or during a manager run.
---

# Think first

Turn a request the user cannot fully state, or wants improved, into a short brief they confirm and a
better prompt written from it. This skill asks and writes; it never does the task itself. It runs in
the main session: the question tool does not work in subagents. Talk to the user in their language;
write the brief in it too.

When the `living-plan` skill runs it first, start at once with step 1, without an offer, and stop
after step 7 and hand the brief back: living-plan builds on it and asks only what is still open.

## 1. Triage

Read the request once and sort it:
- **Asked for** ("grill me", "beni sorgula", "planımı sorgula", "promptumu geliştir", or the user
  typed this skill's name to start it; an idea or a finished plan; a yes to this skill's offer is
  not this): go on, even when it is clear. Question what a plan assumes, leaves out or contradicts;
  do not edit it. Say they can stop any time. A stop always wins: go straight to step 6, put what is
  unsettled under Open, and ask nothing before step 7's question.
- **Clear** (the goal, the result and the limits are stated, or the task is small): say so in one
  line and stop; the session goes on with the task.
- **A small gap** (one or two details with an obvious default): state those defaults in one line
  and stop; the session goes on with the task on them, unless the user objects.
- **Open** (the goal, the result or the approach is unclear, or several problems hide in one
  request): go on.

## 2. Look first

Before any question, read what is already there: the project rules, the files or pages the user
pointed at, the code they concern, and, when it helps, recent commits and any earlier attempt at
the same goal. Look too, read-only and starting nothing, at what the task needs to run (services,
data, logins). Never ask what these answer; note the facts you found (for Found in step 6) and use
them as defaults.

## 3. Play back and reframe

Say back, in 2-3 lines, the goal and why you think it matters, starting "I think". When the
request could name two or three different problems, list them in one line each with the sign that
tells them apart; that choice becomes the first question of step 4. When the ask would miss that
why, or a much smaller change (or none) would meet it, say so in one line. When the why is
unknown, ask one open question in plain text first and wait: options would steer the answer. When
the message holds more than the ask (feedback on an earlier result, a constraint, background, a
question), say which words are which, one line per part, before any question.

## 4. Option questions

Rank what is still open by impact times uncertainty and ask the top ones: up to 4 questions per
round through `AskUserQuestion` when it is available (else numbered text), 2-4 options each, your
recommended option first, marked as recommended in the user's language (`(önerim)` in Turkish),
so a yes accepts it. A question whose answer depends on another one still open waits for the next
round. At most 2 rounds. Stop early when nothing that matters is open. A hard-to-reverse question (a
migration, a public URL, API or stored format, anything published or deleted) stays numbered text:
the user's own view first, no recommendation in it. An answer submitted by a timeout is not the
user's answer: ask again.

The rest of this step holds only when asked for (step 1). No round limit: rounds go on until nothing
that matters is open or the user says stop; state obvious defaults, don't ask them. Before the next
round, look up facts the answers raised and work out which decisions they opened; ask those next.
Before the brief, unless the user stopped, go through what it would say: a choice that matters (a
name, a boundary, a limit, something the request takes for granted) and was neither put to the user
nor stated as a default gets another round, not a line in the brief. An answer that settles nothing,
or conflicts with an earlier one or a found fact: say so and ask once more, even after the last
round but never after a stop; still unsettled, it goes under Open. Differing from your
recommendation is no conflict: record the user's answer.

## 5. Approaches and upgrades

**Deeper, not bigger.** For this task, name: (1) what a top professional in its field would do that
was not asked; (2) the rawest material they would start from, not a digest; (3) their methods and
tools, never a persona; (4) what, other than the user's or your judgement, would show the result is
right. Drop what changes nothing or cannot be done here. A point that only sharpens the same result
is a stated default; one that adds scope, cost, time or access, or that the user might well refuse,
is an upgrade to pick. On a finished plan every point is a question, never a default.

Asked for: put the upgrades in step 4's first round, so later rounds can follow them up, and skip
the approaches unless that is open.

In one call: 2-3 approaches as one single-choice question (each with its cost and main risk, the
recommended one first), and up to 3 upgrades from those points (each with its effort and risk), plus
"none", as one multi-select question. Scope grows only by what the user picks; a rejected upgrade
goes under Not in scope. When the task finds faults or judges quality, the upgrades offered include
using the thing (not only reading it) and a second pass by another agent, each with its cost.

## 6. Split

Write the brief to a file outside the repository (the session scratchpad, else
`~/.claude/manager-runs/notes/`):
- **Request:** only the ask, in the user's own words, verbatim. Every other part of the message
  goes before it, verbatim, under a label naming what it is (**Feedback on <result>:**,
  **Constraint:**, **Background:**), never under Request; a question in it goes under Open. A secret
  (key, token, password) is never copied into the brief; write where it lives instead.
- **Goal and why:** 2-3 lines.
- **Found:** what step 2 found that the task needs (paths, not contents; current behaviour), one
  line each with where it was seen.
- **Decided:** each answer and pick written out, not as an option number, one line each. Step 5's
  stated defaults go here too, each marked `(default)`.
- **Goals:** 2-6, each a deliverable with an observable done check (an action or input and the
  exact expected result), shown where possible by something other than the user's or your judgement
  (a test, a measurement, a reference); where nothing can, say whose judgement decides.
- **Not in scope:** rejected upgrades and anything the answers ruled out, and an approach that
  already failed, with what showed it, unless the user chose to retry it.
- **Open:** what is still unknown, with the default it will take, and what is unchecked or the
  user must provide or do.
- **Prompt:** the request rewritten from the parts above, to work when pasted alone into another
  session: the goal and why, what to start from, the methods, then Goals, Decided, Not in scope and
  Open's defaults in full. Nothing the brief does not hold, no reference to this chat, no code
  fence. Leave it out for living-plan, for a finished plan and when no task is behind the request.

## 7. Commit

Show in chat the brief's path, the **Prompt** in one code block, each `(default)` line and Open;
without a Prompt: the path, the goals with their done checks, Decided, Not in scope and Open. All in
full, not a summary (on a phone the file can't be opened). End that same message with one last
question, as numbered text (a bare yes means the first), never through `AskUserQuestion` (it can
hide the text before it): commit and start / check it first / change something / add context; a
quote shown in chat is whole or labelled with what it is, never cut to its first words. Commit and
start: the brief is the task's input; the session (or living-plan) goes on from it. Start the task
only on that option. Check it first: step 8. Change or context: update the brief, fixing the field
at fault, not adding a note under it; show that field and ask again. A Prompt it touches is
rewritten and shown whole. Asked for, with no task to start here: the first choice is "this is
right" in place of "commit and start", and starts nothing.

## 8. Brief check (optional)

What step 7's "check it first" runs: a fresh read-only agent (`manager-plugin:researcher`) reads
the brief and the files it names and lists the gaps where a wrong guess would matter. Run it only
on the user's yes; show its gaps, ask only about those, update the brief, then step 7 again.

## Limits

- An offer is one line a yes accepts, never made twice for the same request. Never during a manager
  run.
- If the brief still holds a costly or hard-to-reverse decision, the `second-opinion` skill may
  offer itself as usual; this skill does not offer it per round.
