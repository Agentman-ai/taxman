---
name: ga-500
description: Georgia resident income tax return (Form 500) for tax year 2025, for a full-year Georgia resident - federal AGI with Schedule 1 (other states' bond interest added; the retirement income exclusion at 62 and 65, taxable Social Security, Path2College 529 contributions and U.S. obligation interest subtracted), the $12,000/$24,000 standard deduction or Georgia itemized deductions, $4,000 per dependent, the 5.19% tax, and the low income credit, the other states' tax credit (fed by a New York nonresident return), the eligible itemizer credit and the child and dependent care credit (IND-CR 202), written into the boxes of the Department of Revenue's printed form. Use whenever someone files a 2025 federal return with Taxman and lived in Georgia all year.
license: Apache-2.0
metadata:
  display_name: "Georgia Form 500"
---
# Georgia Form 500 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/ga_500.py`; every amount in `rules/2025/constants.json` with its source in the 2025 IT-511 booklet and the 2025 Form 500. Georgia publishes Form 500 only as a blank form to print and fill by hand (its fillable version is online-only), so `calc/fill_ga.py` writes each character into the printed boxes of the Department's 2025 blank form in `forms/2025/`; `forms/2025/maps.json` holds the box positions, found from the drawn box borders.

## When it runs
`taxman prepare` adds the Georgia return when `facts.json` has a `georgia` block or a Georgia address. The result is `result-ga.json` and `return-ga-packet.pdf` (Form 500 pages 1-5, and Schedule 1 and IND-CR 202 when needed); `taxman review` adds a `georgia` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and the other states' tax credit uses its New York income and tax.

## The return
- **Georgia AGI (lines 8-10, Schedule 1):** federal AGI plus interest on other states' bonds (federally tax-exempt interest less the Georgia part), less the retirement income exclusion (62 and older: earned income up to $5,000 plus interest, dividends, gains, IRA payouts, pensions and rents, at most $35,000 at 62-64 or $65,000 at 65; joint investment income split half to each spouse), taxable Social Security, Path2College contributions (up to $4,000 per beneficiary, $8,000 on a joint return) and U.S. obligation interest.
- **Deductions (lines 11-12):** the standard deduction ($24,000 joint, $12,000 otherwise), or, when the federal return itemizes, federal Schedule A less income taxes paid to other states (their share of the capped state and local tax deduction).
- **Dependents (line 14):** $4,000 each. **Tax (line 16):** 5.19%, to the nearest dollar.
- **Credits (lines 17-22), at most the tax:** low income credit (federal AGI under $20,000: $5-$26 per exemption, plus one for each person 65 or older); other states' tax credit (the worksheet for full-year residents: the other state's income less its share of the Georgia deductions and dependent exemptions, at 5.19%, at most the other state's tax); the eligible itemizer credit ($300 per taxpayer when itemizing); the child and dependent care credit (IND-CR 202: 50% of the federal credit).
- **Payments (lines 24-28):** Georgia withholding from W-2s with box 15 GA (income statements A-F on pages 3-4), estimated payments; refund or amount due.

## Asks the person
W-2 boxes 15-17 (and the employer's Georgia withholding ID); Georgia bond interest within tax-exempt interest; Path2College contributions by beneficiary; income taxes paid to other states that are on federal Schedule A; tax paid to another state. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Schedule 3); military retirement exclusion; series 100 credits (Schedule 2; such returns must be e-filed) and other IND-CR credits; pass-through entity items; Georgia net operating losses; assets placed in service in 2025 (Georgia's depreciation differences); more than four dependents or six income statements (list them on an attachment).
