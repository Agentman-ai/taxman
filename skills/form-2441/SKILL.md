---
name: form-2441
description: Child and dependent care credit and employer dependent care benefits (Form 2441, 2025) - up to $3,000 of expenses for one qualifying person or $6,000 for two, limited by each spouse's earned income, at 35% down to 20% by AGI; benefits exclusion up to $5,000. Nonrefundable. Use when the household paid for care so they could work.
license: Apache-2.0
metadata:
  display_name: "Form 2441"
---
# Form 2441: child and dependent care

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/form_2441.py`.

1. Expenses up to $3,000 (one qualifying person) or $6,000 (two or more), less excluded employer benefits.
2. Limited to the lower earner's earned income; a spouse who was a full-time student or disabled is treated as earning $250 a month ($500 for two or more people).
3. Rate 35% at AGI $15,000 or less, falling 1 point per $2,000 to 20% above $43,000.
4. Limited to tax less the foreign tax credit. Goes to Schedule 3 line 2.
5. Employer benefits (W-2 box 10): excluded up to $5,000 ($2,500 separate); any excess is taxable on 1040 line 1e.

## Asks the person
Each provider's name, address and taxpayer ID; amount paid; months a spouse was a student or disabled.

## Refers out (not built)
2024 expenses paid in 2025.
