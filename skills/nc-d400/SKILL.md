---
name: nc-d400
description: North Carolina resident income tax return (Form D-400) for tax year 2025, for a full-year North Carolina resident - federal AGI with Schedule S (other states' bond interest added; state refunds, U.S. obligation interest, taxable Social Security, Bailey and uniformed services retirement deducted), the child deduction, the standard deduction or North Carolina itemized deductions (Schedule A), the 4.25% tax, the credit for tax paid to another state (D-400TC, fed by a New York nonresident return), consumer use tax and withholding, with the Department of Revenue's web-fill PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in North Carolina all year.
license: Apache-2.0
metadata:
  display_name: "North Carolina Form D-400"
---
# North Carolina Form D-400 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/nc_d400.py`; every amount in `rules/2025/constants.json` with its source in the 2025 D-401 instructions. The Department's 2025 web-fill D-400, Schedule S, Schedule A and D-400TC and their field maps are in `forms/2025/`; `calc/fill_nc.py` fills them.

## When it runs
`taxman prepare` adds the North Carolina return when `facts.json` has a `north_carolina` block or a North Carolina address. The result is `result-nc.json` and `return-nc-packet.pdf`; `taxman review` adds a `north_carolina` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and D-400TC uses its New York income and tax.

## The return
- **Income (lines 6-9, Schedule S):** federal AGI plus interest on other states' bonds; less state and local refunds in federal income, U.S. obligation interest, taxable Social Security and railroad retirement, Bailey retirement benefits (vested North Carolina or federal government retirees) and qualifying uniformed services retirement, as given.
- **Child deduction (line 10):** per child who got the federal child tax credit, $3,000 down to $0 by federal AGI and filing status.
- **Deduction (line 11):** the larger of the standard deduction ($12,750 single or separate, $19,125 head of household, $25,500 joint or surviving spouse) and Schedule A: mortgage interest and property tax together up to $20,000, charitable gifts, medical costs above 7.5% of federal AGI.
- **Tax (line 15):** 4.25% of taxable income (none when it's negative).
- **Credit (line 16, D-400TC):** for tax paid to another state, the lesser of the North Carolina tax times the share of income taxed there (four places) and the net tax paid there, one worksheet per state.
- **Use tax (line 18):** your figure, 0 (the "no use tax due" circle), or the Department's table.
- **Payments:** North Carolina withholding by spouse (W-2s with box 15 NC), estimated payments; refund or amount due.

## Asks the person
W-2 boxes 15-17; North Carolina bond interest within tax-exempt interest; Bailey or uniformed services retirement; veteran status (asked on page 1); tax paid to another state; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Schedule PN); pass-through entity items (NC K-1, taxed PTE); business, energy and historic rehabilitation credits; North Carolina net operating losses; assets placed in service in 2025 (bonus depreciation and Section 179 add-backs); estimated tax penalty (D-422).
