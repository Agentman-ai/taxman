---
name: schedule-8812
description: Child tax credit, credit for other dependents and additional child tax credit (Schedule 8812, 2025) - $2,200 per child under 17, $500 per other dependent, phase-out above $200,000 ($400,000 joint), limited by tax, and the refundable $1,700 per child from earned income above $2,500. Use whenever the household has a dependent.
license: Apache-2.0
metadata:
  display_name: "Schedule 8812"
---
# Schedule 8812: child tax credit

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/schedule_8812.py`. Children and other dependents are counted by the dependents skill.

1. $2,200 per qualifying child under 17 plus $500 per other dependent.
2. Less $50 for each $1,000 (or part) of income over $200,000 ($400,000 joint).
3. Limited to tax (1040 line 18) less the child care and other Schedule 3 credits (Credit Limit Worksheet A). Goes to line 19.
4. Refundable part (line 28): up to $1,700 per child, limited to 15% of earned income over $2,500; with three or more children, Social Security and Medicare withheld may give more.

## Refers out (not built)
Credit Limit Worksheet B (mortgage interest, adoption, residential clean energy or DC homebuyer credits), the foreign earned income exclusion, Puerto Rico residents.
