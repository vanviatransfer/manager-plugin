---
name: final-check
description: Use when work with several parts, or work that rests on research, looks finished, before telling the user that it is done; a fresh critic compares the request and the reports with what exists. Never for a question, a lookup, a plan or consult answer, a small or one-step change, a manager run, a waiting turn, or work already checked.
argument-hint: "[request | what to check]"
---

# Final check

Before work is called finished, a fresh agent that did not do it compares the user's request and the
reports with what exists. The article https://claude.dev/blog/getting-the-most-out-of-opus-5-6/
recommends such a critic for things people will see: "When you think you're done, treat that as your
first draft. Have a fresh subagent critique it like a picky expert would, and then take another full
pass. At the end, tell me what's still weak or what you couldn't check." It gives no measurement of
the critic; using it for completeness is this plugin's own extension.

## When

- By itself only outside a manager run, for a request of several parts or a result from research.
- Once the work is complete, before steps hard to take back: before the PR's independent review when
  there is one (fixes change the SHA it reviews), else before the merge, publish or send, else
  before the final message. It replaces neither that review nor a required validation.
- By itself never for a question or lookup, a one-step or small change, a manager run, phase or retro, a
  plan or consult answer, a turn that only waits, or a second time for the same work after its rounds.
- In a manager run, only as the manager's step on a completed plan: its
  `references/final-report.md` says how, and replaces steps 4-6.
- It runs in the main session: this plugin's agents can start neither skills nor agents.
- Cost: one fresh read-only subagent per round, one more for a trial (step 3).

## Typed by the user

Typed with these words (maybe none): `$ARGUMENTS`

- With a new request, or named anywhere in a request's message: do the work first; the check runs at
  its normal moment near the end, never before a result. Keep the user's words from the start.
- Alone, after work: check the latest work of this conversation with several parts. Collect its
  messages (step 1) yourself. If it is unclear which work is meant, ask one short question.
- After work, with words that point at something ("the docs part"): check that part; it is then
  the result, also for a trial, and a trial of one part counts for that part only.
- Work already checked: a new check is allowed, since the user asked, with a new trial only if the
  instructions changed after the last one (none ran yet: step 3 decides).
- For a manager-retro, refuse the check, not the retro: say in one line why (the owner's words must
  not reach a review prompt; its change gets its own independent review), no critic, no trial. After
  other work too, check only that work: nothing of the retro goes into the request file or a brief.

## Procedure

1. **The request.** Write every message of the user that states, widens or narrows the request, or
   puts off or gives away a part of it (the critic looks for those words here), to a file outside
   the repository (the session scratchpad, or a temp folder), verbatim and in order, answers to your
   questions included; no summary. A secret is replaced by where it lives. Words a
   compaction may have lost: look them up with the `recall.py` command the session-start line gives;
   not found, say so and ask, or name it in step 6. Never rebuild a quote from memory.
2. **The brief.** Copy `references/critic-brief.md` (next to this file) to a file beside it and fill
   its fields: the request file, the reports as produced (paths), the result, what is still to
   come (never a part you put off yourself: that is not done), and what must not be opened or
   started. Never your summary, defence or suspicion.
3. **The critic.** Dispatch one line, "Manual review (a final check): read the brief at <path> and
   follow it exactly.", to a fresh `manager-plugin:reviewer`; if that type is unavailable or fails
   (no usable answer), to `manager-plugin:fallback` with `Role: reviewer`, else to `general-purpose`
   with `[general-purpose: <reason>]` and that line. If all fail, say `no final check: <reason>` in
   step 6 and go on with a trial's items, if any; your own look is not a check.
   **A trial.** Is the result something others follow (a skill, guide, recipe, example)? Beside the
   first critic, send a second fresh agent the same line, by the same types, with a filled copy of
   `references/trial-brief.md`; once per work, not in the second round, and not if a fresh agent
   already tried it out that way (typed again: see above). Fill in one real task from the user's
   messages, verbatim (secrets as in step 1), that the instructions are meant for (none: one plain
   request, named in step 6 as made up); the instructions where they are (commit, or the files); the
   reports, reviews and earlier checks not to open. Never your suspicion. If all fail, say `no
   trial: <reason>` in step 6 and go on with the critic's items; your own look is not a trial.
4. **The open items**, a trial's findings too, once every agent of the round has answered or failed
   (none reads while you change things). Check each one yourself before acting on it. Finish
   those inside the request without asking, under the same project rules and gates as before; an
   owner-reserved, costly or irreversible step still asks. A finding not yet tested never becomes a
   rule: label it untested or put it into a test. Ideas outside the request are only listed.
5. **A second round**, with a new agent and the same inputs (the result brought up to date), only
   when the first round's open items led to more than small fixes. Two rounds at most. If its
   agents all fail, say `no second round: <reason>` in step 6.
6. **The final message.** What is done; what is not done, and why, each part put off or still to
   come by name; what could not be checked: each `no ...: <reason>` above, the agents' `Can't tell`,
   after a trial that it only read (a fault that needs a run is not covered), and what was changed
   in the instructions after it, since no agent tried that text; at most three ideas.
