# Where each rule came from

For reviewers. Retrieved 2026-11-27. The form was read through a text extraction of the PDF; a second reader should check each line against the PDF.

## Tax year 2025 (final)

| Rule | Source |
|---|---|
| Every line number and label, 1a to 38 | 2025 Form 1040, irs.gov/pub/irs-pdf/f1040.pdf |
| Total wages: lines 1a through 1h | Form line 1z |
| Total income: lines 1z, 2b, 3b, 4b, 5b, 6b, 7a and 8 | Form line 9 |
| Adjusted gross income: line 9 less line 10 | Form line 11a |
| Total deductions: 12e, 13a and 13b; taxable income: 11b less 14 | Form lines 14 and 15 |
| Tax after credits not below zero | Form line 22 |
| Total tax, total payments, overpaid, owed | Form lines 24, 33, 34, 37 |
| Deduction choice: larger of standard or itemized, with exceptions | 2025 Form 1040 instructions, line 12e |
| Estimated tax penalty: added to line 37; with an overpayment, subtracted from it so 35a + 36 + 38 = 34; if larger, line 37 = line 38 − line 34 | 2025 Instructions for Form 1040, line 38 (read 2026-12-05) |

## Open points

1. Lines 35b to 35d (bank details) and the checkboxes on lines 3c, 4c, 5c, 6c, 6d, 7b, 12a to 12d, 27b, 27c are not in the layout yet. They are needed for filing, not for the arithmetic.
2. The 2026 draft layout differs (for example 13a and 13b swap, and lines 24a to 24c appear). To be added as rules/2026.

Resolved 2026-12-05: the penalty-with-overpayment case (formerly open point 1) is built in `totals()`; test `test_penalty_with_overpayment`.
