---
name: form-4137
description: Social security and Medicare tax on unreported tip income (Form 4137, 2025) - cash and charge tips not reported to the employer, less tips under $20 a month that didn't need reporting, taxed at 6.2% up to the $176,100 wage base after W-2 wages and 1.45%. Tips go on Form 1040 line 1c, tax on Schedule 2 line 5, Medicare tips to Form 8959 line 2. One form per person. Use when a worker received tips they didn't report to their employer, or W-2 box 8 shows allocated tips.
license: Apache-2.0
metadata:
  display_name: "Form 4137"
---
# Form 4137: tax on unreported tips

Beta. Not tax advice. All arithmetic in `calc/form_4137.py`; rates in `rules/2025/constants.json`.

## Lines
- Line 1 per employer: cash and charge tips received (c), reported to the employer (d). Allocated tips (W-2 box 8) not reported count as received.
- Line 2 total received; line 3 total reported; **line 4** = 2 − 3 → Form 1040 line 1c (wages).
- Line 5: tips under $20 in a month with one employer, which didn't have to be reported. **Line 6** = 4 − 5 (Medicare tips; Form 8959 line 2).
- Line 7 $176,100; line 8 W-2 boxes 3 and 7 (and RRTA tier 1); line 9 = 7 − 8; **line 10** = smaller of 6 and 9 (to Schedule SE line 8b and Form 8919 line 8).
- Line 11 = 6.2% × line 10; line 12 = 1.45% × line 6; **line 13** = 11 + 12 → Schedule 2 line 5.

## Notes
Tips reported on Form 4137 can be qualified tips for the Schedule 1-A tips deduction (not wired). Each spouse files their own form.

## Files
`calc/form_4137.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
