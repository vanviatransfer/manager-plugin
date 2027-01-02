# Install and use

Back to the [README](../README.md). Moved from the README, and updated since.

## Install

The easiest way: give Claude Code this repo's link and say "install this plugin in this repo".

> **Note for Claude, when asked to install this plugin into a repo:** merge the JSON shown under
> "What the per-repo install writes" into the repo's `.claude/settings.json` (create the file if
> missing, keep every existing key), or run the two `--scope project` commands below if the
> `claude` CLI is available. Commit it on its own branch, open a PR, and merge it following the
> repo's rules. Tell the user the plugin loads in your sessions started after the merge;
> teammates install once per clone; Anthropic-hosted cloud sessions use
> claude.ai/customize/plugins.

Or do it yourself. Pick one.

**For one repo (recommended).** In a terminal, inside the repo:

```
claude plugin marketplace add vanviatransfer/manager-plugin --scope project
claude plugin install manager-plugin@vanvia-manager --scope project
```

This writes the plugin into the repo's `.claude/settings.json`. Commit that file; each teammate
then installs it once per clone (a project-only entry doesn't load until it is installed). An
Anthropic-hosted cloud session ignores repo marketplaces and gets plugins from
claude.ai/customize/plugins; cloud Projects threads also skip the repo's settings hooks and
permission rules.

**For yourself, in every repo on this machine** (not seen by cloud sessions). In Claude Code:

```
/plugin marketplace add vanviatransfer/manager-plugin
/plugin install manager-plugin@vanvia-manager
```

Update later in two steps: `claude plugin marketplace update vanvia-manager` refreshes the
listing only, and `claude plugin update manager-plugin@vanvia-manager` installs the new version
(add `--scope project` or `--scope local` for an install at that scope; without `--scope` it
detects the scope), then asks for a restart.

**On Windows**, install Git for Windows (Git Bash) so the plugin's hooks run. Its hooks are
shell-form `sh` commands; without Git Bash, Claude Code runs them in PowerShell, where they can
fail, and since every one sets `"onFailure": "continue"` they fail open: the guards and hints do
nothing (at most a hook error notice shows in the transcript) and nothing is blocked. If Git Bash
is installed where Claude Code doesn't find it, set `CLAUDE_CODE_GIT_BASH_PATH`. After either fix
(installing Git Bash or setting the variable), start a new session.

**Mods.** Mods are on by default in recent Claude Code, and they run ahead of the plugin's
PreToolUse hooks: a mod can skip the plugin's guards or replace a subagent's model.

**0.9.30** adds a hook (the SendMessage resume nudge) and changes the agents and the code-map rules
block (`v3`): after updating, restart open sessions ([below](#restart-after-update)); a session
started in a repository with an older block then names the `rules-hint` command that updates it.

**0.9.31** changes the agents and the code-map rules block (`v4`: plan and batch reads, cap
output, small edits): after updating, restart open sessions and run `rules-hint` again.

**0.9.43** changes the code-map rules block (`v5`: the worker also runs code to measure
something): after updating, run `codemap.py rules-hint` once in each project and commit the
change; until then a session started there asks once whether to do it (since 0.9.45; it runs
the command only on a yes).

**0.9.55** changes the code-map rules block (`v6`: a chain of delegated agents for one piece of
work sends no interim messages, one report at the end): run `codemap.py rules-hint` once in each
project and commit the change, as for `v5`.

**0.9.56** changes the code-map rules block (`v7`: a turn that ends while waiting on a subagent or
job carries at most one short line, no interim reports, summaries or repeats; it replaces `v6`'s
no-interim-messages line): run `codemap.py rules-hint` once in each project and commit the change.

**1.0.12** changes the code-map rules block (`v8`: a small owner-feedback change, a parameter or a
few lines, is made in the session; a worker is resumed for it only when it holds a running job or
state the session lacks, or the change needs a long run; to make room, the rebuild line drops its
commit-hook clause): run `codemap.py rules-hint` once in each project and commit the change.

**1.0.13** changes the code-map rules block (`v9`: the small owner-feedback clause holds outside
a manager run): run `codemap.py rules-hint` once in each project and commit the change.

**1.0.62** changes the code-map rules block (`v10`: a brief carries your request verbatim, a message
that calls work finished names what is not done, and `final-check` runs before such a message for
work with several parts or work resting on research): run `codemap.py rules-hint` once in each
project and commit the change.

<a id="restart-after-update"></a>

**After an update, restart open sessions.** A session loads the plugin's hooks and agents when it
starts; one that was already open keeps the old ones (a session started before 0.9.6 had no scan
guard, and its subagent's whole-disk `find` ran on after the agent ended). Leave it with `/exit`
and start it again with `claude --resume`, which keeps the conversation. (Claude Code's docs also
offer `/reload-plugins` in a running session; not tried with these hooks.) Check for stale copies:
when the plugin is set at more than one scope, the local setting wins over the project one and
the project one over the user one (Claude Code's docs), so an old project- or local-scope install
can go on loading in that project after you update the user-scope one (not verified here). Update
such a copy at its own scope, from that project (`claude plugin update
manager-plugin@vanvia-manager --scope project`, or `--scope local`). Uninstall it
(`claude plugin uninstall ... --scope project|local`) only to drop that scope: a project-scope
uninstall edits the committed `.claude/settings.json`, and once committed it turns the plugin off
for teammates, so decide before you commit it.

<details>
<summary>What the per-repo install writes to <code>.claude/settings.json</code></summary>

```json
{
  "extraKnownMarketplaces": {
    "vanvia-manager": {
      "source": { "source": "github", "repo": "vanviatransfer/manager-plugin" }
    }
  },
  "enabledPlugins": {
    "manager-plugin@vanvia-manager": true
  }
}
```

If the file already exists, the commands merge these keys in.

</details>

## Use

First, make a plan:

> Use the living-plan skill to make a living plan for <what you want to build>.

It reads the repo, asks you its questions in batches (a question that depends on another open one
waits for a later round; a bare yes confirms its guesses; the first batch always asks for a trap,
constraint or known failure mode you already know of), writes `docs/LIVING_PLAN.md` (or wherever
your project keeps plans), has a second opinion check a new or rebuilt plan unless you say skip, and
shows you a summary to approve. Then run it:

> Use the manager skill to run the remaining phases of the living plan.

The manager splits remaining work into phases if needed, runs them one by one, and stops only when
the plan is done, when every remaining phase waits on your decisions (asked in batches, a later
round for dependent ones; a bare `evet` accepts every recommendation), or when something it can't
fix blocks the run. When the plan is done, one fresh agent compares the whole result with the plan
before the final report; a line like `- Manager runs: no final check` in a `CLAUDE.md` or
`AGENTS.md` turns that off.

Before a long run, two settings help (the manager reminds you if they're missing or off, since it
can't change them itself):

- `/autocompact 300k`: sets the main session's auto-compact window to 300k tokens, saved per model
  in your user settings (when none is set, or one above 500k, the manager recommends it; a value of
  200k to 500k that you set is left alone, and one above 300k is named once). 300k matches the
  plugin agents' own cap, and Claude
  4.6 and later Opus and Sonnet models bill the full 1M window at the standard per-token rate.
  Claude Code caps it at the model's context window. It also caps the plugin's agents: a smaller
  window lowers their own caps ([agent caps](how-manager-works.md)) when they run on the model it
  is saved for (on another model: not measured). A window saved for one model does not carry over
  to another, a new model version included.
- Keep the built-in `cc-plugin-you-should-know` off (`/plugin disable
  cc-plugin-you-should-know@builtin`): while on, it rereads the conversation from time to time in a
  separate request to the same model and shows notes above the prompt for you to answer.

Three habits keep the main session's own cost down:

- Start a run in a new session when the current conversation already holds unrelated work (the
  manager says so in its first question). A manager run needs no handoff note: it rebuilds its
  state from git, the plan and the review ledger. To carry parallel phases or a run's approvals over,
  use `/session-handoff`.
- On a Claude subscription the main session's prompt cache lasts an hour (5 minutes on an API key,
  usage credits or a cloud provider, unless you set `promptCacheTtl`). When the manager stops to
  wait for you and you will answer later than about 50 minutes, run `/compact` before you leave,
  or answer in a new session (the manager adds this line when it stops). In a session on your own
  machine, Claude Code's idle compaction (`idleCompaction`, on by default from 2.1.290) does this
  by itself: shortly before the one-hour cache expires (in 2.1.330 about 54 minutes after the last
  request; the delay is fixed, no setting changes it), so the summary reads the cache. By default
  it waits for a context of 200,000 tokens. Set `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=100000`, the
  lowest value it takes, in the `env` block of `~/.claude/settings.json`, so that a manager
  session between 100,000 and 200,000 tokens is covered too; the manager recommends it in its
  first question when the variable isn't set. Use it on Claude Code 2.1.353 or later: before that,
  idle compaction could repeat after every pause in sessions with many tools or large instruction
  files. Idle compaction needs auto-compact on, the one-hour
  cache and a computer that stays awake, and the documentation lists it for the terminal, VS Code
  and the desktop app (on your machine or over SSH), not for cloud sessions: where it doesn't
  run, the `/compact` line above is still the way. What is documented, read in the source or
  only inferred here: `docs/TODO.md`, item 13.
- Cache lifetimes (0.9.56; 0.9.67 for the worker and implementer): keep the orchestrator's
  cache at one hour. A subscription gives it; on usage credits or an API key set `"promptCacheTtl":
  "1h"` in `~/.claude/settings.json`. Since 0.9.67 the plugin's worker and implementer ask for a
  one-hour cache in their frontmatter (`experimental: cacheTtl: 1h`, Claude Code 2.1.248 or
  later), since a resumed one after a 4-5 minute review re-wrote 60-95k of context at 5 minutes;
  the reviewer, researcher and fallback keep 5 minutes. `"subagentPromptCacheTtl"` (or
  `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`) overrides the agents' setting and
  `FORCE_PROMPT_CACHING_5M` overrides everything; the hour is ignored while a subscription draws
  on usage credits. A one-hour cache write costs twice the input price (a 5-minute one 1.25
  times; a cache read 0.1 times, on some models less: 0.05 on Opus 5.6; the pricing table names them), so it pays only for an agent idle 5 to 60 minutes and then
  resumed. No lifetime goes beyond one hour.
  Idle compaction (above: `idleCompaction`, `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`, default
  200,000 tokens) fires about 54 minutes after the main session's last request.
- During a run, once the orchestrator's context has grown 100,000 tokens past its start (its
  first dispatch since the last compaction or the run's start; the context hook, above) the
  manager tells you so in one line at the next phase boundary and goes on. At a 200k window
  automatic compaction usually comes first. To compact, interrupt
  (Esc), best when the next agent returns so no fresh implementer or reviewer is lost, run
  `/compact`, then say "continue". Run it: every later
  request then carries a smaller context, and the compaction hooks bring the run's working notes
  back from their file.

MCP servers and connectors can take a large share of a session's start size (about 37% on one
measured setup; this plugin's own share is small): [`docs/context-cost.md`](context-cost.md)
has that setup, a ready-to-paste prompt that denies the servers a project doesn't need (the in-app
browser per project, the remote-session server at user level), what that loses, and how to undo it.

At the end of a run the manager leaves a clean shared checkout on `origin/<default>` (detached),
when the project's rules allow switching it.

### Parallel phases on one machine

The manager runs phases one by one unless you ask for parallel phases: type `/paralel` (in full
`/manager-plugin:paralel`), or say it in plain words during a run. `/paralel 5` sets the number of
agents that may run at once (implementers and reviewers together; researchers don't count),
`/paralel kapat` goes back to one phase at a time: open phases are finished, no new one starts
beside them. Type it in the session of the run: a run in another session isn't reached. A lock you
add while agents run holds for those started or resumed after it. A `/session-handoff` file carries
parallel phases on into the new session; the manager says so once, and `/paralel kapat` stops them.
Where they can't run (no permitted integration, or a single branch to push to), they end as with
`kapat`.

The first time in a project the manager asks one question, and a bare yes accepts all of it: the
extra token cost, a number of agents (total memory in GB / 5, from 2 to 8), a free-memory floor (GB
/ 8, at least 2; none on macOS), the heavy steps that run one at a time, and, where a project rule
allows an integration only with your approval, that approval. It accepts nothing else asked in the
same message. The numbers are a cautious start, not a measurement. The settings are saved in
`<config folder>/manager-plugin/parallel/<owner>-<repo>` (the config folder is `CLAUDE_CONFIG_DIR`,
else `~/.claude`), per project and per machine; later uses start with them and only tell you.
Another machine asks again for the agents and the floor, a cloud session, which doesn't keep the
file, for everything; after a handoff neither asks, and the old machine's values go on unchecked:
give new ones if they don't fit. The file never holds an approval, and a project rule beats it. If
you want no number, say so: then at most 3 phases run at once.

More at once means more integrations and reviews, since each landing makes
the other open phases stale. Count the heavy steps that run one at a time: if agents mostly wait at
locks, ask for fewer; more agents then add tokens, not speed. The plugin ships no lock or memory
script; what your project needs beyond these settings goes into its rules or your request. Examples from one project on a 32 GB
machine, not defaults:

- A free-memory wait before a heavy step: at least 4 GB free, waiting at most 10 minutes, and
  always before taking a lock, never while holding one. Free memory is read differently per system:
  `MemAvailable` in `/proc/meminfo` on Linux, only `MemFree` in Git Bash, `vm_stat` on macOS.
- At most 2 browser pages open at once.
- Its own clone, ports, compose project name and throwaway database per phase.
- One heavy step at a time per agent (a build, static analysis, the full test suite).
- Named resources to lock for one step: the build, static analysis, the browser. A shared
  database or one shared stack is not such a resource: it keeps one agent at a time.

These limit only what runs at the same time. Tests are never reduced.

## Settings and removal

Each is an environment variable, set in your shell profile or in `env` of a Claude Code settings
file.

| Variable | Default | Effect | Page |
|---|---|---|---|
| `MANAGER_SHORT_CODE` | on | `off` leaves out the short-code line at session start | [how it works](how-manager-works.md) |
| `MANAGER_RESUME_NUDGE` | on | `off` stops the one-time block of a message that would resume an agent at a high cost | [how it works](how-manager-works.md) |
| `MANAGER_POLL_HINT` | on | `off` stops the one-time block of a command that waits by polling | [how it works](how-manager-works.md) |
| `MANAGER_RETRO` | not set: the flag file decides, off without it | `on` or `off` overrides the flag file of the run records | [learning from runs](learning-from-runs.md) |
| `MANAGER_CONTEXT_BUDGET` | not set: 100,000 tokens above the run's start or last compaction | a whole number of tokens: the context size at which the manager suggests `/compact` | [how it works](how-manager-works.md) |
| `MANAGER_PYTHON` | not set: `python3`, `python`, `py -3` | the absolute path of the Python that the hooks try first | [learning from runs](learning-from-runs.md) |

In a project, `"search_nudge": false` in `.codemap.json` turns off the block of the first broad
search ([skills](skills.md)).

Before you uninstall, in each project: `codemap.py uninstall-hook`, `codemap.py rules-hint --remove`
and `skilltrain.py rules-hint <repo root> --remove`; commit the changed rules files. A commit hook
left behind keeps working, and can stop a commit, while a version of the plugin is still in Claude
Code's cache (also after the uninstall); after that it only warns. These stay until you delete them:
`~/.claude/manager-runs/`, `~/.claude/project-audits/`, `~/.claude/handoffs/`, the retro flag
`manager-plugin/retro` and the parallel settings `manager-plugin/parallel/` in the Claude config
folder, and each project's map, vault and `.codemap.json`.
