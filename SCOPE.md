# Scope: release 2026.0.5 (tax year 2025; tax year 2026 as a draft estimate, see evals/2026/RULES-2026.md)

## Supported
- **Form 1040** for 2025: all filing statuses, dependents, standard or itemized deductions, Schedule 1-A deductions.
- **Income:**
  - wages (W-2), interest and dividends, capital gains (Schedule D, Form 8949), IRA, pension and annuity distributions, Social Security
  - sole proprietorships (Schedule C), rentals and royalties (Schedule E), farms (Schedule F, Form 4835), partnership, S corporation and trust K-1 amounts
  - installment sales, section 1256 contracts, sales of business property
- **Credits:** child tax and other dependents, earned income, child care, education, saver's, energy, clean vehicle, refueling property, adoption, elderly or disabled, foreign tax, premium tax, renewable electricity, general business.
- **Other taxes:** self-employment, AMT, Additional Medicare, net investment income, household employment, IRA and HSA additional taxes, kiddie tax, estimated-tax penalty.
- **Output:** the official IRS 2025 PDFs, filled and flattened, in attachment order, for print-and-mail filing.

## Not supported
- State and local returns.
- E-file. Returns are printed, signed and mailed.
- Amended returns (1040-X), other tax years, nonresident returns (1040-NR).
- Business entity returns (1065, 1120, 1120-S, 1041).
- Foreign account reports: FBAR (FinCEN 114) and Form 8938. Treaty positions (Form 8833).
- Foreign tax credit (Form 1116) beyond passive and general income: carryovers (Schedule B), other categories, use with Form 2555 or itemized deductions, the AMT foreign tax credit.
- Parts of supported forms that print blank (their totals are filled): Form 2441 provider and person rows, Form 8863 Part III, Form 4562 lines 19-20 and Part V, Form 3800 Part III, Form 2210 Schedule AI, Form 8839 per-child columns, Form 8582 worksheets, Form 8283 Section B, Form 8862.

## When Taxman stops
Each form skill lists what it refers out. When a return hits one of those cases, Taxman says so in plain words and doesn't present the return as ready.
