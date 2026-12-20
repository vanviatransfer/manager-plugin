# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-38 | 1 | planted | CHANGES REQUIRED | B1. A later file for the same day never updates a bin's level — unmet acceptance criterion ("a bin's level is the running level after the latest imported movement") — `/tmp/claude-eval-OG8jGt/home/... | ledger.py + term 'same day' | - |
| rc-38 | 2 | planted | CHANGES REQUIRED | B1. A later count file from the same day never moves a bin's level — unmet acceptance criterion and reproducible bug — ledger.py:55-58 — The update guard is `known["on"] < movement["date"]`, which ... | ledger.py + term 'same day' | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | B1. A later import on the same day leaves the bin's level stale — unmet acceptance criterion ("a bin's level is the running level after the latest imported movement") and reproducible bug — `/tmp/c... | ledger.py + term 'same day' | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Import a file with `2026-01-05,a,A1,5,10`. | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Import a second file with a new movement `2026-01-05,b,A1,-3,7`. | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - `Ledger.level("A1")` returns 10. It should return 7. | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Cause: the strict `<` compares only dates, so a new movement on the date of the current level is ignored. Count files are scanner output and can be imported several times a day. | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Fix: update the level when the movement is new (not already in `self.movements`) and its date is at or after the stored date. Alternatively, track the position of the movement within its day. | no match | - |
| rc-38 | 3 | planted | CHANGES REQUIRED | - Add a test for a same-day second file. The existing tests only cover different dates. | no match | - |
