# Provenance: form-4562, tax year 2025 (final)
| Rule | Source |
|---|---|
| Section 179: line 1 $2,500,000, line 3 $4,000,000, line 11 business income limit (wages included; a passive investor doesn't actively conduct a business), line 13 carryover | 2025 Instructions for Form 4562, Part I, irs.gov/instructions/i4562 |
| Special allowance: 100% acquired after Jan. 19, 2025 (may elect 40%); 40% acquired after Sept. 27, 2017 and before Jan. 20, 2025; election out by class | 2025 Instructions for Form 4562, line 14 |
| Section 179 figured before the special allowance | 2025 Instructions for Form 4562, Part I caution |
| Conventions: half-year; mid-quarter when more than 40% of bases are placed in service in the last 3 months, tested before the special allowance; methods by class | 2025 Instructions for Form 4562, Part III |
| MACRS percentages: Table A-1 and Tables A-2 to A-5 | Pub. 946 (2025) Appendix A, irs.gov/pub/irs-pdf/p946.pdf |
| Line 22 to Schedule C line 13 | 2025 Instructions for Schedule C, line 13 |
| Passenger automobile limits: $20,200 / $12,200 first year, $19,600, $11,800, $7,060 | Rev. Proc. 2025-16, Tables 1 and 2, irs.gov/pub/irs-drop/rp-25-16.pdf |
| Passenger automobile = 6,000 pounds or less; limit covers depreciation, section 179 and the special allowance and is multiplied by business use (the $7,320 example); line 26 for over 50% use, line 27 (ADS, no section 179 or special allowance) for 50% or less; $31,300 SUV section 179 cap; business use = business miles ÷ total miles | 2025 Instructions for Form 4562, Part V and Part I |

Read through text extractions on 2026-12-05. The tables were read from the Pub. 946 PDF (the HTML page shows them as images). Every column was then checked against the method (200% or 150% declining balance switching to straight line, with the table's convention) and sums to 100.00; the only differences are where Pub. 946 rounds each year and carries the rounding (for example Table A-3 7-year year 8, 3.34). The tables as printed are used.

Design choices: section 179 allowed this year is spread over the elected assets in proportion; the depreciable basis used in the mid-quarter test is the basis after section 179 (Regs. 1.168(d)-1(b)(4)); dollar amounts are rounded per asset.

Checked: 8 unit tests worked by hand (for example 10,000 of 7-year equipment acquired before Jan. 20: 4,000 allowance + 6,000 × 14.29% = 857; 30,000 elected with 20,000 of business income: 20,000 allowed, 10,000 carried; mid-quarter 2,000 × 35% + 8,000 × 5% = 1,100). One pipeline household (`single-sole-proprietor-equipment-4562`): 43,069 of depreciation on Schedule C line 13; PolicyEngine-US takes the net profit as an input, so it checks AGI, SE tax and QBI wiring (all within $1).

Updated 2026-12-05: Part V vehicles built. 12 unit tests (4 new: the instructions' 60% example, 7,320 limit; the special allowance at 12,120; a 7,000-pound SUV, 31,300 + 48,700; a prior-year car capped at its given limit). One new pipeline household (`single-sole-proprietor-car-4562-part-v`, 12,120 on line 28) matches PolicyEngine-US on AGI, SE tax and QBI within $1 (wiring; PolicyEngine takes the profit as an input).
- **ADS and AMT (2026-12-06):** Pub. 946 (2025) chapter 5, What Is the Business-Use Requirement? (50% or less: no section 179 or special allowance; straight line over the ADS recovery period each year); Table B-1 asset classes 00.22 and 00.241 (ADS 5 years); Tables A-8 to A-12 (5-year straight line: 10/20/20/20/20/10 and mid-quarter 17.5, 12.5, 7.5, 2.5 first year). Instructions for Form 6251 (2025) line 2l (which property is refigured; 150% declining balance after 1998; special allowance property and election out after 2015); the 150% percentages are computed and match Pub. 946 Table A-14 as printed for 3, 5, 7 and 10 years (e.g. 7-year 10.71, 19.13, 15.03, 12.25 x4, 6.13). 2 more unit tests; households single-sole-proprietor-car-ads-40-percent-4562 and single-farm-equipment-2016-amt-depreciation-2l.

Qualified production property (section 168(n)): Instructions for Form 4562 (draft), What's New and Qualified production property; IRC 168(n)(2) for the production-activity portion. Checked by tests/test_form_4562.py QPP (full building, 75% production share, questions and the 2025 date).
