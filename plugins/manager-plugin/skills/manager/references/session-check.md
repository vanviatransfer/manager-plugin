# Overhead and session checks

Read by the manager skill at step 0 item 3, once per run, and again after a compaction until their
recommendations are given.

Overhead check (read-only): list what the repo itself enables — `enabledPlugins` in
`.claude/settings.json` / `settings.local.json`, servers in `.mcp.json`, skills under
`.claude/skills` — other than this plugin. Never change them. They load into the main session
and into a `general-purpose` fallback (`manager-plugin:fallback` drops skills and the MCP
servers it denies); user-level settings aren't covered.

Session check (read-only; never edit settings yourself, except (e) on the owner's yes): (a) the
auto-compact window, from
`CLAUDE_CODE_AUTO_COMPACT_WINDOW` and the `autoCompactWindow` keys (top level, or under
`modelSettings` for this session's model) in `~/.claude/settings.json` and the project's settings; a
value is in tokens, as an integer or in `300k` style. If none is set, or one is set above 500k
(often a larger window an older plugin version recommended), recommend an orchestrator window of
300k: the owner runs `/autocompact 300k` if they haven't already (you can't run a built-in command,
and a `--autocompact` flag isn't visible to you), and for a value above 500k you name it (`şu an
<değer>`); if the environment variable is above 500k, recommend lowering it too (the variable may
win over `/autocompact`). A value above 300k and at most 500k is the owner's choice (perhaps
raised after a compaction notice): name it once (`şu an <değer>`) and do not recommend lowering
it. Below 200k, recommend 200k (`/autocompact 200k`): after a
compaction a run starts again at about 85-125k (measured), so a smaller window leaves
too little room for the re-reads a compaction requires and compactions can follow each other
within minutes. A value of 200k to 300k is the owner's choice: leave it; if compactions then
come minutes apart, the compaction hook asks them to raise it (never lower). It also caps the
plugin agents: each uses the smaller of this window and its own (300k), so 200k here holds them at
200k (a value saved for one model, on another model: not measured). A changed value reaches the
session where `/autocompact` was typed and sessions started later, not others
already running. (b) Whether
`cc-plugin-you-should-know@builtin` is enabled (`true`) in an `enabledPlugins` of those files: its
side checks are extra requests to the same model and its notes wait for a human at the prompt, so
recommend disabling it for the run. (c) The MCP servers and connectors this session shows (names
from its deferred-tool list and MCP server instruction blocks): each loads into the main session
every turn, while the restricted plugin agents don't get them. From the plan's remaining phases and
the project rules, name the ones this project's work won't use and recommend `/mcp disable <name>`
for each: it turns the server off for this project only, from the next session on, and `/mcp enable
<name>` turns it back on. Never recommend the GitHub backend's server or any server the plan or
project rules use; when unsure, leave it out. You can't run `/mcp`; the owner types these commands.
(d) Idle compaction, in a local session only (not a cloud session, where `CLAUDE_CODE_REMOTE` is
`true`). Claude Code compacts an idle conversation by itself shortly before its one-hour prompt
cache expires (about 54 minutes after the last request; the delay is not a setting), so the
summary reads the cache and the owner's next message starts on a small context. It runs only when
the context has reached `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (default 200000; a value below
100000 counts as 100000), `idleCompaction` isn't `false`, auto-compact is on, the session is on
the one-hour cache (a subscription's main session, by default) and the computer stays awake. Read
that variable (the environment, and the `env` block of the settings files above) and the
`idleCompaction` key: recommend `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=100000` in the `env` block of
`~/.claude/settings.json` (it counts from the next session on; before Claude Code 2.1.353, say to
update first: idle compaction could repeat after every pause in sessions with many tools or large
instruction files) unless the variable is already 100000 or less; and if `idleCompaction` is
`false` or `DISABLE_AUTO_COMPACT` is set, say that this keeps idle compaction off. It
doesn't replace the final report's `/compact` line: don't count on it in a cloud session, below the
threshold, on a five-minute cache or on a computer that sleeps.
(e) Agent teams. Read `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` in the environment and in the `env`
block of each settings file: managed settings, `~/.claude/settings.json`, the project's
`.claude/settings.json` and `.claude/settings.local.json`. The environment value is the effective
one: settings `env` values reach the environment, and a shell export was seen to win over them.
Not `1` there: nothing, even if some file holds `1` (a stronger `0` shadows it). Effective `1`: a
subagent spawned with a `name` in an interactive session starts as a teammate, which loads
CLAUDE.md, MCP servers and skills the plugin agents leave out. The `prefer-plugin-agents.sh` hook
already blocks a named plugin agent spawn; this item covers named spawns of other agent types
(`general-purpose` and the like) and sessions where the hook does not run. The target comes from
the strongest settings file that sets it at all, any value (managed > local > project > user).
That file holds `1`: managed → name that file, no write; project or local → that project's
`.claude/settings.local.json` (first run `git check-ignore` on it; if git does not ignore it, say
the write would be committable); user → `~/.claude/settings.json`; also say that a shell export of
`1`, if any, would still win. It holds `0`, or no file sets it → the `1` comes from the shell: tell
the owner to unset it where it is set, no write. For a target file, ask the owner for permission to write
`"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "0"` into its `env` block; it takes effect once Claude
Code reads its settings again, at the latest in the next session. On the owner's yes, write it
yourself, keeping every other key and valid JSON.
(f) Model and effort overrides. Read `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` and
`CLAUDE_CODE_EFFORT_LEVEL` in the environment and in the `env` block of the user, project and
local settings files. If either is set, say at the model-strategy gate that the approved
strategy's model or effort won't apply: `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` beats the per-call
`model` and the agent's frontmatter, and `CLAUDE_CODE_EFFORT_LEVEL` beats the per-call and
frontmatter effort. Never flag `CLAUDE_CODE_SUBAGENT_MODEL` alone: the per-call `model` every
dispatch passes beats it. A mod's `agent.spawn` model swap is not visible to this check. Tell
the owner before the first dispatch even when no gate question is asked (a standing or already
settled strategy).
(g) Ultracode. If one of those settings files sets `"ultracode": true`, say at the gate that the
run still dispatches its phases, reviews and fix rounds with the Agent tool.
Put these recommendations in the model-strategy question when you ask it, otherwise in the final
report ((f): before the first dispatch), once per run, none that the `/session-handoff` file records
as applied or declined.
