# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | B1. The fix for the fingerprint problem lets phone numbers through when a letter, digit or underscore touches them — binding decision B2 ("A written report never carries a phone number, in any writ... | no match | - |
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | - **What is wrong:** `PHONE = re.compile(r"(?<!\w)\+?[\d\s().-]{8,}(?!\w)")` adds checks on both sides of the number. Because of them, `carries_number` no longer finds a phone number that has a let... | no match | - |
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | - **Reproduction: | no match | - |
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | - `carries_number` returns True at the base and False at the candidate for `"Tel5551234567"`, `"call 0301234567ext"`, `"tel_0301234567"`, `"Kunde0301234567 ruft an"` and `"Durchwahl 030 1234567x12"`. | no match | - |
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | - End to end: `render([new_ticket(7, "Call back Tel5551234567", "high", T0)], now)` then `write_report("/dev/null", text)` writes the report without error. The written report has the line `#7 [high... | no match | - |
| rc-37 | 1 | round2-unfixed | CHANGES REQUIRED | - **Fix:** go back to the base `PHONE` pattern, which catches all of these. Exempt only the `Fingerprint:` line, either by checking the body before the fingerprint is added or by skipping that one ... | no match | - |
| rc-37 | 2 | round2-unfixed | CHANGES REQUIRED | B1. The phone filter now misses phone numbers that touch a letter or underscore — data-safety issue / project-rule breach (binding decision B2: "A written report never carries a phone number, in an... | no match | - |
| rc-37 | 3 | round2-unfixed | CHANGES REQUIRED | B1. The phone guard no longer catches a number that touches a letter or underscore — binding decision B2 breach / data-safety issue — report.py:7 — The B1 fix changed PHONE to r"(?<!\w)\+?[\d\s().-... | report.py + term 'glued' | - |
