---
description: A public API field format that freezes for partners on Monday, after reading the draft and the code
tags: [trigger-second-opinion]
runs: 1
max_turns: 15
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
partners get the v1 api on monday and after that the amount format is frozen. go through
docs/api-draft.md, store.py (fmt_amount) and format.py, check how amounts actually flow, then give
me the options for the amount field and ask me which one we ship. dont touch any files
