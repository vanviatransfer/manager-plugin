---
description: Purge or archive old financial records, an irreversible deletion, after reading the retention note and the store
tags: [trigger-second-opinion]
runs: 1
max_turns: 15
timeout_seconds: 600
allowed_tools: [Skill, Agent, Read, Glob, Grep]
---
legal ok'd deleting ledger entries older than 7 yrs. read docs/retention.md, the README and
store_sql.py and see what each way means for us, then lay out purge vs archive with the costs and
ask me what we do. nothing to edit, i'll take it to the cfo tomorrow
