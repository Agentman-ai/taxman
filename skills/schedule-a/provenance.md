# Where each rule came from

For reviewers. Nothing reads this file while preparing a return.
Retrieved 2026-11-27. Documents were read through a text extraction of each PDF, not by eye; a second reader should check each number against the PDF.

## Tax year 2025 (final)

| Part | Rule | Source |
|---|---|---|
| All | Line numbers 1 to 18 and labels | 2025 Schedule A (Form 1040), created 11/20/25, irs.gov/pub/irs-pdf/f1040sa.pdf |
| Medical | 7.5% of income floor | Same form, line 3 |
| Medical | 21 cents a mile | 2025 Instructions for Schedule A |
| Taxes | $40,000 cap; $500,000 income level ($250,000 married filing separately) | Same form, line 5e |
| Taxes | Worksheet: small-amount shortcut, 30% reduction, $10,000 floor, halving for married filing separately, income add-backs | State and Local Tax Deduction Worksheet, 2025 Instructions for Schedule A |
| Interest | Loan limit $750,000 ($375,000); mortgage insurance line reserved | 2025 Instructions for Schedule A, line 8; form line 8d |
| Interest | Table 1, lines 1-16: qualified loan limit ($1,000,000 / $500,000 for grandfathered and pre-December 16, 2017 debt; $750,000 / $375,000 after), line 14 to three places, deductible interest line 15; average balance = interest paid ÷ interest rate | Pub. 936 (2025), Table 1 and Average Mortgage Balance (retrieved 2026-12-05) |
| Charity | No floor; receipts at $250; noncash schedule over $500; 14 cents a mile | Form lines 11 to 14; 2025 instructions |
| Other | Gambling losses up to winnings | 2025 Instructions for Schedule A, line 16 |
| Interest | Points: the tests to deduct in the year paid, funds provided and seller-paid points, spreading over the loan (points ÷ months × payments), refinancing (improvement share now, the rest spread), payoff, second homes, points on a limited loan × line 14; Table 1 line 12 including debt not used for the home, line 16 allocation (up to line 13 × the activity's share of line 12), Table 2, mixed-use monthly balances (payments to home equity, then grandfathered, then acquisition) | Pub. 936 (2025), Points, Table 1 lines 13 and 16, Table 2, Mixed-use mortgages (retrieved 2026-12-05) |
| Charity | Noncash gifts over $500 take their value from form-8283 (form_8283_completed) | Instructions for Form 8283 (Rev. 12/2025) |
| Charity | Percentage limits (60% cash, 50%, 30% capital gain and other-organization gifts, 20%), the election to deduct capital gain property at basis under the 50% limit, five-year carryovers used oldest first after this year's gifts; lines 11, 12 and 13 | Pub. 526 (2025), Worksheet 2 lines 4-41 and 52, and its examples (retrieved 2026-12-05) |
| Interest | Investment interest on line 9 from form-4952 line 8 (form_4952_completed) | 2025 Form 4952 line 8 |
| Casualty | Line 15 from Form 4684 line 18; line 16 net qualified disaster loss from Form 4684 line 15 | 2025 Form 4684 Section A |

Checked (2026-12-05): 31 unit tests, six of them Pub. 526's own charity-limit examples (17,000 allowed with 13,000 of capital gain property and 5,000 carried; 25,000 with the 50% election; Example 1 9,500 + 1,000; Example 2 lines 11 = 7,000, 13 = 5,000, 14 = 12,000, 2,000 carried) and a five-year ordering test. Pub. 936's own figures: points 60 then 240 (4,800 over 240 months), refinance 67 and 550, payoff 800, funds-provided 750 and seller-paid 1,750, mixed-use averages 150,000 and 179,750, line 16 business allocation 15,000 (of 16,500 allocable), and the average balance example (2,500 of interest at 9% = 27,778). Pub. 936 gives no filled-in Table 1, so the Table 1 tests are worked by hand from its lines.

## Tax year 2026 (draft)

| Part | Rule | Source | Status |
|---|---|---|---|
| All | Line numbers 1 to 19 and labels | 2026 draft Schedule A, created 5/12/26, irs.gov/pub/irs-dft/f1040sa--dft.pdf | Draft form |
| Taxes | $40,400 cap; $505,000 level ($20,200 and $252,500) | Draft line 5e | Draft form |
| Taxes | Worksheet steps | Carried from the 2025 worksheet | 2026 worksheet not published |
| Interest | Mortgage insurance line 8d | Draft form | Draft form |
| Interest | Premium phase-out | IRC 163(h)(3)(E)(ii), restored by P.L. 119-21 sec. 70108, read through a secondary summary | Confirm against statute |
| Charity | 0.5% floor | IRC 170(b)(1)(I), added by P.L. 119-21 sec. 70425 | Statute; IRS worksheet not published |
| Total | $384,350 screen | Draft line 18 | Draft form |
| Total | 2/37 reduction, applied after all other limits | IRC 68(a) and (b), as amended by P.L. 119-21 sec. 70111 | Statute; IRS worksheet not published |
| Total | Top-rate start by filing status | Rev. Proc. 2025-32, read through summaries | Confirm against the text |

## Open points

1. Married filing separately, state and local taxes. The worksheet halves the limit at the last step (15 cents per dollar over the level). A direct reading of the statute could give 30 cents with a $5,000 floor. The code follows the IRS worksheet for both years.
2. The 2026 Charitable Contribution Limitation Worksheet and Itemized Deductions Worksheet are not published. The code implements the statute for the simple case and refers the rest out.
3. Gambling losses changed for 2026. Not built for that year.
4. Medical mileage rate for 2026 not confirmed.
5. For 2025, Pub. 526 Worksheet 2 replaces the old 20% of income guard; qualified conservation contributions still refer out. The 2026 charity rules (0.5% floor) keep the simple-case guard until the 2026 worksheet is published.
6. Table 1 for 2026 uses the 2025 Pub. 936 lines; the 2026 edition isn't published.
7. Points over the limit: Pub. 936 says to multiply deductible points by line 14; the skill does this for points on any of the household's loans when Table 1 limits the interest (Pub. 936 doesn't split line 14 by loan).
