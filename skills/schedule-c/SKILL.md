---
name: schedule-c
description: Profit or loss from a sole proprietorship or single-member business (Schedule C, 2025). Totals income, cost of goods sold and expenses by line, applies the 2025 business mileage rate and the 50% meals limit, and gives net profit to Schedule 1, Schedule SE, Form 7206 and Form 8995. Use for any freelance, 1099-NEC, side business or self-employed income.
license: Apache-2.0
metadata:
  display_name: "Schedule C"
---
# Schedule C: business profit or loss

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

Run once per business. All arithmetic is in `calc/schedule_c.py`, `run(facts, tax_year)`. Never compute these numbers yourself.

1. Income: gross receipts less returns (line 3), less cost of goods sold from Part III (line 4), plus other income (line 6) = gross income (line 7).
2. Expenses by Schedule C line (8 to 27b). Business miles use the 2025 rate (70 cents). Meals are entered at full cost; 50% goes on line 24b.
3. Business use of home (line 30): give the business's `home` facts; `form-8829` takes line 29 and works out line 30 (Form 8829 or the simplified method), then run again with `line_30_from_form_8829`.
4. Net profit (line 31) goes to Schedule 1 line 3, Schedule SE line 2, Form 7206 line 4 and Form 8995 line 1.

## Asks the person
Whether they materially participated; whether all money in the business is at risk (only when there is a loss; if not, form-6198 figures the line 31 loss and gives it back as `line_31_from_form_6198`); whether mileage is backed by a written log.

## Refers out (not built)
Depreciation and section 179 (line 13) unless form-4562 filled it (`form_4562_completed`), depletion, the energy efficient buildings deduction, passive activities, statutory employees, very large losses.

## Files
`rules/2025/constants.json` (final), `triggers.json`, `questions.json`, `tests/`, `provenance.md`.
