# Provenance: form-6198, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1-21 and their arithmetic; line 15b from last year's line 19b | Form 6198 (Rev. November 2025), irs.gov/pub/irs-pdf/f6198.pdf |
| Who files; each loss item allowed in proportion to its share of the line 5 loss; disallowed loss carried to next year; Part II simplified vs Part III detailed; amount at risk below zero may mean recapture (Pub. 925) | Instructions for Form 6198 (11/2025), irs.gov/instructions/i6198 |
| Schedule C: with some investment not at risk (line 32b), Form 6198 figures the loss to enter on line 31, which goes to Schedule 1 line 3 and Schedule SE line 2 | 2025 Instructions for Schedule C, lines 31 and 32, irs.gov/pub/irs-prior/i1040sc--2025.pdf |

Read through text extractions on 2026-12-05. Design choice: last year's disallowed losses are added to the matching item before line 5.

Checked: 5 unit tests worked by hand (for example a 9,000 ordinary and 3,000 section 1231 loss with 6,000 at risk: 4,500 and 1,500 allowed, the same carried). One pipeline household (`single-sole-proprietor-loss-at-risk-6198`): a 20,000 Schedule C loss with 8,000 at risk; 8,000 deducted. PolicyEngine-US takes the self-employment income as an input, so it checks the wiring (AGI exact).
- **K-1 rental losses (2026-12-06):** Instructions for Form 6198 (Rev. November 2025), lines 1 (Schedule K-1 box 1 only), 3 (other income and gains) and 4 (other deductions and losses not on lines 1-2c). Line 4's allowed amount is split among its parts by size, as line 21's is among the items. One unit test; household single-lp-rental-loss-at-risk-6198 (8,000 allowed by Form 6198, then 5,000 by Form 8582), worked by hand.
