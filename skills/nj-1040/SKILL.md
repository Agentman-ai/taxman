---
name: nj-1040
description: New Jersey resident income tax return (Form NJ-1040) for tax year 2025, for a full-year New Jersey resident, built from the federal return's pieces - New Jersey gross income by category (wages from W-2 box 16, taxable interest without U.S. Treasury interest and with other states' bonds, dividends, business, gains, pensions; no Social Security or unemployment; no loss carried across categories), the pension and other retirement income exclusions at 62, exemptions (regular, senior, blind/disabled, veteran, dependents, college students), medical expenses over 2%, the property tax deduction (up to $15,000, 18% of rent) or $50 credit, the 2025 tax table and rate schedules, the credit for tax paid to another state such as New York (Schedule NJ-COJ), use tax, health coverage (Schedule NJ-HCC), the New Jersey EITC (40% of federal), the child and dependent care credit and the New Jersey child tax credit, with the Division's PDFs filled. Use whenever someone files a 2025 federal return with Taxman and lived in New Jersey all year.
license: Apache-2.0
metadata:
  display_name: "New Jersey Form NJ-1040"
---
# New Jersey Form NJ-1040 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/nj_1040.py`; every amount in `rules/2025/constants.json` with its source in the 2025 NJ-1040 instructions. The Division's fillable PDFs and their field maps are in `forms/2025/`; `calc/fill_nj.py` fills them (the NJ-1040 has one box per digit, located by position). Shared state machinery is in `skills/state-returns`.

## When it runs
`taxman prepare` adds the New Jersey return when `facts.json` has a `new_jersey` block or a New Jersey address. The result is `result-nj.json` and `return-nj-packet.pdf`; `taxman review` adds a `new_jersey` section. Tax year 2025 only.

## The return
- **Gross income (lines 15-29):** wages from W-2 box 16 (box 1 when a W-2 has no New Jersey row, with a note); taxable interest less U.S. Treasury interest, plus interest from other states' bonds; dividends; business and farm income; net gains from this year's sales only (Schedule NJ-DOP: no federal loss carryover, no $3,000 loss limit); pensions, annuities and IRAs at the federal taxable amount; this year's net rents (no prior-year passive losses); net gambling winnings; alimony. A net loss in a category makes no entry. Social Security and unemployment aren't income. Pension exclusion (line 28a) at 62 or disabled with income up to $150,000 ($100,000 / $75,000 / $50,000; 50%/37.5%/25% and 25%/18.75%/12.5% above $100,000 and $125,000) and the unclaimed exclusion on Worksheet D (line 28b) when wages and business income are $3,000 or less.
- **Exemptions and deductions:** $1,000 each, $1,000 senior (65+) and blind/disabled, $6,000 veteran, $1,500 per dependent, $1,000 per college student under 22; medical expenses over 2% of gross income plus self-employed health insurance; alimony paid.
- **Property tax:** 18% of rent or the property tax on the main home; the deduction (up to $15,000) when it saves at least $50, otherwise the $50 credit (Worksheets H and I); 65+ or disabled under the filing threshold: the credit.
- **Tax:** the 2025 tax table under $100,000 (tax at the $50 row's midpoint, matching all 1,824 rows parsed) and Tax Rate Schedules A and B; no tax at or below the $20,000 / $10,000 filing threshold.
- **Credit for tax paid to another jurisdiction** (Schedule NJ-COJ, one jurisdiction): the income taxed by both over New Jersey gross income, to seven places, times the New Jersey tax, at most the other tax. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares the IT-203 first and uses its New York income and tax (line 50) unless `other_jurisdictions` is given.
- **Use tax** (line 51, never blank: amount, the Division's chart, or 0) and **Schedule NJ-HCC** (full-year coverage).
- **Payments and refundable credits:** New Jersey withholding (W-2 box 17, 1099s), estimated payments, the EITC (40% of federal), the child and dependent care credit (50%-10% of the federal credit allowed, taxable income up to $150,000), the child tax credit ($1,000-$200 per child 5 or younger, taxable income up to $80,000).

## Asks the person
W-2 boxes 15-17 (and New Jersey wages for out-of-state W-2s); county/municipality code; tax paid to another state; home ownership or rent; New Jersey bond interest; pension contributions New Jersey taxed; veteran, disability and college students; 1099 withholding and estimated payments; health coverage; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (NJ-1040NR); civil union or other filing status differences; pension or IRA contributions New Jersey taxed (Worksheets A-C); partnerships and S corporations (NJ-BUS-1, NJK-1); business depreciation differences; the foreign earned income exclusion; more than one other jurisdiction; months without health coverage (shared responsibility payment); NJBEST, NJCLASS and tuition deductions; excess UI/DI/FLI withheld (NJ-2450, noted); the EITC for 18-24-year-olds without children; Senior Freeze base-year amounts; charitable fund contributions.
