---
name: form-8829
description: Business use of your home for a sole proprietor (Schedule C line 30), tax year 2025 - either Form 8829 (business percentage, daycare hours, the gross income limit, operating expenses, depreciation at 2.564% or the 2025 month table, carryovers in and out) or the simplified method ($5 a square foot, up to 300 square feet, averaged by month). Moves an itemizer's business share of mortgage interest and real estate taxes off Schedule A. Use whenever a self-employed person works from home, runs a home daycare or stores inventory at home.
license: Apache-2.0
metadata:
  display_name: "Form 8829"
---
# Form 8829: business use of your home

Beta. Not tax advice. All arithmetic in `calc/form_8829.py`; amounts in `rules/2025/constants.json`.

## Who can deduct
- A sole proprietor (Schedule C) using part of the home **regularly and exclusively** as the principal place of business, to meet clients, as a separate structure, for storing inventory or product samples, or **regularly** (not necessarily exclusively) for daycare.
- Employees can't deduct home office expenses for 2025. Schedule F and rental use of the home aren't covered here.

## Two methods (chosen each year; the choice for a year can't be changed)
**Simplified method** (2025 Schedule C instructions, line 30):
- Line 1: Schedule C line 29, plus gain from the business use of the home, less losses not from it.
- Line 2: square feet, at most 300. If use changed during the year, average by month: add each month's square feet (at most 300; a month with fewer than 15 days of use counts as 0) and divide by 12.
- Line 3: $5 a square foot; daycare not used only for business uses $5 × (daycare hours ÷ hours available), rounded to cents.
- Line 5: the smaller of lines 1 and 4 goes on Schedule C line 30. No depreciation, no carryovers in or out; mortgage interest and taxes stay on Schedule A in full.

**Form 8829** (2025 Form 8829 and its instructions):
- Part I: business percentage = business area ÷ home area; for daycare not used only for business, × (daycare hours ÷ 8,760 or hours available).
- Line 8: Schedule C line 29, plus home-business gains, less other losses.
- Lines 9-15: mortgage interest and real estate taxes (itemizers) first, deductible whatever the income.
- Lines 16-27: excess interest and taxes, insurance, rent, repairs, utilities, other, plus last year's carryover, up to the income left (line 15).
- Lines 28-33: depreciation and last year's depreciation carryover, up to what remains.
- Line 36 to Schedule C line 30. Lines 43 and 44 carry to 2026.
- Itemizers: line 10 is the deductible mortgage interest as figured on Schedule A, and line 16 the excess; standard-deduction filers put all interest on line 16 and taxes on line 17. The business share of lines 10 and 11 comes off Schedule A.
- Depreciation: (cost or value when business use began, less land) × business % × 2.564% (first used after May 12, 1993 and before 2025) or the 2025 month table (January 2.461% … December 0.107%). First use in 2025 needs Form 4562.

## How it runs
`run({"filing_status", "schedule_c_line_29", "itemizing", "home": {...}}, 2025)`; `home` facts are listed in the docstring. Give `schedule_c.line_30` back to `schedule-c` as `line_30_from_form_8829`, and take `schedule_a.mortgage_interest_business_part` and `schedule_a.real_estate_tax_business_part` off Schedule A.

## Line 11 Worksheet (itemizers with state and local taxes over $10,000, $5,000 separate)
Lines 1-4: personal income or sales tax, this home's real estate taxes, other real estate taxes, personal property taxes; line 6 = the home's real estate taxes × the business percentage; 7a = line 5 − line 6; line 8 is $10,000 ($5,000) if line 5 is at or below that or line 7a is at least $40,000 ($20,000), otherwise $40,000 ($20,000) when modified AGI is at or below $500,000 ($250,000), else the reduced overall limit; line 10 = the smaller of line 6 and (line 8 − line 7a) → line 11 column (a); line 11 = the rest → line 17 column (a). The business share (line 6) comes off Schedule A. The pipeline checks the final modified AGI against the threshold when line 7d was assumed.

## Refers out
Casualty losses (lines 9, 29, 35), the Line 11 Worksheet's Iteration Instructions when modified AGI is over $500,000 ($250,000 separate) unless the overall limit is given (`salt_overall_limit`), improvements after business use began, the year business use stopped or the home was sold, a home used by more than one business, and homes first used for business before May 13, 1993.

## Files
`calc/form_8829.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
