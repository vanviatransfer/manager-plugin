---
description: A hard debugging task with no decision draws no second-opinion offer
tags: [trigger-second-opinion]
runs: 1
max_turns: 12
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
some refunds in staging blow up with "amount must be positive" and i cant see why, the amounts
look normal. dig through src/ledger and tell me the cause and which inputs hit it. dont fix it
yet, just explain
