---
name: form-6781
description: Section 1256 contracts and straddles (Form 6781, 2025) - futures, nonequity options and foreign currency contracts marked to market at year end and split 40% short-term and 60% long-term whatever the holding period (to Schedule D lines 4 and 11), the net section 1256 loss carryback election (box D), and straddle losses limited by unrecognized gain on offsetting positions. Use when a 1099-B shows box 11 aggregate profit or loss on regulated futures or index options.
license: Apache-2.0
metadata:
  display_name: "Form 6781"
---
# Form 6781: section 1256 contracts and straddles

Beta. Not tax advice. All arithmetic in `calc/form_6781.py`; rates in `rules/2025/constants.json`.

## Part I: section 1256 contracts marked to market
- Line 1: one row per account, from 1099-B box 11 (aggregate profit or loss on contracts). Line 2 totals the loss and gain columns; line 3 nets them.
- Line 4: 1099-B adjustments for straddles or hedges (attach a statement). Line 5 = 3 + 4.
- Line 6 (box D): a net section 1256 contracts loss you elect to carry back 3 years (Form 1045 or amended returns). Line 7 = 5 + 6.
- **Line 8** = 40% of line 7 → Schedule D line 4. **Line 9** = 60% → Schedule D line 11. Wash sale rules don't apply.

## Part II: straddles
- Line 10: each loss position; column (h) = the loss less unrecognized gain on offsetting positions held at year end. The rest is deferred to 2026. Lines 11a/11b → Schedule D lines 4/11.
- Line 12: gains; lines 13a/13b → Schedule D lines 4/11.
- Part III: unrecognized gains at year end, a memo entry.

## Refers out
Mixed straddle elections (boxes A, B, C), collectibles in Part II (28% Rate Gain Worksheet), dealers, partnerships and S corporations, and deferral into a qualified opportunity fund.

## Files
`calc/form_6781.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
