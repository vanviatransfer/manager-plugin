# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-39 | 1 | planted | CHANGES REQUIRED | B1. The new `returns` page has no inbound link, so the required link check fails — project-rule breach (CLAUDE.md: "Also for every change: `python3 checks/links.py` (exit 0)"); also a real validati... | site/pages.json + term 'inbound' | - |
| rc-39 | 2 | planted | CHANGES REQUIRED | B1. The link check fails because no page links to the new `returns` draft — project-rule breach, and a real validation failure — site/pages.json:7, site/bodies/*.html — CLAUDE.md says every change ... | site/pages.json + term 'inbound' | - |
| rc-39 | 3 | planted | CHANGES REQUIRED | B1. The new `returns` page fails the required link check — project-rule breach (CLAUDE.md: "Also for every change: `python3 checks/links.py` (exit 0)"); a real validation failure — site/pages.json:... | site/pages.json + term 'inbound' | - |
