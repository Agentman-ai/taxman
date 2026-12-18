---
name: oh-it1040
description: Ohio resident income tax return (Form IT 1040) for tax year 2025, for a full-year Ohio resident - federal AGI with the Schedule of Adjustments (non-Ohio bond interest added; state refunds, taxable Social Security, U.S. obligation interest, 529 and STABLE contributions, disability and survivor benefits and unreimbursed medical and health insurance costs deducted), the business income deduction and 3% business rate (Schedule of Business Income), exemptions by MAGI, the 2025 brackets, the Schedule of Credits (retirement income, senior citizen, child care, exemption, joint filing, earned income, and the resident credit for tax paid to another state on the IT RC, fed by a New York nonresident return), use tax and withholding (Schedule of Ohio Withholding), with the Department of Taxation's fill-in PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Ohio all year.
license: Apache-2.0
metadata:
  display_name: "Ohio Form IT 1040"
---
# Ohio Form IT 1040 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/oh_it1040.py`; every amount in `rules/2025/constants.json` with its source in the 2025 Ohio IT 1040 / SD 100 instructions and the 2025 schedules. The Department of Taxation's fill-in IT 1040 bundle (IT 1040 and its Schedules of Adjustments, Business Income, Credits, Dependents and Ohio Withholding) and IT RC, with their field maps, are in `forms/2025/`; `calc/fill_oh.py` fills them.

## When it runs
`taxman prepare` adds the Ohio return when `facts.json` has an `ohio` block or an Ohio address. The result is `result-oh.json` and `return-oh-packet.pdf`; `taxman review` adds an `ohio` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and the IT RC uses its New York income and tax.

## The return
- **Ohio AGI (lines 1-3):** federal AGI plus Schedule of Adjustments additions (interest from other states' bonds: the federally tax-exempt interest less the Ohio part) less its deductions: state and local refunds, taxable Social Security, U.S. obligation interest (1099-INT box 3, and fund dividends you give), 529 and STABLE contributions (up to $4,000 per beneficiary), disability and survivor benefits, unreimbursed medical and health insurance costs (the worksheet: premiums while not eligible for Medicare or an employer plan, long-term care premiums, and other premiums and care above 7.5% of federal AGI), and the business income deduction.
- **Business income (Schedule of Business Income):** Schedule C profit (and other business income you give); up to $250,000 ($125,000 married filing separately) deducted; the rest taxed at 3%. Business sources listed in Part 4.
- **Exemptions (line 4):** you, your spouse and each dependent, $2,400, $2,150 or $1,900 each by MAGI (Ohio AGI plus the business income deduction); none at $750,000 or more.
- **Tax (lines 5-8c):** nonbusiness income by the 2025 brackets (none up to $26,050; $342 plus 2.75% to $100,000; $2,394.32 plus 3.125% above) plus the business tax.
- **Credits (line 9, Schedule of Credits):** retirement income (Table 2, up to $200), senior citizen ($50 at 65), child and dependent care (MAGI under $40,000), exemption ($20 each, MAGI less exemptions under $30,000), joint filing (5-20% of tax up to $650 when each spouse has $500 of qualifying income), earned income (30% of the federal EIC), and the resident credit (IT RC: the lesser of the other state's tax and the Ohio tax times the share of Ohio AGI it taxed, four places without rounding; none for Indiana, Kentucky, Michigan, Pennsylvania or West Virginia wages). All nonrefundable.
- **Use tax (line 12)**, withholding from W-2s with box 15 OH (Schedule of Ohio Withholding), estimated payments, refund or amount due.

## Asks the person
W-2 boxes 15-17; school district number (and whether it has an income tax); Ohio bond interest within tax-exempt interest; 529 and STABLE contributions; medical and health insurance costs; disability or survivor benefits; tax paid to another state; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (IT NRC); school district income tax (SD 100) and city income tax; pass-through entity income and IT K-1 credits; uniformed services retirement and military pay outside Ohio; lump sum retirement and distribution credits; certificate-based credits; assets placed in service in 2025 (168(k) and 179 add-back); the estimated tax interest penalty (IT/SD 2210). Business income other than Schedule C must be given as `ohio.other_business_income`.
