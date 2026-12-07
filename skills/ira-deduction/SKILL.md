---
name: ira-deduction
description: Traditional IRA deduction (Schedule 1 line 20, 2025) with the workplace-plan phase-out (Pub 590-A Worksheets 1-1 and 1-2, and Pub 590-B Worksheet 1-1 when this year's distributions or conversions decide it) and the spousal IRA rule. Hands the nondeductible part to Form 8606 line 1 and any contribution over the limit to Form 5329. Use whenever anyone contributed to a traditional IRA for 2025, including a backdoor Roth.
license: Apache-2.0
metadata:
  display_name: "IRA Deduction"
---
# IRA deduction (Schedule 1 line 20)

Beta. Not tax advice. All arithmetic in `calc/ira_deduction.py`; amounts in `rules/2025/constants.json`.

Per person:
- **Limit** = smaller of $7,000 ($8,000 if 50 or older at the end of 2025) and taxable compensation. On a joint return the lower earner may use the other spouse's compensation less that spouse's traditional and Roth IRA contributions.
- **Compensation** = wages + Schedule SE net earnings − deductible SE tax (a business loss counts as 0, not against wages).
- **Not covered by a workplace plan** (W-2 box 13 unchecked) and spouse not covered: full deduction up to the limit.
- **Phase-out** (Worksheet 1-2): covered — single/HOH $79,000-$89,000, joint $126,000-$146,000; not covered but spouse covered (joint) $236,000-$246,000; married filing separately $0-$10,000 (separate filers who lived apart all year use the single range). Reduced amount = (top − MAGI) × 70% (80% if 50+), or 35% (40%) for joint filers who are covered, rounded up to $10, at least $200.
- **MAGI** (Worksheet 1-1) = AGI before the IRA deduction + student loan interest, foreign earned income and housing exclusions, foreign housing deduction, excludable savings bond interest and excluded adoption benefits.
- **Nondeductible** = contributions within the limit − deduction → form-8606 line 1. **Excess** = contributions over the limit → form-5329 line 15.
- The person may choose to deduct less (`deduct_less`); the rest becomes nondeductible.

- **This year's IRA distributions or conversions** (Pub 590-B Worksheet 1-1): MAGI is first checked with them at zero and fully taxable. If the deduction is the same both ways, it proceeds. If not, Worksheet 1-1 figures their taxable part treating all 2025 contributions as basis: (basis at end of 2024 + 2025 contributions) ÷ (year-end value + distributions and conversions), times distributions and conversions, is nontaxable. MAGI includes the rest. The worksheet lines go to form-8606.
- **Excess left from earlier years** (Pub 590-A Worksheet 1-5): an excess traditional contribution still in the IRA at the start of 2025 is deductible this year up to the maximum deduction less this year's contributions. It isn't nondeductible basis.

## Asks the person
Date of birth; whether W-2 box 13 "Retirement plan" is checked (each spouse); traditional and Roth IRA contributions for 2025 (including those made Jan 1-Apr 15, 2026). With a distribution or conversion and a phase-out that could apply: IRA basis at the end of 2024 and the year-end value of all traditional, SEP and SIMPLE IRAs. Any excess contribution from an earlier year still in the IRA (2024 Form 5329 line 16).

## Refers out
- Social security benefits with a phase-out that could apply (Pub 590-A Appendix B).
- Self-employed SEP/SIMPLE/qualified plan deductions (Schedule 1 line 16), which reduce compensation.
