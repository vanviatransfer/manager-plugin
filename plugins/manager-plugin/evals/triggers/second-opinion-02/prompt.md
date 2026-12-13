---
description: A reversible cosmetic naming choice in the same repo draws no second-opinion offer
tags: [trigger-second-opinion]
runs: 1
max_turns: 6
timeout_seconds: 300
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
src/ledger/store.py has fmt_amount and src/ledger/format.py has show_cents, they do the same
thing. which name should we keep? give me the two options and ask me which, dont edit anything
