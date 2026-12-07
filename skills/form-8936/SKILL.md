---
name: form-8936
description: Clean vehicle credits (Form 8936 and Schedule A, 2025) - the new clean vehicle credit (the dealer report's amount, personal part on Schedule 3 line 6f) and the previously owned clean vehicle credit (30% of the price up to $4,000, line 6m), for vehicles acquired before October 1, 2025; MAGI limits for 2025 or 2024, the tax limit (unused credit is lost), and credits transferred to the dealer, repaid on Schedule 2 lines 1b and 1c when you don't qualify. Use whenever someone bought an electric or fuel cell vehicle in 2025.
license: Apache-2.0
metadata:
  display_name: "Form 8936"
---
# Form 8936: clean vehicle credits

Beta. Not tax advice. All arithmetic in `calc/form_8936.py`; amounts in `rules/2025/constants.json`.

## Who qualifies
- Acquired (written binding contract plus a payment, including a nominal down payment or trade-in) before October 1, 2025, and placed in service in 2025. After September 30, 2025: no credit.
- Modified AGI (Form 1040 line 11a plus excluded Puerto Rico, Form 2555 and Form 4563 income) at or below the limit in 2025 or in 2024, each year with that year's filing status:
  - New: $150,000 single or separate, $225,000 head of household, $300,000 joint or surviving spouse.
  - Previously owned: $75,000, $112,500, $150,000.
- New: not resold within 30 days; acquired for use, not resale. The credit is the tentative amount on the seller's report (Schedule A line 9); the business-use share (line 8) goes to Form 3800 Part III line 1y (form-3800), the rest to line 12.
- Previously owned: price $25,000 or less; model year at least 2 years before the year acquired; no previously owned credit in the prior 3 years; can't be claimed as a dependent. Credit = 30% of the price, up to $4,000 (line 17).

## Tax limit (unused credit is lost)
- Part IV (previously owned) first: line 17 = Form 1040 line 18 − Schedule 3 lines 1-4, 5b, 6d, 6l; line 18 → Schedule 3 line 6m.
- Part III (new): line 12 = line 18 − the same credits and line 6m; line 13 → Schedule 3 line 6f.
- Both come before the child tax credit (Credit Limit Worksheet A subtracts 6f and 6m), the adoption credit and Form 5695 Part I.

## Credit transferred to the dealer
- If you qualify, nothing more is claimed (the price was already reduced), but Form 8936 and Schedule A are still filed.
- If you don't qualify because of resale within 30 days or MAGI over the limit in both years, the transferred amount is repaid on Schedule 2 line 1b (new) or 1c (previously owned).

## How it runs
`run({filing_status, filing_status_2024, magi_2025, magi_2024, claimed_as_dependent, tax_line_18, schedule_3, vehicles: [...]}, 2025)`. In the pipeline: a first pass before Schedule 2 finds any repayment; the second pass runs after Schedule 3 lines 1-4, 5b and 6d and before the child tax credit.

## Refers out
The qualified commercial clean vehicle credit (Part V, Form 3800 line 1aa), K-1 clean vehicle credits, recapture, estates and trusts.

## Files
`calc/form_8936.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
