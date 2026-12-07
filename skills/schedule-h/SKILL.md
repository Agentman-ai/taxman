---
name: schedule-h
description: Household employment taxes (Schedule H, 2025) for someone who pays a nanny, housekeeper, caregiver, babysitter or other household worker - social security and Medicare when one employee's cash wages reach $2,800, federal income tax withheld, Additional Medicare Tax withholding over $200,000, and FUTA when total cash wages reach $1,000 in any quarter of 2024 or 2025 (Section A at 0.6%, or Section B with late contributions and the California and Virgin Islands credit reductions). Line 26 to Schedule 2 line 9. Use whenever someone paid a person to work in or around their home.
license: Apache-2.0
metadata:
  display_name: "Schedule H"
---
# Schedule H: household employment taxes

Beta. Not tax advice. All arithmetic in `calc/schedule_h.py`; amounts in `rules/2025/constants.json`.

## Who counts
- A **household employee** is someone whose work you control: nannies, babysitters, housekeepers, cooks, drivers, caregivers, private nurses, yard workers. Full or part time, hired through an agency or not, paid by the hour or the job.
- **Not your employee:** a worker an agency supplies and controls, or a self-employed worker with their own business and tools.
- **Cash wages** are wages paid by check, money order or the like. Food, lodging, clothing and transit passes aren't cash wages; cash given instead of them is.

## Part I: social security, Medicare and income tax (line A)
- Applies when any one employee is paid **$2,800 or more** in cash in 2025. Then all of that employee's cash wages count, including the first $2,800.
- **Not counted:** your spouse, your child under 21, an employee under 18 at any time in 2025 (unless household work is their main occupation; a student's isn't), and your parent. A parent counts only when caring for your child who is under 18 or needs adult care, and you're divorced and not remarried, widowed, or married to a spouse who can't provide that care.
- **Line 1** = cash wages, at most $176,100 per employee. **Line 2** = 12.4%.
- **Line 3** = cash wages, no limit. **Line 4** = 2.9%.
- **Line 5** = each employee's cash wages over $200,000. **Line 6** = 0.9% (employee only, no employer share).
- **Line 7** = federal income tax withheld (only if the employee asked and you agreed, with Form W-4). Line B: withholding alone still means filing.
- **Line 8** = lines 2 + 4 + 6 + 7.
- Lines 2 and 4 are both halves (employee and employer). If you paid the employee's half instead of withholding it, it's extra income-tax wages on the W-2 but doesn't change Schedule H.

## Part II: FUTA (line C / line 9)
- Applies when total cash wages to household employees reach **$1,000 in any calendar quarter of 2024 or 2025**. Your spouse, child under 21 and parent don't count, here or in the FUTA wages; an under-18 student does.
- FUTA wages: the first $7,000 per employee.
- **Section A** when all three hold: unemployment contributions paid to only one state, that state isn't a credit reduction state (line 10); all 2025 state contributions paid by April 15, 2026 (line 11); every FUTA-taxable wage was also state-taxable (line 12). **Line 16** = 0.6% of line 15.
- **Section B** otherwise. Line 17 per state: (b) state taxable wages, (d) experience rate, (e) = b × 5.4%, (f) = b × d, (g) = e − f, (h) contributions paid by April 15, 2026. Line 19 = g + h totals. Line 21 = 6.0% and line 22 = 5.4% of FUTA wages. Line 23 = smaller of 19 and 22, after:
  - **Worksheet 1** (contributions paid after April 15, 2026): only 90% of them count.
  - **Worksheet 2** (credit reduction): 2025 rates are California 1.2% and the U.S. Virgin Islands 4.5% of FUTA wages in that state.
- **Line 24** = line 21 − line 23.

## Part III
- **Line 25** = line 8 (0 if only line C applied). **Line 26** = line 16 or 24 + line 25 → Schedule 2 line 9.

## Also tells the person
- Forms W-2 and W-3 ("Hshld. emp." box) are due to the SSA and the employee by February 2, 2026.
- Schedule H tax is paid with the return; more withholding or estimated payments avoid an underpayment penalty.
- An EIN is required; the SSN can't be used.

## Asks the person
For each worker: relationship to you, age (under 18?) and whether they're a student, 2025 cash wages by quarter, income tax withheld, and whether an agency controls the work. Whether any 2024 quarter reached $1,000. For each state: contributions, when they were paid, the experience rate. Whether you have an EIN.

## Refers out
Filing Schedule H by itself, without Form 1040 (Part IV).
