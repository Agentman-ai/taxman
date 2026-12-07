---
name: form-8919
description: Uncollected social security and Medicare tax on wages (Form 8919, 2025) - for a worker paid as an independent contractor who was really an employee, with reason code A, C, G or H; the pay is wages on Form 1040 line 1g and the worker owes only the employee half (6.2% up to the wage base and 1.45%) on Schedule 2 line 6 instead of self-employment tax. One form per person. Use when someone got a 1099-NEC for work done as an employee.
license: Apache-2.0
metadata:
  display_name: "Form 8919"
---
# Form 8919: uncollected social security and Medicare tax on wages

Beta. Not tax advice. All arithmetic in `calc/form_8919.py`; rates and codes in `rules/2025/constants.json`.

## Who can use it
The firm didn't withhold social security and Medicare tax, and one reason applies:
- **A**: filed Form SS-8 and got a determination that you were an employee.
- **C**: other IRS correspondence says you were an employee.
- **G**: filed Form SS-8 and haven't heard back.
- **H**: got both a W-2 and a 1099-NEC from the firm and the 1099-NEC pay was for work as an employee.
Without one of these, the pay is self-employment income (Schedule C and Schedule SE).

## Lines
- Lines 1-5: one row per firm (name, EIN, reason code, SS-8 date, wages). **Line 6** total → Form 1040 line 1g and Form 8959 line 3.
- Line 7 $176,100; line 8 = W-2 boxes 3 and 7, RRTA tier 1 and Form 4137 line 10; line 9 = 7 − 8; **line 10** = smaller of 6 and 9 (Schedule SE line 8c).
- Line 11 = 6.2% × line 10; line 12 = 1.45% × line 6; **line 13** → Schedule 2 line 6.

## Files
`calc/form_8919.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
