---
name: form-8615
description: Kiddie tax (Form 8615, 2025) - figures the child's tax when unearned income is over $2,700 and the child is under 18, or 18 or a full-time student under 24 whose earned income isn't more than half of their support, at least one parent alive, and not filing jointly. Net unearned income taxed at the parent's rate (with other children's amounts), using the Child's Unearned Income Worksheet, Line 5 Worksheets and the capital gain worksheet. Goes on the child's Form 1040 line 16. Use whenever a child or student dependent has investment income over $2,700.
license: Apache-2.0
metadata:
  display_name: "Form 8615"
---
# Form 8615: tax for certain children with unearned income

Beta. Not tax advice. All arithmetic in `calc/form_8615.py`; amounts in `rules/2025/constants.json`.

## Who must file it
- Unearned income over $2,700, a return is required, at least one parent alive at the end of 2025, and the child doesn't file jointly.
- Age at the end of 2025: under 18; or 18 with earned income not more than half of their support; or a full-time student 19-23 with the same support test (January 1 birthdays count as a year older).

## Lines
- Line 1: unearned income (taxable interest, dividends, capital gains, taxable scholarships not reported on a W-2, unearned-income parts of trust distributions, and so on) — from the Child's Unearned Income Worksheet when the child has adjustments or excluded income.
- Line 2: $2,700 if the child doesn't itemize; otherwise $1,350 + the larger of $1,350 or the itemized deductions directly connected to producing the unearned income.
- Line 3 = line 1 − line 2; line 4 = child's taxable income; line 5 = smaller of 3 and 4 (net unearned income), with Line 5 Worksheets when there's foreign earned income, capital gains, or qualified dividends.
- Lines 6-13: parent's taxable income plus all children's net unearned income, taxed at the parent's filing status; line 13 = the child's share of the extra tax.
- Lines 14-17: tax on the child's remaining income at the child's rates; line 16 = 13 + 15, line 17 = tax on line 4 at the child's rates; line 18 = larger of 16 and 17 → child's Form 1040 line 16 (box 2, Form 8615).
- The capital gain worksheet runs for each tax line when there are qualified dividends or capital gain.

## How it runs
`run(facts, 2025, tax)`, where `tax(taxable_income, qualified_dividends, net_capital_gain, filing_status)` is supplied by the caller (tax-computation in the pipeline). In the pipeline it runs after the child's regular tax when the fixture has `kiddie_tax` (the parent's return facts).

## Refers out
The Schedule D Tax Worksheet (28% gain or unrecaptured section 1250 gain), Schedule J, Form 2555, the Alternate Worksheet (net SE loss or NOL), parents with a different tax year, an amended parent's return. The 2025 child AMT exemption limit is not in effect (IRC 55(d)(4)(A)(iii) applies only before 2018 and after 2025), so no Form 6251 change is needed.

## Files
`calc/form_8615.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
