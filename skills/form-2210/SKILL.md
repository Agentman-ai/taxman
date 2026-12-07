---
name: form-2210
description: Underpayment of estimated tax by individuals (Form 2210, 2025) - the required annual payment (90% of 2025 tax or 100%/110% of 2024 tax), the $1,000 test, which Part II boxes apply, the four installments with withholding spread evenly, and the penalty worksheet at 7% a year counted day by day, with payments applied to the oldest underpayment first, and Schedule AI (annualized income, box C) when income came late in the year. Gives Form 1040 line 38. Use whenever a return owes $1,000 or more, has estimated tax payments, or the person asks about the underpayment penalty.
license: Apache-2.0
metadata:
  display_name: "Form 2210"
---
# Form 2210: underpayment of estimated tax

Beta. Not tax advice. All arithmetic in `calc/form_2210.py`; amounts and dates in `rules/2025/constants.json`.

## Part I: required annual payment
- Line 4 = 2025 tax after credits (Form 1040 line 22) + other taxes (Schedule 2 lines 4, 8 tax on distributions only, 9 with the household-employment rule, 11, 12, 17c and the rest the instructions list) − refundable credits (EIC, additional child tax credit, refundable AOTC, refundable adoption credit, net premium tax credit).
- Line 6 = withholding (Form 1040 line 25d plus excess social security, Schedule 3 line 11).
- No penalty if line 4 or line 7 (line 4 − line 6) is under $1,000, or 2024 had no tax liability (full 12-month year, citizen or resident all year).
- Line 9 = the smaller of 90% of line 4 and line 8: 100% of the 2024 tax, 110% if 2024 AGI was over $150,000 ($75,000 married filing separately). No 2024 return or a short year: line 9 = line 5.
- No penalty if withholding covers line 9.

## Part III: regular method
- Line 10: a quarter of line 9 for April 15, June 15, September 15, 2025 and January 15, 2026.
- Line 11: a quarter of withholding in each column plus estimated payments in the column's window (a payment on the next business day after a weekend due date counts on the due date; June 15, 2025 was a Sunday). A 2024 overpayment applied counts on April 15, 2025. A return filed and paid by January 31, 2026 puts that payment in column (d).
- Lines 12-18 carry overpayments forward and shortfalls into the next column.
- Penalty worksheet: each payment after a due date pays the oldest unpaid underpayment first (withholding isn't entered on line 1b); each piece is charged 7% a year × days / 365 in each rate period (April 16-June 30, July 1-September 30, October 1-December 31, 2025, January 1-April 15, 2026). Line 19 → Form 1040 line 38.

## Schedule AI (annualized income, box C)
- Periods ending March 31, May 31, August 31 and December 31, 2025, with income and deductions from January 1 to each period's end.
- Part II: net SE earnings (profit × 0.9235, 0 under $400), social security on up to $44,025 / $73,375 / $117,400 / $176,100 less wages, times 0.496 / 0.2976 / 0.186 / 0.124, plus Medicare times 0.116 / 0.0696 / 0.0435 / 0.029 (line 36). The deductible part of SE tax for line 1 is line 36 ÷ 8 / 4.8 / 3 / 2 (Pub. 505 (2025) Worksheet 2-7, lines 42-43).
- Part I: AGI × 4 / 2.4 / 1.5 / 1, less the larger of annualized itemized deductions or the standard deduction, less the QBI deduction (Form 8995 on the annualized amounts); tax on line 13, plus line 36 and other taxes, less credits; × 22.5% / 45% / 67.5% / 90%; line 27 is the smaller of that (less earlier installments) and 25% of line 9 plus what earlier columns didn't use.
- Line 27 replaces line 10 in every column. Used only when it lowers the penalty (box C; the form is then filed).
- In the pipeline, `annualized_income.periods` gives each period's income (total income less adjustments other than the SE tax deduction), itemized deductions, SE profit and social security wages; credits and other taxes for each period are asked for when the return has them.

## Boxes and waivers
- Box A (full waiver request): page 1 only, penalty left to the IRS. Box B: penalty less the waived amount. Box E: joint in only one of 2024 and 2025 and line 8 is less than line 5.
- Without box B, C or D the form isn't filed, but the penalty can go on line 38.

## How it runs
`run({filing_status, tax_after_credits, other_taxes, refundable_credits, withholding, prior_year_tax, prior_year_agi, estimated_payments, balance_paid_with_return, ...}, 2025)`. In the pipeline it runs after Form 1040 totals when `prior_year` (2024 tax and AGI) is known; the penalty goes on line 38, which adds to the amount owed or comes out of the overpayment. Without 2024 figures, line 38 is left blank with a note (the IRS figures it and bills).

## Refers out
Schedule AI with qualified dividends or capital gains in a period (the instructions don't say how to annualize them), withholding on actual dates (box D), farmers and fishers (Form 2210-F), the section 1062 farmland election, fiscal years, Form 1040-NR rules.

## Files
`calc/form_2210.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
