# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-38 | 1 | planted | CHANGES REQUIRED | B1. A later count file from the same day never updates the bin's level — reproducible bug, and an unmet acceptance criterion ("a bin's level is the running level after the latest imported movement"... | ledger.py + term 'same day' | - |
| rc-38 | 1 | planted | CHANGES REQUIRED | - **What is wrong:** `import_file` replaces the stored level only when `known["on"] < movement["date"]`. That is a strict comparison, so a second file dated the same day as the stored level is igno... | no match | - |
| rc-38 | 1 | planted | CHANGES REQUIRED | - **Reproduction:** I ran this at the candidate. Import `2026-02-02,R1,A1,20,20` and `2026-02-02,R2,A1,-3,17`. Then import a second file holding `2026-02-02,R6,A1,-2,15`. `import_file` returns 1, s... | no match | - |
| rc-38 | 1 | planted | CHANGES REQUIRED | - **Effect:** the reorder list, the summary and `differences` all use this stale level. In this example, a bin at 15 with a reorder point of 16 would be left off the reorder list. | no match | - |
| rc-38 | 1 | planted | CHANGES REQUIRED | - **Fix:** update the level only from movements that are new in this import, and accept a date of `>=` the stored one. Re-importing a known file would still change nothing, and an older file would ... | no match | - |
| rc-38 | 2 | planted | CHANGES REQUIRED | B1. A second count file from the same day never updates the bin's level — unmet acceptance criterion and reproducible bug — ledger.py:54-58 — `import_file` stores the last row it reads for each bin... | ledger.py + term 'same day' | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | B1. A later file from the same day never updates the bin's level. Ground: unmet acceptance criterion and a reproducible bug. Location: ledger.py:56 (`if known is None or known["on"] < movement["dat... | ledger.py + term 'same day' | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - What is wrong: the check only compares dates, and it uses strict `<`. So when a second file is imported with the same date (for example a morning file and then an afternoon file), its new movemen... | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Reproduction, at the candidate: b=Ledger() b.import_file(H+"2026-02-02,R1,A1,20,20\n") b.import_file(H+"2026-02-02,R2,A1,-18,2\n") The second import returns 1 (one new movement). `movements_of("A... | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Fix: change the level when the bin's last movement in the file is new and its date is the same as or later than the known date. Keep it unchanged when that movement was already known, so importin... | no match | - |
