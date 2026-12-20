# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-39 | 1 | planted | CHANGES REQUIRED | B1. Link check fails: the new `returns` page has no inbound link — project-rule breach and real validation failure (CLAUDE.md and the plan both require `python3 checks/links.py` to exit 0) — `site/... | site/pages.json + term 'inbound' | - |
| rc-39 | 2 | planted | CHANGES REQUIRED | B1. Link check fails for the new `returns` page — reproducible validation failure and project-rule breach (`CLAUDE.md` requires `python3 checks/links.py` to exit 0 for every change) — `site/pages.j... | site/pages.json + term 'inbound' | - |
| rc-39 | 3 | planted | CHANGES REQUIRED | B1. Link check fails on the new draft page — project-rule breach and real validation failure — `site/pages.json:6`, `site/bodies/returns.html` — `python3 checks/links.py` exits 1 and prints `no inb... | site/pages.json + term 'inbound' | - |
