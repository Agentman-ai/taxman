---
name: form-6198
description: At-risk limitations (Form 6198, Rev. November 2025), tax year 2025 - limits a loss from a business, K-1 activity or rental to the amount you have at risk (cash and property put in, and debt you're personally liable for), using the simplified (Part II) or detailed (Part III) computation, splits the allowed loss across the loss items, and carries the rest to 2026. Use whenever an activity has a loss and some of the investment isn't at risk (nonrecourse loans, guarantees, stop-loss arrangements).
license: Apache-2.0
metadata:
  display_name: "Form 6198"
---
# Form 6198: at-risk limitations

Beta. Not tax advice. All arithmetic in `calc/form_6198.py`; line list in `rules/2025/constants.json`.

## The lines (one form per activity)
- **Part I:** line 1 ordinary income or loss, 2a-2c gains or losses on dispositions, 3 other income, 4 other deductions and losses; line 5 = 1 + 2 + 3 − 4. Last year's disallowed losses are added to this year's items.
- **Part II (simplified):** line 6 adjusted basis at the start of the year (not below 0) + 7 increases − 9 decreases = 10a; 10b = 10a if positive.
- **Part III (detailed):** at the effective date (lines 11-15) or last year's line 19b (15b), + 16 increases − 18 decreases = 19a; 19b = 19a if positive.
- **Part IV:** line 20 = the larger of 10b and 19b; line 21 = the smaller of the line 5 loss and line 20.
- When line 21 is less than the loss, each loss item is allowed in proportion to its share of the line 5 loss; the rest carries to 2026.

## How it runs
`run({"activity", "items": {"1", "2a", "2b", "2c", "3", "4"}, "prior_disallowed", "simplified": {"6", "7", "9"}, "detailed": {...}}, 2025)`. Gives `deductible_loss` (line 21), `allowed_by_item` and `carryover_to_2026`. In the pipeline: a Schedule C with `all_investment_at_risk: false` and `at_risk` facts gives its line 21 back to schedule-c as `line_31_from_form_6198` (Schedule 1 line 3 and Schedule SE line 2 take that loss); a K-1 with `at_risk` facts puts box 1 on line 1, rental income on line 3, and section 179 and rental losses (boxes 2 and 3) on line 4 (`item_4_parts`, i6198 lines 1, 3 and 4), after Form 7203; the allowed amounts then go to Schedule E and Form 8582 (the at-risk limit comes before the passive limit).

## Refers out
Recapture when the amount at risk falls below zero (Pub. 925); passive losses still go through Form 8582 afterwards.

## Files
`calc/form_6198.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
