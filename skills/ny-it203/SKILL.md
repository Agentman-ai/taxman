---
name: ny-it203
description: New York nonresident and part-year resident income tax return (Form IT-203) for tax year 2025 - for someone who lived outside New York State and had New York income (a New Jersey, Connecticut or Pennsylvania commuter, a New York rental) or who moved into or out of New York in 2025. Federal and New York State amount columns, the wage allocation by days worked in New York (Form IT-203-B Schedule A, with days at home for a New York employer counted as New York days), the base tax as a full-year resident with Form IT-201's tables and credits, the income percentage, the part-year refundable share of the New York EIC and child care credit, and the DTF's PDFs filled. Its tax figure feeds the New Jersey credit for tax paid to New York. Use whenever a 2025 federal return goes with New York income for someone who wasn't a New York resident all year.
license: Apache-2.0
metadata:
  display_name: "New York Form IT-203"
---
# New York Form IT-203 (nonresident and part-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/ny_it203.py`; IT-203 amounts in `rules/2025/constants.json` with their source in the 2025 IT-203-I. The tax tables, rate schedules, recapture worksheets, standard deduction, household credit, IT-196, IT-215 and IT-216 are Form IT-201's and come from `skills/ny-it201`. The DTF's fillable PDFs (IT-203, IT-203-B) and their field maps are in `forms/2025/`; `calc/fill_ny203.py` fills them and uses ny-it201's builders for IT-196, IT-215, IT-216 and IT-2.

## When it runs
`taxman prepare` picks it instead of IT-201 when `facts.new_york.residency` is `nonresident` or `part_year`, or when there's a `new_york` block and the address is outside New York. The result is `result-ny.json` and `return-ny-packet.pdf`; `taxman review` adds a `new_york` section. When the person also lives in New Jersey, the New Jersey return's credit for tax paid to another jurisdiction (Schedule NJ-COJ) takes New York's income and tax from this return, unless the facts give them.

## The return
- **Federal amount column (lines 1-19):** the federal return, as on IT-201.
- **New York State amount column:** wages by Form IT-203-B Schedule A for each job (days worked in New York over days worked, rounded to four places; days at home for a New York employer are New York days), or all of a New York job's wages when all work was in New York; other New York-source income as given (`ny_source_income`: New York property, a New York business); part-year residents add everything received while a resident (`resident_period_income`). Adjustments (line 18) follow the income they relate to: IRA, HSA and educator expenses by the wage share, self-employment items by the business share, the early withdrawal penalty by the interest share, alimony by the line 17 share; student loan interest isn't New York-connected for the nonresident period.
- **Additions and subtractions (20-31):** Federal column as on IT-201 (other states' bond interest, 414(h), state refunds, New York and federal government pensions, Social Security, U.S. bond interest, the $20,000 pension exclusion at 59½). New York column: only the part that's in the New York column.
- **Base tax (32-44):** New York AGI from the Federal column, standard or itemized deduction (IT-196), dependent exemptions, the 2025 tax table, rate schedule or tax computation worksheet, the household credit, the child and dependent care credit (IT-216) and the earned income credit (IT-215), as for a full-year resident.
- **Income percentage and tax (45-50):** New York column line 31 over Federal column line 31, four places (it can exceed 1); line 46 is the base tax times that.
- **Payments (60-70):** New York tax withheld (W-2 box 17), New York City tax withheld claimed back, estimated payments, and for part-year residents the refundable share of the EIC (IT-215 lines 18-26) and child care credit (IT-216 lines 15-22) by resident-period federal AGI over federal AGI.

## Asks the person
Residency (and move date); living quarters in New York and days spent there; each New York job's days (or that all work was in New York); other New York-source income; part-year residents' income and adjustments for the resident period; W-2 boxes 15-17; New York bond interest. See `questions.json`.

## Refers out (says so, doesn't guess)
Statutory residents (living quarters in New York and 184 days or more: file IT-201); a New York filing status different from federal; part-year New York City or Yonkers residents (IT-360.1); the Yonkers nonresident earnings tax (Y-203); the MCTMT; business allocation for a business in and out of New York (IT-203-A); termination pay, stock options and restricted stock earned partly in New York (IT-203-F); a home office that's a bona fide employer office; IT-225 modifications, the 529 deduction, other IT-203-ATT credits and taxes; voluntary contributions; more than three jobs to allocate.
