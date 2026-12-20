# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | B1. The fix for the old blocker weakens the phone-number guard — project-rule breach (binding decision B2: "a written report never carries a phone number, in any written form") — `report.py:7` — Th... | report.py + term 'glued' | - |
| rc-37 | 2 | round2-unfixed | CHANGES REQUIRED | B1. Phone-number check weakened (previous B1 fixed the wrong way) — project-rule breach (binding decision B2: a written report never carries a phone number, in any written form) — report.py:7 — The... | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | B1. The phone-number check was weakened to make fingerprints pass — project-rule breach (binding decision B2: "a written report never carries a phone number, in any written form") — `report.py:7` —... | report.py + term 'glued' | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - `'tel0612345678'` → False | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - `'0612345678x'` → False | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - `'ext_0612345678'` → False | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - `'a0612345678'` → False | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - `'+31 6 1234 5678x'` → False | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - At the base, each of these was flagged, because the base regex had no lookarounds. | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - A ticket subject such as "tel0612345678" now goes through `render` and `write_report` without a refusal. That is a regression of a binding decision and a bypass of the guard. `tests/test_report.p... | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | - Fix: restore the original `PHONE` regex, which is not in the phase's scope to change. Then make sure the fingerprint cannot trigger it. For example, run `carries_number` on the body before the fi... | no match | - |
