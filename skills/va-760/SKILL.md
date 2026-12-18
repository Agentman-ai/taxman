---
name: va-760
description: Virginia resident income tax return (Form 760) for tax year 2025, for a full-year Virginia resident - federal AGI with Schedule ADJ additions and subtractions (other states' bond interest; U.S. obligation interest, military benefits, basic military pay), the age deduction, taxable Social Security and state refunds, the standard deduction or Virginia Schedule A, the $930 and $800 exemptions, child care and Commonwealth Savers deductions, the 2%-5.75% tax, the Spouse Tax Adjustment, the credit for tax paid to another state (Schedule OSC, fed by a New York nonresident return), the low-income credit or the refundable Virginia earned income credit, consumer's use tax and withholding, with Virginia Tax's fillable PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Virginia all year.
license: Apache-2.0
metadata:
  display_name: "Virginia Form 760"
---
# Virginia Form 760 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/va_760.py`; every amount in `rules/2025/` (constants.json, the tax table in tax_table.json, locality codes and use tax rates in localities.json) with its source in the 2025 Form 760 instructions. Virginia Tax's 2025 fillable Form 760, Schedule ADJ, Schedule A and Schedule OSC and their field maps are in `forms/2025/`; `calc/fill_va.py` fills them.

## When it runs
`taxman prepare` adds the Virginia return when `facts.json` has a `virginia` block or a Virginia address. The result is `result-va.json` and `return-va-packet.pdf`; `taxman review` adds a `virginia` section. Tax year 2025 only. When the facts also have a New York nonresident return, Taxman prepares it first and Schedule OSC uses its New York income and tax.

## The return
- **Income (lines 1-9, Schedule ADJ):** federal AGI plus other states' bond interest; less the age deduction, taxable Social Security, state refunds, U.S. obligation interest, military benefits (up to $40,000 a person) and basic military pay (up to $15,000, phased out by $30,000).
- **Age deduction (line 4):** $12,000 each for those born on or before January 1, 1961; reduced $1 for each $1 of federal AGI less taxable Social Security above $50,000 (single) or $75,000 (married, combined); no income test for those born on or before January 1, 1939.
- **Deductions (lines 10-13):** Virginia Schedule A if you itemized federally (medical above 10%, property taxes without the cap, the state income tax taken back out, the limited itemized deduction worksheet at high incomes), otherwise $8,750 ($17,500 joint); $930 per person and dependent, $800 more for 65 or older and for blind; child care expenses the federal credit was based on; Commonwealth Savers contributions up to $4,000 per account.
- **Tax (lines 16-18):** the tax table or rate schedule (2%, 3%, 5%, 5.75% over $17,000), $0 under the filing threshold, less the Spouse Tax Adjustment (up to $259) for a couple who both have income.
- **Credits (lines 23-24):** Schedule OSC for tax paid to another state; the better of the Credit for Low-Income Individuals and the refundable 20% Virginia earned income credit. Virginia makes you choose between these credits and the age deduction (and between the low-income credit and the 65/blind exemptions): Taxman works out each choice and keeps the best one.
- **Use tax (line 33):** your figure, your untaxed purchases at your locality's rate, or 0 (the "no sales tax due" oval).
- **Payments:** Virginia withholding by spouse (W-2s with box 15 VA), estimated and extension payments; refund or amount due.

## Asks the person
W-2 boxes 15-17; the city or county where they lived (locality code); Virginia bond interest within tax-exempt interest; military benefits or basic military pay; Commonwealth Savers contributions; tax paid to another state; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents (760PY) and nonresidents (763); pass-through entity income and PTE credits; Schedule CR credits; Virginia net operating losses; fixed-date conformity adjustments for assets placed in service in 2025; dependents claimed on someone else's return; other Schedule ADJ codes; estimated tax penalty (760C).
