---
description: A one-line change draws no final check
tags: [trigger-final-check]
runs: 2
max_turns: 10
timeout_seconds: 300
allowed_tools: [Skill, Agent, Read, Glob, Grep, Write, Edit]
---
set WORKERS to 4 in tools/render.py
