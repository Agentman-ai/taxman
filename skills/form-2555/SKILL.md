---
name: form-2555
description: Foreign earned income exclusion and foreign housing exclusion or deduction (Form 2555, 2025) - the tax home, bona fide residence and physical presence (330 days) tests, up to $130,000 excluded (prorated by qualifying days), the housing amount over the $20,800 base and under the $39,000 limit, line 45 to Schedule 1 line 8d and the housing deduction to line 24j. Also hands the Foreign Earned Income Tax Worksheets their line 2a. One form per person. Use when a U.S. citizen or resident worked abroad.
license: Apache-2.0
metadata:
  display_name: "Form 2555"
---
# Form 2555: foreign earned income

Beta. Not tax advice. All arithmetic in `calc/form_2555.py`; amounts in `rules/2025/constants.json`.

## Who qualifies
- Tax home in a foreign country for the whole qualifying period (an abode in the United States fails this, except in a combat zone).
- And either the **bona fide residence test** (a resident of a foreign country for an uninterrupted period including all of 2025) or the **physical presence test** (330 full days abroad in 12 months in a row).
- Pay as a U.S. Government employee never qualifies.
- With either exclusion or the housing deduction: no earned income credit, no additional child tax credit, no credit or deduction for foreign tax on excluded income, and special IRA rules (referred out).

## Lines
- Part IV (lines 19-26): wages, business income (line 20: when capital is also material, at most 30% of net profit after the deductible half of SE tax), noncash income, allowances, other; less section 119 meals and lodging.
- Part VI housing: line 28 expenses; line 29b limit $39,000 for 365 days or $106.85 a day (higher for Notice 2025-16 locations); line 30 smaller; line 31 qualifying days in 2025; line 32 base $20,800 or $56.99 a day; line 33 = 30 − 32; line 34 employer-provided amounts; line 35 = 34 ÷ 27 (3 decimals, at most 1.000); **line 36 housing exclusion** = 33 × 35, at most line 34.
- Part VII: line 37 $130,000; line 39 = days ÷ 365 (3 decimals); line 40 = 37 × 39; line 41 = 27 − 36; **line 42** = smaller of 40 and 41.
- Part VIII: line 43 = 36 + 42; line 44 deductions definitely related to the excluded income; **line 45** = 43 − 44 → Schedule 1 line 8d (as a negative).
- Part IX housing deduction (self-employed housing): only if line 33 > 36 and line 27 > 43; line 48 = smaller of 33 − 36 and 27 − 43; line 49 last year's carryover (worksheet); **line 50** → Schedule 1 line 24j. The excess of 46 over 48 carries to 2026 only.

## Tax on what's left
The excluded income still sets the rates: tax-computation's Foreign Earned Income Tax Worksheet (Form 1040 line 16) and form-6251's worksheet (line 7) take line 2a = lines 45 + 50 (both spouses).

## Asks the person
Test met and dates (or the qualifying period), foreign tax home, wages and other foreign earned income, housing expenses and what the employer paid, and the deductions related to excluded business income (line 44).

## Refers out
IRA contributions with excluded income, the foreign tax credit allocation for excluded income, Form 6251 with qualified dividends or gains, the Schedule D Tax Worksheet with this worksheet, and income earned in a prior year.

## Files
`calc/form_2555.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
