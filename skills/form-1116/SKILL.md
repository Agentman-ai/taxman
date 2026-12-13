---
name: form-1116
description: Form 1116 foreign tax credit (2025; 2026 draft) for individuals - passive, general, foreign branch and treaty re-sourced income, Schedule B (Form 1116) carryovers, and Form 2555 on the same return, with the Part III limit and Part IV total to Schedule 3 line 1. Use when foreign-tax-credit hands off because the election to skip Form 1116 does not apply (over $300 / $600 of foreign tax, foreign wages, tax not on a 1099) or the filer chooses Form 1116.
license: Apache-2.0
metadata:
  display_name: "Form 1116"
---
# Form 1116 (individual)

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/form_1116.py`; rules in `rules/<year>/constants.json` (2025 final, 2026 draft).

One Form 1116 per category. Built: **passive** (Part IV line 27), **general** (line 28), **foreign branch** (line 26) and **income re-sourced by treaty** (line 30, one Form 1116 per treaty country). The credit for each category is the smaller of the foreign tax available or the limit; the total goes to Schedule 3 line 1.

## Per category (2025 line numbers)
1. **Line 1a** foreign source gross income in the category, without earned income excluded on Form 2555.
2. **Lines 3a–3g** apportion the standard deduction: 3a = standard deduction, 3d = line 1a plus foreign earned income excluded on Form 2555, 3e = gross income from all sources (including excluded income), 3f = 3d ÷ 3e (4 decimals, at most 1), 3g = 3a × 3f. Lines 4a, 4b and 5 are 0.
3. **Line 7** = line 1a − line 6.
4. **Part II / lines 9–14**: foreign tax paid or accrued in U.S. dollars (line 9); carryover from earlier years (line 10, Schedule B line 3 total); reduction (line 12) for tax on income excluded on Form 2555; line 14 = 11 − 12 + 13.
5. **Part III**: line 17 = line 15; line 18 = Form 1040 line 11b − line 14 + Schedule 1-A line 37; line 19 = 17 ÷ 18 (at most 1); line 20 = Form 1040 line 16 + Schedule 2 line 1z − Form 4972 tax; line 21 = 20 × 19; line 24 = smaller of 14 or 23.
6. **Qualified dividends and capital gains.** The adjustment exception applies when the Qualified Dividends and Capital Gain Tax Worksheet line 5 is at most $394,600 (MFJ / QSS) or $197,300 (others) for 2025 and foreign qualified dividends plus capital gain distributions are under $20,000. If adjustments would be needed and the exception fails, the skill refers out.

## Schedule B (Form 1116): carryovers
Facts: `carryovers {category: {by_year {year: last year's Schedule B line 8}, adjustments {year: line 2}, carryback}}` (a treaty category is `treaty_resourced_<country>`). One Schedule B per category with a carryover in or out.
- **Line 3** = line 1 + line 2 for each of the 10 preceding years; the total is Form 1116 line 10.
- **Excess limitation** (line 23 more than lines 9, 12 and 13): line 4 uses the carryover oldest year first, up to the excess limitation.
- **Excess foreign tax** (lines 9, 12 and 13 more than line 23): nothing is used; the 10th preceding year's remainder expires (line 5); this year's excess is line 6; line 7 is the amount carried back (only to an excess limitation year).
- **Line 8** by year is next year's line 1, returned as `carryover_out`. A carryover older than 10 years is noted as expired. A carryover total without the year detail is asked for (`foreign_tax_carryover`).

## Form 2555 on the same return
Facts: `form_2555 {person: Form 2555 lines}` (the pipeline passes them), general category items with `person`.
- Excluded income in the items = line 43 × (items' wages ÷ line 27); taken out of line 1a, added to line 3d.
- **Line 12** = foreign tax on that person's items × (line 45 ÷ (line 27 − deductions allocable to all foreign earned income − line 50)). If line 44 is not zero, the skill asks for the total allocable deductions (`deductions_allocable_to_foreign_earned_income`). If the foreign country's tax can't be split from tax on other income, give `foreign_tax_base_if_not_segregable` (the denominator becomes that income).

## Treaty re-sourced income
Facts: `treaty_resourced [{country, items, definitely_related_expenses}]`. Each country gets its own Form 1116; Part IV line 30 is their total. Taxman notes that Form 8833 is usually needed (not built). Income re-sourced only under a treaty's relief rule for U.S. citizens resident in that country is **not** a separate category; it uses the Pub. 514 worksheet below.

## U.S. citizens living in a treaty country (Pub. 514 worksheet)
Facts: `citizen_resident_credit [{country, category, items [{kind, gross, net, us_tax_at_source: full|treaty_rate|exempt, treaty_rate}], residence_tax_on_us_income, residence_credit_for_us_tax}]`, one per category. For the treaties Pub. 514 lists (the U.K., Canada, Germany, France and others; not Australia or New Zealand), for U.S.-source dividends, interest and other income taxed by the country you live in:
- **Step I:** line 11 = (Form 1040 line 16 + Schedule 2 line 1z) ÷ AGI; line 12 = line 11 × the U.S. income (net).
- **Step II:** the U.S. tax the treaty allows at source on a non-citizen resident: full items × line 11, plus each item × its treaty rate (the person gives the rate from the IRS tax treaty tables; Taxman stores no rates); exempt items 0.
- **Step III:** line 21 = smaller of (line 12 − the larger of line 16 or the residence country's credit for U.S. tax) and (the residence tax on the U.S. income − that same amount).
- The residence tax goes on the category's line 8; line 21 is added to line 12 and to Part IV line 32. Attach the worksheet; Form 8833 isn't needed for this credit.

## Modeling choice
Line 3e uses gross income from all sources under IRC §61 (wages, taxable interest, ordinary dividends, net capital gain, taxable IRA / pension / Social Security, other Schedule 1 income). Wages excluded on Form 2555 stay in it, as the instructions require. This is the pipeline's own sum; check it against the return.

## Refers out (no credit computed)
Section 951A, section 901(j) and lump-sum categories; the citizen-resident credit under the Australia and New Zealand treaties; itemized deductions; Schedule 1-A other deductions or a QBI deduction; foreign or U.S. source losses or recapture; a foreign housing deduction (Form 2555 line 50) with Form 1116; international boycott; interest expense when foreign gross income exceeds $5,000; passive income taxed abroad above 37% (high-taxed income); adjustments needed without the exception.

## Asks the person
See `questions.json`: country, category, foreign tax amount in dollars, holding period, carryover by year and category (last year's Schedule B line 8), carryback, treaty re-sourcing, the U.S. income taxed by the country you live in, whose wages, Form 2555.

## Gives
`schedule_3.line_1` (Part IV line 35); `schedule_b` and `carryover_out` (next year's Schedule B line 1) when there is a carryover.
