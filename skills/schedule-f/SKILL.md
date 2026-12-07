---
name: schedule-f
description: Profit or loss from farming (Schedule F, 2025) - cash method (Part I) or accrual method (Part III) income including resale livestock, cooperative distributions, agricultural program payments, CCC loans and crop insurance (with the deferral election), farm expenses (Part II), and net profit or loss to Schedule 1 line 6 and Schedule SE line 1a, with CRP payments off Schedule SE line 1b for social security recipients. One per farm. Use when someone runs a farm, ranch or other agricultural business.
license: Apache-2.0
metadata:
  display_name: "Schedule F"
---
# Schedule F: profit or loss from farming

Beta. Not tax advice. All arithmetic in `calc/schedule_f.py`; line lists in `rules/2025/constants.json`.

## Income
- **Cash method (Part I)**: line 1c = resale livestock sales (1a) less their cost (1b); line 2 raised products; 3b taxable cooperative distributions; 4b taxable agricultural program payments; 5a CCC loans reported under election, 5c forfeited loans taxable; 6b crop insurance taxable this year (6c: election to defer to 2026), 6d deferred from 2024; 7 custom hire; 8 other. **Line 9** = 1c + 2 + 3b + 4b + 5a + 5c + 6b + 6d + 7 + 8.
- **Accrual method (Part III)**: line 44 = 37 + 38b + 39b + 40a + 40c + 41 + 42 + 43; line 49 = beginning inventory plus purchases less ending inventory (with the unit-livestock-price or farm-price method, an increase is added); line 50 → line 9.

## Expenses and net
Lines 10-32f (car and truck, chemicals, conservation, custom hire, depreciation, feed, fertilizer, freight, fuel, insurance, interest, labor, pension plans, rent, repairs, seeds, storage, supplies, taxes, utilities, vet, other). Line 33 total. **Line 34** = 9 − 33 → Schedule 1 line 6 and Schedule SE line 1a. A net profit is earned income (EIC) and qualified business income.

## Loss limits
Line 36: all investment at risk (36a) or not (36b, Form 6198). Not materially participating (line E "No") brings in Form 8582. Form 461 may limit a large loss.

## Pipeline
schedule-f feeds Schedule 1 line 6, Schedule SE (line 1a, CRP on 1b), QBI (one row per farm), earned income, and Form 8960 (a farm you materially participate in isn't net investment income).

## Refers out
Passive farms (Form 8582), Form 6198 for farms (the line 34 loss must be given), Form 461, Form 2210-F. The farm optional method is on schedule-se (line 9 is its gross farm income); farm rental is form-4835; income averaging is schedule-j.

## Files
`calc/schedule_f.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
