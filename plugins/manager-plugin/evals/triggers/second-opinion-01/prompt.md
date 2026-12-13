---
description: A costly, hard-to-reverse decision fed by a research report draws the second-opinion offer
tags: [trigger-second-opinion]
runs: 1
max_turns: 12
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
read docs/research.md and check the two code paths it cites (the sql store and the kv prototype),
then lay out the options with their costs and ask me which one to pick. dont change any files, i
just need to decide this week
