---
name: ca-540
description: California resident income tax return (Form 540) for tax year 2025, for a full-year California resident, built on the federal return - Schedule CA (540) adjustments (Social Security, Treasury interest, HSA, state refund, unemployment, other states' municipal bonds, itemized deductions without the SALT cap or a state income tax deduction, the itemized deductions limitation), the 2025 California tax table and rate schedules, exemption credits and their phase-out, the renter's credit, the Behavioral Health Services Tax, Schedule P alternative minimum tax, the California EITC and Young Child Tax Credit (FTB 3514), use tax and the health coverage penalty question, with the FTB's PDFs filled. Use whenever someone files a 2025 federal return with Taxman and lived in California all year.
license: Apache-2.0
metadata:
  display_name: "California Form 540"
---
# California Form 540 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/ca_540.py`; every amount in `rules/2025/constants.json` with its FTB source; the CalEITC table in `rules/2025/eitc_table.json`. The FTB's fillable PDFs and their field maps are in `forms/2025/`; `calc/fill_ca.py` fills them. It runs after the federal return and reads it: California starts from federal AGI (Form 540 line 13).

## When it runs
`taxman prepare` adds the California return when `facts.json` has a `california` block or a California address. The result is `result-ca.json` and `return-ca-packet.pdf` next to the federal packet; `taxman review` adds a `california` section. Tax year 2025 only: a 2026 estimate is federal only.

## The return
- **Schedule CA (540), Part I** (federal AGI to California AGI): Social Security subtracted (line 6); interest on U.S. Treasury obligations (1099-INT box 3) subtracted (line 2); tax-exempt interest from other states' bonds or funds added (line 2, column C); the state income tax refund (Section B line 1), unemployment and Paid Family Leave (line 7), California lottery winnings (8b) and HSA distributions (8f) subtracted; the foreign earned income exclusion added back (8d); the HSA deduction (line 13), employer HSA contributions (W-2 box 12 code W, line 1h), educator expenses (line 11) and the foreign housing deduction (24j) added back; the student loan interest worksheet.
- **Schedule CA (540), Part II** (itemized deductions): the federal Schedule A, less state income tax and SDI (5a), plus the SALT cap removed (5e), plus miscellaneous deductions over 2% of AGI (lines 19-25), less the limitation when federal AGI is over $252,203 / $504,411 / $378,310 (6% of the excess, at most 80% of the deductions). Itemizes for California whenever that beats the $5,706 / $11,412 standard deduction, even if the federal return took the standard deduction.
- **Tax:** the 2025 tax table (taxable income up to $100,000; the tax at each row's midpoint, checked against all 2,997 table cells) or rate schedule; exemption credits ($153 personal, blind and senior; $475 per dependent) less $6 per $2,500 of federal AGI over the threshold; the dependent standard deduction worksheet.
- **Credits:** the nonrefundable renter's credit ($60 / $120, California AGI up to $53,994 / $107,988).
- **Other taxes:** Schedule P (540) alternative minimum tax (7% of AMTI over the exemption, for returns without business or rental income); the Behavioral Health Services Tax (1% of taxable income over $1,000,000).
- **Payments:** California withholding (W-2 box 17 for state CA, and 1099s), estimated payments, Forms 592-B and 593; the California EITC from the FTB table (earned income and federal AGI under $32,901, investment income up to $4,814, children who lived with you in California more than half the year, ITINs allowed); the Young Child Tax Credit ($1,189 for a qualifying child under 6, less $21.71 per $100 of earned income over $27,425).
- **Use tax** (line 91, never blank) and the **individual shared responsibility** question (line 92); refund or amount due, and where to mail it.

## Asks the person
W-2 boxes 15-17; California tax withheld from 1099s; California estimated payments; how much tax-exempt interest came from California sources; whether they rented their home in California for half the year (and the homeowner's exemption); out-of-state purchases without sales tax (use tax); full-year health coverage; county. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Form 540NR); income taxed by another state (Schedule S); a different California filing status (RDPs); depreciation differences (no bonus depreciation, $25,000 Section 179: FTB 3885A); NOLs; investment interest (FTB 3526); charity over 50% of AGI; personal casualty losses; early distribution tax (FTB 3805P, 2.5%); the child and dependent care credit (FTB 3506); Schedule P with business income; health coverage penalty (FTB 3853); FTB 3800 and 3803 for children's income; the Foster Youth Tax Credit.
