---
name: form-8814
description: Parents' election to report a child's interest and dividends (Form 8814, 2025) - who qualifies (child under 19, or under 24 and a full-time student, only interest/dividends/capital gain distributions totaling under $13,500, no estimated payments or withholding), the $2,700 amount added to the parent's income (Schedule 1 line 8z, split between qualified dividends and capital gain distributions), and the tax of 10% of the next $1,350 (up to $135) added to Form 1040 line 16. One form per child. Use when a parent asks about putting a child's investment income on their own return.
license: Apache-2.0
metadata:
  display_name: "Form 8814"
---
# Form 8814: child's interest and dividends on the parent's return

Beta. Not tax advice. All arithmetic in `calc/form_8814.py`; amounts in `rules/2025/constants.json`.

## Who can elect
- The child was under 19 at the end of 2025, or under 24 and a full-time student (a child born on January 1 counts as a year older at the end of the prior year).
- Income is only interest, ordinary dividends (including capital gain distributions and Alaska Permanent Fund dividends), totaling less than $13,500.
- The child would otherwise have to file, makes no estimated payments for 2025, has no overpayment applied from 2024, and had no federal withholding (no backup withholding).
- The parent is the one whose return is used under the Form 8615 rules (married filing jointly, or the custodial parent, or the parent with more taxable income).

## Lines
- Lines 1a-4: taxable interest, ordinary dividends, capital gain distributions; tax-exempt interest is reported on the parent's line 2a.
- Line 5 base $2,700; line 6 = line 4 − 5. If line 4 ≤ $2,700, nothing is added to the parent's income and there's no tax.
- Lines 7-10: line 6 is split by the qualified-dividend and capital-gain-distribution shares (decimals to 3 places): line 9 → parent's 3a (and 3b), line 10 → Schedule D line 13 (or Form 1040 line 7a).
- Line 12 → Schedule 1 line 8z ("Form 8814"), the rest of line 6.
- Line 13 base $1,350; line 15 tax = 10% of (line 4 − 1,350), capped at $135 → added to Form 1040 line 16 (box 1, Form 8814).
- Net investment income tax: line 12 is the amount included as investment income (Form 8960 line 7). The elected income also counts in the parent's MAGI.

## Refers out
A child with income other than interest and dividends, withholding, or estimated payments (then the child files and Form 8615 may apply); the 28%-rate and section 1250 parts of capital gain distributions (Schedule D Tax Worksheet).

## Files
`calc/form_8814.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
