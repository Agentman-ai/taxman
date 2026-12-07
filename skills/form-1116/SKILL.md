---
name: form-1116
description: Form 1116 foreign tax credit (2025) for individuals - passive category (funds, foreign dividends and interest) and general category (foreign wages) income, with the Part III limit and Part IV total to Schedule 3 line 1. Use when foreign-tax-credit hands off because the election to skip Form 1116 does not apply (over $300 / $600 of foreign tax, foreign wages, tax not on a 1099) or the filer chooses Form 1116.
license: Apache-2.0
metadata:
  display_name: "Form 1116"
---
# Form 1116 (individual)

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/form_1116.py`; rules in `rules/2025/constants.json`.

One Form 1116 per category. Built: **passive** (Part IV line 27) and **general** (line 28). The credit for each category is the smaller of the foreign tax paid or the limit; the total goes to Schedule 3 line 1.

## Per category (2025 line numbers)
1. **Line 1a** foreign source gross income in the category.
2. **Lines 3a–3g** apportion the standard deduction: 3a = standard deduction, 3d = line 1a, 3e = gross income from all sources, 3f = 3d ÷ 3e (4 decimals, at most 1), 3g = 3a × 3f. Lines 4a, 4b and 5 are 0 (no itemized deductions, no allocable interest built).
3. **Line 7** = line 1a − line 6.
4. **Part II** lines 8–14: foreign tax paid or accrued in U.S. dollars, no carryover (line 10 = 0), no reduction (line 12 = 0).
5. **Part III**: line 17 = line 15; line 18 = Form 1040 line 11b − line 14 + Schedule 1-A line 37; line 19 = 17 ÷ 18 (at most 1); line 20 = Form 1040 line 16 + Schedule 2 line 1z − Form 4972 tax; line 21 = 20 × 19; line 24 = smaller of 14 or 21 (no line 22 or 23 reductions).
6. **Qualified dividends and capital gains.** If the Qualified Dividends and Capital Gain Tax Worksheet is used, the adjustment exception applies when that worksheet's line 5 is at most $394,600 (MFJ / QSS) or $197,300 (others) and foreign qualified dividends plus capital gain distributions are under $20,000. If adjustments would be needed and the exception fails, the skill refers out.
7. Foreign tax above the limit (line 14 − line 24) is reported as excess; the carryover itself needs Schedule B (Form 1116), not built.

## Modeling choice
Line 3e uses gross income from all sources under IRC §61 (wages, taxable interest, ordinary dividends, net capital gain, taxable IRA / pension / Social Security, other Schedule 1 income). This matches the Form 1116 instructions for line 3e but is the pipeline's own sum; check it against the return.

## Refers out (no credit computed)
Categories other than passive and general; itemized deductions; Schedule 1-A other deductions or a QBI deduction (lines 3a / 3b apportionment not built); a prior-year carryover (Schedule B); foreign losses or recapture; Form 2555; international boycott; interest expense when foreign gross income exceeds $5,000; passive income taxed abroad above 37% (high-taxed income); adjustments needed without the exception.

## Asks the person
See `questions.json`: country, category (investment vs wages), foreign tax amount in dollars, holding period, prior carryover, Form 2555.

## Gives
`schedule_3.line_1` (Part IV line 35).
