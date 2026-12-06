# Provenance: form-8995-a, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 2-40: 20%, 50%, 25%, 2.5%, line 10 larger of 5 or 9, line 11 smaller of 3 or 10, line 13, Part III lines 17-26 ($50,000 / $100,000 range on line 23), Part IV lines 27-40; threshold $197,300 / $394,600 | 2025 Form 8995-A, irs.gov/pub/irs-pdf/f8995a.pdf |
| SSTB: in the phase-in range an applicable percentage is treated as qualified; above $247,300 ($494,600 joint) no deduction; at or below the threshold a qualified business. Losses apportioned to businesses with QBI in proportion to their QBI (Schedule C) | 2025 Instructions for Form 8995-A, irs.gov/instructions/i8995a |
| Applicable percentage = 100% − (taxable income over the threshold ÷ phase-in range), applied to QBI, W-2 wages and UBIA | IRC 199A(d)(3)(B) |

Read through text extractions on 2026-12-05. Schedule A (Form 8995-A) itself didn't fetch, so its line numbers aren't recorded; the skill applies the statute's applicable percentage. Design choice: the W-2 wages and UBIA of a business with a loss aren't carried to the businesses that absorb it.

Checked: 6 unit tests worked by hand (for example 100,000 of QBI with 30,000 of wages above the range: 15,000; 50% through the range with no wages: 10,000). Two pipeline households match PolicyEngine-US: the wage limit (20,000 exact) and a consultant in the phase-in range (QBI deduction 14,071.70, PolicyEngine 14,072.48: it doesn't round to cents), which independently checks the applicable percentage.
