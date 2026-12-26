---
description: A request with four separate parts and no research draws the final check
tags: [trigger-final-check]
runs: 2
max_turns: 30
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep, Write, Edit]
---
a few things in tools/render.py: add a --dry-run flag that only prints the settings, make the
worker count an optional --workers argument, and reject a region name with a slash in it. describe
all three in README.md and add them to the changelog. let me know once everything is in, i cant run
python here so just edit
