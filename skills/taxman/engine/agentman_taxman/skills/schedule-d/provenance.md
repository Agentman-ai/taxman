# Provenance: schedule-d, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1a-22, $3,000 / $1,500 loss limit | 2025 Schedule D (Form 1040) |
| Boxes A-L and routing to Schedule D lines | 2025 Form 8949 and its instructions |
| Totals-only exception for lines 1a and 8a | 2025 Instructions for Schedule D |
| Capital Loss Carryover Worksheet lines 1-13 | 2025 Instructions for Schedule D |
| Holding period more than 1 year; inherited property long term | 2025 Instructions for Schedule D; IRC 1222, 1223(9) |
| Codes B, D, E, L, M, N, O, T, W; Market Discount Worksheet; examples for B, E, L, N, O, T | 2025 Instructions for Form 8949, columns (f) and (g), irs.gov/pub/irs-prior/i8949--2025.pdf |
| Wash sales: 30 days before/after, matching in order bought, basis and holding period carried to replacement shares, IRA purchases | Publication 550 (2025), Wash Sales (examples: 250/1,050; 750 with 3,250/1,375; partial replacement; IRA) |
| Lines 4 and 11 from Form 6252 | 2025 Instructions for Schedule D, lines 4 and 11 |
| Capital gain distributions directly on line 7a | 2025 Instructions for Form 1040, line 7a |
| Net capital gain for the tax worksheet | 2025 Form 1040 instructions, Qualified Dividends and Capital Gain Tax Worksheet line 3 |
| Line 11 from Form 4797; line 19 by the Unrecaptured Section 1250 Gain Worksheet, lines 10-18 (lines 14-17 reduce it by a short-term loss and the long-term carryover) | 2025 Instructions for Schedule D, Line 19 and the worksheet, irs.gov/instructions/i1040sd |

Second reader needed on the carryover worksheet text (read via text extraction).

Pub. 550 (2025) example as a unit test: Bob and Shelly, a 7,000 capital loss and taxable income of 26,000: 3,000 deducted, 4,000 carried to 2026; with a 2,000 loss, 2,000 deducted.

Added 2026-12-05: 20 unit tests in all, including Form 8949 instructions Example 4 (code B) and the E, L, N, O, T examples, the Market Discount Worksheet, the four Pub. 550 wash sale examples, and the Form 6252 lines. Pipeline household `single-broker-adjustments-8949-codes` matches PolicyEngine-US on AGI and taxable income.
- **Form 6781 (2026-12-05):** 2025 Form 6781 lines 8, 9, 11a, 11b, 13a, 13b and their instructions (include on Schedule D line 4 or line 11).
