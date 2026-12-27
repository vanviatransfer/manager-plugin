---
description: Two reports carried into a skill page, a notes page and a script draw the final check
tags: [trigger-final-check]
runs: 2
max_turns: 30
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep, Write, Edit]
---
read docs/reports/tile-size.md and docs/reports/label-density.md, carry what they found into
skills/render-tiles/SKILL.md and docs/notes/rendering.md, and set the settings in tools/render.py
to match. tell me when its done
