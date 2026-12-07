---
name: form-4952
description: Investment interest expense deduction, tax year 2025 - Form 4952 lines 1-8. Limits interest on money borrowed to buy investments to net investment income, carries the rest to 2026, and handles the election to treat qualified dividends and net capital gain as investment income (line 4g), which the Schedule D Tax Worksheet then taxes at ordinary rates. Use whenever an itemizer paid margin interest or other interest on investment loans.
license: Apache-2.0
metadata:
  display_name: "Form 4952"
---
# Form 4952: investment interest expense

Beta. Not tax advice. All arithmetic in `calc/form_4952.py`; line list in `rules/2025/constants.json`.

## Who files
Itemizers with investment interest (margin interest, loans to buy investment property). Not needed when all three hold: investment income from interest and ordinary dividends (less qualified dividends) is more than the investment interest, there are no other deductible investment expenses, and there is no carryover from 2024.

## The lines
- Line 1 interest paid in 2025; line 2 carryover from 2024; line 3 = 1 + 2.
- Line 4a gross investment income; 4b qualified dividends; 4c = 4a − 4b.
- Line 4d net gain from investment property; 4e the smaller of 4d and net capital gain; 4f = 4d − 4e.
- Line 4g: the amount of 4b + 4e you elect to include. Choose `"none"`, `"needed"` (only the shortfall) or an amount. Elected amounts are taxed at ordinary rates.
- Line 4h = 4c + 4f + 4g; line 5 investment expenses (none for 2018-2025: miscellaneous itemized deductions aren't allowed); line 6 = 4h − 5.
- Line 7 carryover to 2026 = 3 − 6 (if more than 0); line 8 = the smaller of 3 and 6, to Schedule A line 9.

## How it runs
`run({investment_interest_paid, prior_carryover, investment_income, qualified_dividends, net_gain_investment_property, net_capital_gain_investment_property, election_4g}, 2025)`. Gives `schedule_a.investment_interest` (line 8), `carryforward_to_2026` (line 7) and `tax_computation.form_4952` {4g, 4e} for the Schedule D Tax Worksheet.

## Refers out
Interest on royalty or business property, and activities not at risk.

## Files
`calc/form_4952.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
