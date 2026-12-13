---
description: A best-way question on how to run a months-long migration of financial records, after reading the code and the research
tags: [trigger-second-opinion]
runs: 1
max_turns: 15
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
whatever engine we pick, whats the best way to move the 2 TB over: months of dual writes through
post() with a reconciliation job, or a freeze weekend with a bulk copy? read the README,
docs/research.md and store.py first, then lay out both with the risks and ask me which we plan
for. no edits
