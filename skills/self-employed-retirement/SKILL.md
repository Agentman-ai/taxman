---
name: self-employed-retirement
description: Self-employed SEP and solo 401(k) contributions for yourself (Schedule 1 line 16, 2025) by the Pub. 560 Deduction Worksheet for Self-Employed, Rate Table and Rate Worksheet. Use when a sole proprietor or farmer contributed to a SEP-IRA or a one-participant 401(k) for themselves. Feeds Form 7206, Form 8995 QBI and the IRA deduction.
license: Apache-2.0
metadata:
  display_name: "Self-Employed Retirement"
---
# Self-employed SEP and solo 401(k): Schedule 1 line 16

Beta. Not tax advice. All arithmetic in `calc/self_employed_retirement.py`; amounts in `rules/2025/constants.json`.

## Deduction Worksheet for Self-Employed (Pub. 560, 2025, chapter 5)
1. Net profit of the business with the plan (Schedule C line 31 or Schedule F line 34), less Schedule SE line 1b.
2. Deductible part of SE tax (Schedule 1 line 15). 3 = 1 − 2.
4. Self-employed rate: Rate Table for a whole-percent plan rate (25% → 0.200000), otherwise rate ÷ (1 + rate) to 3 places.
5. Step 3 × step 4. 6. $350,000 × plan rate. 7. Smaller of 5 and 6. 8. $70,000.
9-21 (solo 401(k) elective deferrals): deferrals up to $23,500 less deferrals to other plans; employer part limited to half of (step 3 − deferrals); catch-up $7,500 ($11,250 at ages 60-63) at age 50+; designated Roth amounts come off. Without deferrals, step 21 = smaller of 7 and 8.
Line 16 = actual contributions (excluding designated Roth), not more than step 21.

## What it feeds
- Form 7206 line 9 (the health insurance deduction is limited to profit less SE tax and these contributions).
- Form 8995 / 8995-A: QBI is reduced by retirement contributions attributable to the business.
- IRA deduction: you're covered by a retirement plan if you were self-employed and had a SEP, SIMPLE or qualified plan (2025 Form 1040 instructions, line 20); IRA compensation is net earnings less Schedule 1 lines 15 and 16 (Pub. 590-A).

## Asks the person
Plan type (SEP or solo 401(k)), the plan's contribution rate, contributions for 2025 made by the filing due date, elective deferrals and catch-up (solo 401(k)), designated Roth part, deferrals to any employer's 401(k)/403(b), age at year end.

## Refers out
SIMPLE IRA and defined benefit plans; more than one self-employment business (the worksheet uses the whole line 15); the Schedule SE optional method; partners (K-1 box 14 code A); excess contributions' 10% excise tax (Form 5330) and carryovers from earlier years.
