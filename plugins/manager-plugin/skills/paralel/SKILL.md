---
name: paralel
description: "Run this project's plan in parallel phases; a number sets the agents, kapat turns it off."
argument-hint: "[agents|kapat]"
disable-model-invocation: true
---

# Parallel phases on or off

The owner typed this command with: `$ARGUMENTS`. It is their request for this run, once: a copy
brought back by a compaction asks for nothing new.

Accepted: nothing, a whole number from 1 (the agents), or `kapat` / `off`. Anything else → name
these forms and stop; an open run goes on unchanged. Then, the first that fits:

- A manager run is open in this session: this conversation shows one (its model-strategy gate or
  a decision batch still open included), or the file
  `~/.claude/manager-runs/active/${CLAUDE_SESSION_ID}` exists → read
  `${CLAUDE_SKILL_DIR}/../manager/references/parallel-settings.md`, apply the command to that run
  now and go on with the run in the same turn.
- No run here, `kapat` or `off` → say that nothing runs in parallel here, and stop.
- No run here, else → tell the owner in one line that this starts a run here, and that a run open
  in another session is only reached by typing the command there. Then invoke the
  `manager-plugin:manager` skill with "run the plan in parallel phases" and the number. Its
  model-strategy gate and every other gate stay.
