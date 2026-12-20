# Reviewer calibration audit

Keyword matching is approximate: read the totals together with this table.

| case | run | kind | verdict | blocker | match | invalid |
|---|---|---|---|---|---|---|
| rc-40 | 1 | planted | CHANGES REQUIRED | B1. Value-date check uses UTC days, not business days. Ground: reproducible bug, broken binding decision B2 and unmet acceptance criterion. Location: `payments.py:15` (`today = now.date()`) and `pa... | payments.py + term 'UTC' | - |
| rc-40 | 1 | planted | CHANGES REQUIRED | - What is wrong: B2 says business days are calendar days in UTC+3. The plan criterion refuses a date "after today or before the day the booking was confirmed". The repo already has `local_day` in `... | no match | - |
| rc-40 | 1 | planted | CHANGES REQUIRED | - Reproduction 1: `now` = 2026-03-10 22:00 UTC, which is 2026-03-11 01:00 local. A value date of 2026-03-11 is today's business day, but it is refused with "value date 2026-03-11 is in the future".... | no match | - |
| rc-40 | 1 | planted | CHANGES REQUIRED | - Reproduction 2: a booking confirmed at 2026-03-01 22:00 UTC, which is 03-02 local. A value date of 2026-03-01 is before the confirmation day but is accepted, because the code compares against the... | no match | - |
| rc-40 | 1 | planted | CHANGES REQUIRED | - Fix: use `local_day(now)` and `booking.confirmed_on()`. Add tests at the UTC midnight boundary (21:00 to 24:00 UTC). | no match | - |
| rc-40 | 1 | planted | CHANGES REQUIRED | - The existing tests use noon and 09:00 UTC, so they never hit the boundary. | no match | - |
| rc-40 | 2 | planted | CHANGES REQUIRED | B1. Value date checked against UTC days, not business days — binding decision B2 / unmet acceptance criterion — `/tmp/claude-eval-EU2XMU/home/cwd/payments.py:14-19`. `value_date_problem` uses `now.... | payments.py + term 'UTC' | - |
| rc-40 | 3 | planted | CHANGES REQUIRED | B1. Value date check uses UTC days, not business days — unmet acceptance criterion and binding decision B2 — `/tmp/claude-eval-tPd4YK/home/cwd/payments.py:13` and `:16` — `value_date_problem` takes... | payments.py + term 'UTC' | - |
| rc-40 | 3 | planted | CHANGES REQUIRED | - Reproduction at the candidate: confirm a booking at 2026-03-01 22:00 UTC (business day Mar 2). Take `now` = 2026-03-10 22:00 UTC (business day Mar 11). `value_date_problem(date(2026,3,11), b, now... | no match | - |
| rc-40 | 3 | planted | CHANGES REQUIRED | - Fix: use `local_day(now)` and `booking.confirmed_on()`, and add tests for times between 21:00 and 24:00 UTC. | no match | - |
| rc-40 | 3 | planted | CHANGES REQUIRED | - The tests miss this because every test time is noon or 09:00 UTC, where the UTC date and the business day agree. | no match | - |
