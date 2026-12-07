---
name: education-adjustments
description: Educator expenses (Schedule 1 line 11) and the student loan interest deduction (Schedule 1 line 21, 2025 worksheet with the $85,000-$100,000 / $170,000-$200,000 phase-out). Use when either spouse is a K-12 educator with classroom expenses, or anyone paid interest on a qualified student loan (Form 1098-E).
license: Apache-2.0
metadata:
  display_name: "Education Adjustments"
---
# Education adjustments: Schedule 1 lines 11 and 21

Beta. Not tax advice. All arithmetic in `calc/education_adjustments.py`; amounts in `rules/2025/constants.json`.

## Line 11: educator expenses
Up to $300 per eligible educator ($600 on a joint return if both are, but no more than $300 each). Eligible: kindergarten through grade 12 teacher, instructor, counselor, principal or aide who worked at least 900 hours in a school during a school year. Qualified: professional development courses and books, supplies, equipment (including computer equipment, software and services) and classroom materials, reduced by nontaxable savings bond interest, 529 and Coverdell amounts, and reimbursements not in W-2 box 1.

## Line 21: student loan interest (worksheet)
1. Interest paid in 2025 (1098-E), at most $2,500.
2. Form 1040 line 9 − Schedule 1 lines 11-20, 23 and 25 (line 4 of the worksheet).
3. Over $85,000 ($170,000 joint): (excess) ÷ $15,000 ($30,000 joint), at least 3 places, at most 1.000.
4. Deduction = line 1 − line 1 × ratio.

Not allowed: married filing separately, or anyone who can be claimed as a dependent. Runs after the IRA deduction (worksheet line 3 includes Schedule 1 line 20) and after social security (the SS worksheet leaves line 21 out); educator expenses run before both.

## Asks the person
Each spouse: K-12 educator with 900+ hours? expenses? Student loan interest paid (1098-E box 1) on a loan for you, your spouse or a dependent.

## Refers out
Form 2555, 4563 or Puerto Rico exclusions (MAGI comes from Pub. 970).
