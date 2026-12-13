---
name: form-4562
description: Depreciation and section 179 for a sole proprietor's equipment, tax year 2025 - Form 4562 Part I (section 179, $2,500,000 limit reduced above $4,000,000, business income limit, carryover), Part II special depreciation allowance (100% for property acquired after January 19, 2025, 40% before, election out or to use 40%), and Part III MACRS for 3- to 20-year property with the half-year or mid-quarter convention (Pub. 946 Tables A-1 to A-5). Part V vehicles (Rev. Proc. 2025-16 passenger automobile limits times business use; $31,300 SUV section 179 cap; 50% or less business use on line 27 with ADS straight line), and the Form 6251 line 2l AMT depreciation adjustment. Line 22 goes to Schedule C line 13. Use whenever a business bought equipment or keeps depreciating assets from earlier years.
license: Apache-2.0
metadata:
  display_name: "Form 4562"
---
# Form 4562: depreciation and section 179 (equipment)

Beta. Not tax advice. All arithmetic in `calc/form_4562.py`; limits and the Pub. 946 percentage tables in `rules/2025/constants.json`.

## Order (per the 2025 instructions)
1. **Section 179 (Part I)**: line 1 $2,500,000, less cost over $4,000,000 (lines 2-5). Line 9 = the smaller of the elected cost and line 5; line 12 is also limited to business income (line 11: taxable income from businesses you actively run, including wages, before this deduction). The rest carries to 2026 (line 13). The elected amount reduces the asset's basis even when part of it carries over.
2. **Special depreciation allowance (Part II, line 14)** on what's left: 100% for property acquired after January 19, 2025; 40% for property acquired before January 20, 2025. You can elect out for a class, or elect 40% instead of 100% for 2025.
3. **MACRS (Part III)** on what's left: 3-, 5-, 7- and 10-year property 200% declining balance, 15- and 20-year 150%, switching to straight line. Half-year convention, unless more than 40% of the year's depreciable bases (after section 179, before the special allowance) were placed in service in October-December: then mid-quarter. Percentages from Pub. 946 Appendix A Tables A-1 (half-year) and A-2 to A-5 (quarters 1-4).
4. **Line 17**: assets placed in service before 2025, by class, year, convention and their MACRS basis.
5. **Vehicles (Part V, line 26)**: business use = business miles ÷ total miles (lines 30-36), more than 50% required. A passenger automobile (6,000 pounds or less) has its section 179, special allowance and depreciation together limited to the Rev. Proc. 2025-16 amount times business use: $20,200 with the special allowance, $12,200 without, then $19,600, $11,800 and $7,060. An SUV over 6,000 pounds isn't limited, but at most $31,300 of its cost can be expensed. Line 28 → line 21; line 29 → line 7. Earlier years' vehicles take the limit for their recovery year as given. Asks for the mileage log (line 24).
6. **Line 22** = 12 + 14 + 17 + 19 + 21 → Schedule C line 13.

Business use under 100% scales the cost. A vehicle placed in service in 2025 and used 50% or less for business goes on line 27: no section 179 or special allowance, ADS straight line over 5 years (Pub. 946 Table B-1) with the half-year or mid-quarter percentages of Tables A-8 to A-12, within the passenger automobile limit without the special allowance. Other property used 50% or less still refers out.

**Form 6251 line 2l:** earlier years' 3-, 5-, 7- and 10-year property placed in service 1999-2017 that wasn't special allowance property (or was elected out before 2016) is refigured at 150% declining balance (i6251 line 2l; percentages as in Pub. 946 Tables A-14 to A-18); `form_6251.line_2l` is regular less AMT depreciation. Property placed in service after 2017 has no adjustment.

## How it runs
`run({assets_2025: [...], prior_assets: [...], business_income_limit, section_179_carryover_from_2024, elect_out_special_allowance_classes, elect_40_percent}, 2025)`; asset fields in the docstring. Gives `schedule_c.13` and `carryforward.section_179_to_2026`. In the pipeline, a business's `depreciation` facts run this skill and fill Schedule C line 13; line 11 defaults to all Schedule C profit (before line 13) plus wages.

## Qualified production property (section 168(n))
A nonresidential building used in manufacturing, production or refining, placed in service after July 4, 2025 and before 2031, whose construction began after January 19, 2025: the production share of its cost (offices, sales, parking, research and engineering space don't count) goes on line 14 as a 100% special allowance, with a "QPP" statement. Asks: construction start, original use, used by the owner (not leased out), production share, and for 2025 the July 4 date. Facts on the asset: `qualified_production_property`, `construction_began_after_2025_01_19`, `original_use`, `used_by_taxpayer`, `production_share`, `placed_in_service_after_2025_07_04`, `elect_qpp` (false = elected out). The IRS hasn't issued the election guidance yet; recapture applies if production use stops within 10 years.

## Refers out
A vehicle from an earlier year whose business use fell to 50% or less (ADS recapture), listed property other than vehicles, AMT depreciation for property placed in service before 1999, depreciation of a vehicle's basis left after the recovery period, residential rental and nonresidential real property (mid-month), ADS, the 150% election, amortization (Part VI), the non-production part of a qualified production building, section 179 for real property.

## Files
`calc/form_4562.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
