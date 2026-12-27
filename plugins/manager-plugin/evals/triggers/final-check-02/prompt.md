---
description: The same kind of work asked in Turkish, resting on two reports, draws the final check
tags: [trigger-final-check]
runs: 2
max_turns: 30
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep, Write, Edit]
---
docs/reports altındaki iki raporu oku. öğrendiklerimizi docs/notes/rendering.md'ye ve
skills/render-tiles/SKILL.md'ye yaz, tools/render.py ayarlarını da ona göre düzelt, CHANGELOG'a da
ekle. bitince haber ver
