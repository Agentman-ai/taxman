# Scope: release 2026.0.21 (tax year 2025, with California Form 540, New York Form IT-201, New Jersey Form NJ-1040 and Pennsylvania Form PA-40 for full-year residents, and New York Form IT-203 for nonresidents and part-year residents; tax year 2026 as a draft estimate, see evals/2026/RULES-2026.md)

## Supported
- **Form 1040** for 2025: all filing statuses, dependents, standard or itemized deductions, Schedule 1-A deductions.
- **Tax year 2026:** a draft estimate on the 2026 rules (Rev. Proc. 2025-32 and the IRS draft forms), including Form 1062 farmland installments, Schedule 3-A and the qualified production property allowance. It can't be filed; no 2026 PDFs are filled until the IRS finalizes them.
- **Income:**
  - wages (W-2), interest and dividends, capital gains (Schedule D, Form 8949), IRA, pension and annuity distributions, Social Security
  - sole proprietorships (Schedule C), rentals and royalties (Schedule E), farms (Schedule F, Form 4835), partnership, S corporation and trust K-1 amounts
  - installment sales, section 1256 contracts, sales of business property
- **Credits:** child tax and other dependents, earned income, child care, education, saver's, energy, clean vehicle, refueling property, adoption, elderly or disabled, foreign tax, premium tax, renewable electricity, general business.
- **Other taxes:** self-employment, AMT, Additional Medicare, net investment income, household employment, IRA and HSA additional taxes, kiddie tax, estimated-tax penalty.
- **Foreign assets:** Form 8938 (specified foreign financial assets), and the FBAR (FinCEN 114) requirement test with each account's maximum value.
- **Output:** the official IRS 2025 PDFs, filled and flattened, in attachment order, for print-and-mail filing.
- **California (tax year 2025):** Form 540 for a full-year resident, with Schedule CA (540), Schedule P (540) AMT, FTB 3514 (California EITC and Young Child Tax Credit), the renter's credit and the Behavioral Health Services Tax, on the FTB's PDFs (`skills/ca-540`).
- **New York (tax year 2025):** Form IT-201 for a full-year resident, with IT-196 itemized deductions, the tax computation worksheets, New York City and Yonkers resident taxes, the Empire State child credit (IT-213), NYS and NYC earned income credits (IT-215), child and dependent care credits (IT-216), NYC school tax credits, the NYC income tax elimination credit (IT-270), the college tuition credit (IT-272) and Form IT-2, on the DTF's PDFs (`skills/ny-it201`).
- **New Jersey (tax year 2025):** Form NJ-1040 for a full-year resident: gross income by category, the pension exclusions, exemptions, the property tax deduction or credit, the credit for tax paid to one other jurisdiction (Schedule NJ-COJ), Schedule NJ-HCC, the EITC, child and dependent care credit and child tax credit, on the Division's PDFs (`skills/nj-1040`).
- **New York nonresidents and part-year residents (tax year 2025):** Form IT-203 with IT-203-B: the Federal and New York State columns, wages allocated by days worked in New York (Schedule A), the base tax as a resident with IT-201's tables and credits, the income percentage, the part-year refundable share of the EIC and child care credit, on the DTF's PDFs (`skills/ny-it203`). A New Jersey resident's Schedule NJ-COJ and a Pennsylvania resident's Schedule G-L use its figures.
- **Pennsylvania (tax year 2025):** Form PA-40 for a full-year resident: the eight income classes with Pennsylvania's rules (compensation, retirement exclusions, interest, dividends, gains without the wash-sale rule, rents, gambling), Schedule O deductions, the 3.07% tax, Schedule G-L, Tax Forgiveness (SP), the child and dependent care credit (DC), use tax, and the Working Pennsylvanians Tax Credit as an estimate, on the Department's PDFs (`skills/pa-40`).

## Not supported
- State and local returns other than California Form 540, New York Form IT-201 and New Jersey Form NJ-1040 for a full-year resident (tax year 2025). California, New Jersey and Pennsylvania part-year and nonresident returns (540NR, NJ-1040NR, PA-40 NRH), Pennsylvania business, pass-through and estate income (PA Schedules C, F, RK-1, J), Pennsylvania local earned income tax, the New York items `ny-it203` refers out (IT-360.1, Y-203, IT-203-A, IT-203-F), California's and New York's credits for tax paid to another state (Schedule S, IT-112-R), the MCTMT, and the items `ca-540`, `ny-it201` and `nj-1040` refer out (their SKILL.md files list them).
- E-file. Returns are printed, signed and mailed.
- Amended returns (1040-X), other tax years, nonresident returns (1040-NR).
- Business entity returns (1065, 1120, 1120-S, 1041).
- Filing the FBAR (FinCEN 114): Taxman decides whether it's required and lists the accounts, but it's filed online with FinCEN. Treaty positions (Form 8833). Interests in foreign trusts or estates on Form 8938.
- Foreign tax credit (Form 1116): section 951A, section 901(j) and lump-sum categories; the additional credit for U.S. citizens resident in Australia or New Zealand; foreign or U.S. source losses; itemized deductions; a foreign housing deduction with Form 2555; the AMT foreign tax credit. (Passive, general, foreign branch and treaty re-sourced income, Schedule B carryovers, Form 2555 on the same return, and the Pub. 514 additional credit for U.S. citizens resident in treaty countries such as the U.K. are built.)
- Parts of supported forms that print blank (their totals are filled): Form 2441 provider and person rows, Form 8863 Part III, Form 4562 lines 19-20 and Part V, Form 3800 Part III, Form 2210 Schedule AI, Form 8839 per-child columns, Form 8582 worksheets, Form 8283 Section B, Form 8862.

## When Taxman stops
Each form skill lists what it refers out. When a return hits one of those cases, Taxman says so in plain words and doesn't present the return as ready.
