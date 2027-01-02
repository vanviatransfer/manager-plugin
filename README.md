<p align="center">
  <img src="plugins/manager-plugin/.claude-plugin/icon.png" width="112" alt="manager-plugin icon">
</p>

<h1 align="center">manager-plugin</h1>

<p align="center">
  Write a living plan, then let Claude Code run it to completion:
  one phase per PR, every change checked at its exact commit before it merges.
</p>

<p align="center">
  <a href="plugins/manager-plugin/.claude-plugin/plugin.json"><img alt="version 1.0.95" src="https://img.shields.io/badge/version-1.0.95-blue"></a>
  <a href="https://github.com/vanviatransfer/manager-plugin/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/vanviatransfer/manager-plugin/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="licence MIT" src="https://img.shields.io/badge/licence-MIT-green"></a>
  <a href="https://github.com/anthropics/claude-code"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757"></a>
  <a href="https://github.com/vanviatransfer/manager-plugin/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/vanviatransfer/manager-plugin?style=flat"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#features">Features</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#documentation">Docs</a> ·
  <a href="#credits">Credits</a> ·
  <a href="#development">Development</a>
</p>

## Why

- **Long work outgrows one session.** A single conversation that builds a whole feature fills its
  context and drifts. The manager splits the work into phases sized for one PR and gives each
  one to a fresh subagent, so the main session stays a thin orchestrator.
- **Nothing lands unchecked.** Every PR is checked at its exact head commit: by a fresh, independent
  reviewer that runs the validation itself, or, for a small change to light text files that passes
  the light gate (at most 20 changed lines, light text files such as docs or translations only, no
  test deleted, validation green), by the orchestrator's own check. A small fix after a refusal may
  get a short check, at its own exact commit, by the reviewer that refused it. The merge is pinned
  to the commit checked.
- **Stuck work stops instead of burning tokens.** The fix loop has brakes: a fix-round limit and
  an integration-round limit; the same blockers twice trigger an approach check, then a stop.
- **You decide, in batches.** Questions that only you can answer are collected and asked
  together, each with a recommendation, instead of interrupting every step.
- **Agents read a map, not the whole disk.** A generated code map and a small project vault let
  every agent find the right file in one query.

## Features

| Component | What it does |
| --- | --- |
| `living-plan` | Writes a phased plan (goal, decisions, PR-sized phases with acceptance and validation) and checks it with a script. |
| `manager` | Runs the plan to completion: implementer, exact-SHA reviewer, braked fix loop, pinned merge, next phase. |
| `create-vault` | Creates or adopts a project vault of short, sourced pages that implementers keep current. |
| `code-map` | A dependency-free map of the repository with `query`, `calls`, `explore`, `skills` (which skills use which files) and reviewer pointers into a diff. |
| `self-training-skills` | Skills for recurring project work that improve from their own records, through reviewed PRs. A training costs one extra agent plus one resume. |
| `manager-retro` | Improves the plugin from opt-in run records, through a reviewed PR; starts when you ask for a retro. |
| `second-opinion` | A blind consult, offered or run as a step of another skill, before a costly or hard-to-reverse decision. |
| `final-check` | Before finished work is called done, a fresh agent compares your request and the reports with what exists; a second one tries out finished instructions. |
| `session-handoff` | Writes a handoff note and a ready prompt for a new session. |
| `think-first` | Turns a request you can't fully state into a short brief you confirm and a better prompt you can copy, before the work starts. Asked to, it questions you on an idea or a finished plan. |
| `project-audit` | Audits a project's rules, skills and saved memory when you type it: measures, checks what is behind the plugin, runs `/doctor prompt-audit`, one blind consult, a report, then a reviewed PR with what both sides agree on and corrected memory notes (`report only`: no changes). Part of it can cost money; it asks first. |
| `paralel` | Runs the plan in parallel phases when you type it: a number sets the agents, `kapat` turns it off, the settings are saved per project on your machine. |
| Agents | `implementer`, `reviewer`, `worker` and `researcher` agents to delegate to instead of `general-purpose`, plus a lean `fallback`. |
| Hooks | Steer spawns away from `general-purpose` and `claude`, nudge map-first searches, refuse whole-disk scans, carry a run across compaction, give the main session the short-code rule the agents have. |

Every skill in detail: [docs/skills.md](docs/skills.md).

## Install

In a terminal, inside the repository where you want the plugin (recommended; commit
`.claude/settings.json`, then each teammate installs once per clone; an Anthropic-hosted cloud
session ignores repo marketplaces and gets plugins from claude.ai/customize/plugins):

```
claude plugin marketplace add vanviatransfer/manager-plugin --scope project
claude plugin install manager-plugin@vanvia-manager --scope project
```

Or, for yourself in every repository on this machine, inside Claude Code:

```
/plugin marketplace add vanviatransfer/manager-plugin
/plugin install manager-plugin@vanvia-manager
```

Or give Claude Code this repository's link and say "install this plugin in this repo".
On Windows, install Git for Windows (Git Bash) so the hooks run. Updates, scopes and restarts:
[docs/usage.md](docs/usage.md).
The Claude desktop app may load a claude.ai-synced copy instead: `claude plugin update` does not
reach it, and `claude plugin list` shows the CLI install's version, not the running one;
claude.ai updates that copy on its own from the connected GitHub repository. If it is behind,
removing the marketplace on claude.ai and adding it again fixed it once; also check there for a
sync error and that the Claude GitHub App can still reach the repository. A restart alone does
not help.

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

## Quick start

1. **Install** the plugin (above) and start a new session in your repository.
2. **Make a plan.** Ask:

   > Use the living-plan skill to make a living plan for <what you want to build>.

   It reads the repository, asks its questions in batches and writes `docs/LIVING_PLAN.md`
   (or wherever your project keeps plans), then shows a summary for you to approve.
3. **Run it.** Ask:

   > Use the manager skill to run the remaining phases of the living plan.

   The manager runs the phases one by one and stops only when the plan is done, when every
   remaining phase waits on your decisions, or when something it can't fix blocks the run.
4. **Answer the batch.** When it stops for decisions, answer them together; a bare `evet` (yes)
   accepts every recommendation, and the run goes on.

Before a long run, set `/autocompact 300k`; the manager reminds you of this and other settings.

## How it works

```mermaid
flowchart TD
    plan["Living plan"] --> impl["Fresh implementer: one phase, one PR"]
    impl --> review["Independent reviewer at the exact head SHA"]
    review -->|"PASS"| merge["Merge pinned to the reviewed SHA"]
    review -->|"CHANGES REQUIRED"| brake{"Brakes: fix-round and integration-round limits; same blockers twice: approach check, then stop"}
    brake -->|"rounds left"| impl
    brake -->|"brake trips"| owner["Owner-decision batch"]
    merge --> next{"More phases?"}
    next -->|"yes"| impl
    next -->|"only phases waiting on decisions"| owner
    next -->|"no"| done["Plan done"]
    owner -->|"answers"| impl
```

The main session becomes a thin orchestrator that keeps its state in git, the plan and a review
ledger on each PR. For every phase, a fresh implementer subagent writes the change and opens a PR,
and a fresh reviewer that never saw the implementation checks it at its exact head SHA, running the
plan's validation itself (a small change to light text files that passes the light gate may land on
the orchestrator's own check instead). On CHANGES REQUIRED the implementer fixes (a small, fully
named fix: the orchestrator itself) and a new reviewer re-reviews (a small fix may get a short check
by the reviewer that refused it), until a brake trips: the fix-round limit, or the integration-round
limit; the same blockers twice in a row first trigger an approach check, then a stop. On PASS the
manager merges with the reviewed SHA as the expected head, so only a reviewed tree lands. Questions
only the owner can answer are batched with recommendations; the full design is in
[docs/how-manager-works.md](docs/how-manager-works.md).

## Documentation

| Document | Contents |
| --- | --- |
| [Skills in detail](docs/skills.md) | Every skill, the code-map commands and its hooks. |
| [Install and use](docs/usage.md) | Install scopes, updates, restarts, settings for long runs. |
| [How `manager` works](docs/how-manager-works.md) | The run loop, limits, models, reviews and merges. |
| [Learning from runs](docs/learning-from-runs.md) | The opt-in run record, usage lines and `manager-retro`. |
| [Development](docs/development.md) | Test suites, manifest checks, eval, trigger and calibration cases. |
| [Context cost](docs/context-cost.md) | What MCP servers add to a session and how to trim it. |
| [Design notes](docs/TODO.md) | Decisions, open items and the history of every version. |

## Credits

The review and planning discipline draws on ideas from
[obra/superpowers](https://github.com/obra/superpowers) (MIT). The `code-map` script's vault link
rules and secret-file patterns follow ideas from
[Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0);
no code was copied.

Versions 0.9.101 to 1.0.0 took ideas from Anthropic's public repositories, studied in a research
round on 2026-12-13 (ideas only; no code or text was copied):

- [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official):
  the `code-review` plugin's rules files on every changed path (nested `CLAUDE.md` and
  `AGENTS.md`), and the `claude-security` plugin's Bash guard keyed on `agent_type` (the
  read-only git guard for the reviewer and researcher).
- [anthropics/skills](https://github.com/anthropics/skills): `skill-creator`'s eval practice,
  behind the trigger-rate eval with near-miss negatives and the untuned-case split in `score.py`.
- [anthropics/claude-code](https://github.com/anthropics/claude-code): the changelog's
  SubagentStop `background_tasks`, behind the check that holds back an agent with a running job.
- [anthropics/claude-cookbooks](https://github.com/anthropics/claude-cookbooks): the PR review
  crew's practices, behind trusting a test run by its summary and not its exit code alone, and
  naming the faulty line before a fix.
- [anthropics/code-migration-kit-with-claude-code](https://github.com/anthropics/code-migration-kit-with-claude-code):
  how a disputed finding is settled, and banned operations enforced by configuration.
- [anthropics/defending-code-reference-harness](https://github.com/anthropics/defending-code-reference-harness):
  keeping review text out of a heredoc delimiter's reach (the SHA-named delimiter).

Versions 1.0.6 and 1.0.7 took ideas from a further research round (ideas only; no code or text
was copied): for the session handoff's dead ends, next-step check and key files, Anthropic's
Claude Code docs and engineering posts and the handoff commands
[willseltzer/claude-handoff](https://github.com/willseltzer/claude-handoff),
[REMvisual/claude-handoff](https://github.com/REMvisual/claude-handoff) and
[parcadei/Continuous-Claude-v3](https://github.com/parcadei/Continuous-Claude-v3); for the config
flags, the measurement note, the surgical-change clause, the cross-phase views and the `Rejected`
list, [affaan-m/ECC](https://github.com/affaan-m/ECC),
[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills),
[mattpocock/skills](https://github.com/mattpocock/skills) and
[bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD).

Version 1.0.12's `think-first` skill took ideas from a research round on prompt-clarifying
skills (ideas only; no code or text was copied):
[obra/superpowers](https://github.com/obra/superpowers) (`brainstorming`),
[cursor/plugins](https://github.com/cursor/plugins) (pstack's `sharpen` and `reframe`),
[github/spec-kit](https://github.com/github/spec-kit) (`/clarify`),
[garrytan/gstack](https://github.com/garrytan/gstack) (`plan-ceo-review`) and
[mattpocock/skills](https://github.com/mattpocock/skills) (`grilling`).

## Licence

MIT, copyright (c) 2026 Murat AYCI. See [LICENSE](LICENSE).
To report a vulnerability privately, see [SECURITY.md](SECURITY.md).

## Development

Plugin code is standard-library Python and POSIX `sh`.
Before a pull request, run the test suites and `claude plugin validate` as described in
[docs/development.md](docs/development.md), which also covers the eval, trigger and reviewer
calibration cases. The suites also run in CI on Linux, Windows and macOS
([.github/workflows/tests.yml](.github/workflows/tests.yml)).
