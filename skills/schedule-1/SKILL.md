---
name: schedule-1
description: Additional income and adjustments (Schedule 1, 2025). Adds business income, unemployment, the deductible half of SE tax, SEP and solo 401(k) contributions for yourself (line 16), SE health insurance, the early withdrawal penalty, Form 4797 ordinary gains and losses, rental, royalty, partnership, S corporation and trust income (schedule-e line 41), the IRA deduction, the HSA deduction and taxable HSA distributions, taxable scholarships (line 8r), a child's interest and dividends elected on Form 8814 (line 8z), farm income (line 6), the Form 2555 exclusion (line 8d) and housing deduction (line 24j), educator expenses and student loan interest handed over by other skills, and refers out lines not built. Use whenever any Schedule 1 line applies.
license: Apache-2.0
metadata:
  display_name: "Schedule 1"
---
# Schedule 1: additional income and adjustments

Beta. Not tax advice. Adds only; holds no limits. `calc/schedule_1.py`.

Built lines: 8b (gambling winnings: Form W-2G box 1 from `w2gs`, plus `gambling_winnings`; box 4 withholding goes to Form 1040 line 25c), 3 (business income, from schedule-c), 4 (form-4797 line 18b), 5 (schedule-e line 41), 7 (unemployment, 1099-G box 1), 8f (taxable HSA distributions, form-8889 lines 16 and 20), 8r (taxable scholarship and fellowship grants not on a W-2: the part used for room and board or other non-qualified costs, or that the student chooses to include so it counts for an education credit; line 9 = 8f + 8r + 8z), 8z (Form 8814: a child's interest and dividends included by the parent, form-8814 line 12, one entry per child), 11 (educator expenses) and 21 (student loan interest) from education-adjustments, 13 (HSA deduction, form-8889 line 13), 15 (deductible SE tax, from schedule-se), 16 (SEP and solo 401(k) for yourself, from self-employed-retirement), 17 (SE health insurance, from form-7206), 18 (early withdrawal penalty, 1099-INT box 2), 20 (IRA deduction, from ira-deduction). Line 10 goes to Form 1040 line 8; line 26 to line 10.

Also built: line 6 (farm income or loss, schedule-f line 34), line 8d (foreign earned income and housing exclusion, Form 2555 line 45, entered in parentheses so it reduces line 9), line 24j (housing deduction, Form 2555 line 50; line 25 = 24j).

Not built (refers out): state refunds, alimony, other income 8a-8z except 8d, 8f, 8r and the Form 8814 part of 8z, SIMPLE and defined benefit plans (SEP and solo 401(k) on line 16 come from self-employed-retirement), and the other adjustments. Line list in `rules/2025/lines.json`.
