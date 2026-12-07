---
name: form-8880
description: Saver's credit (Form 8880, 2025) - credit of 50%, 20% or 10% of up to $2,000 per person of IRA, ABLE and workplace retirement contributions, reduced by distributions since 2023, for AGI up to $39,500 single ($59,250 head of household, $79,000 joint). Use when anyone on the return contributed to an IRA, 401(k), 403(b), 457(b), TSP or ABLE account.
license: Apache-2.0
metadata:
  display_name: "Form 8880"
---
# Form 8880: credit for qualified retirement savings contributions (saver's credit)

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/form_8880.py`.

1. **Who can't take it.** A person can't take the credit if they:
   - were born after January 1, 2008;
   - are claimed as a dependent on someone else's 2025 return; or
   - were a full-time student during part of 5 or more months of 2025.

   This is checked per person; on a joint return each spouse has a column.
2. **Contributions per person.**
   - Line 1: traditional and Roth IRA contributions, plus ABLE contributions by the beneficiary. Rollovers don't count.
   - Line 2: elective deferrals to a 401(k), 403(b), 457(b), TSP or similar plan (designated Roth included), voluntary employee contributions, and 501(c)(18)(D) contributions. These amounts may be shown in W-2 box 12.
3. **Distributions (line 4).** Distributions received after 2022 and before the due date of the 2025 return. On a joint return, both spouses' distributions go in both columns. The caller excludes:
   - rollovers and trustee-to-trustee transfers;
   - plan loans;
   - returned excess contributions;
   - 404(k) dividends;
   - military plan distributions;
   - in-plan Roth rollovers;
   - inherited IRAs;
   - IRA contributions returned by the due date.
4. **Credit.** Each person's amount is line 3 minus line 4, at most $2,000 (line 6). The total (line 7) is multiplied by the decimal from the table (0.5, 0.2, 0.1 or 0), using AGI and filing status.
5. **Tax limit.** The credit is limited to Form 1040 line 18 minus Schedule 3 lines 1-3, 6d and 6l (Credit Limit Worksheet). Line 12 goes to Schedule 3 line 4.

## Asks the person
- Each person's date of birth and whether they were a full-time student in 2025.
- IRA and ABLE contributions, and workplace plan deferrals (W-2 box 12).
- Retirement distributions taken since 2023, other than rollovers.

## Refers out
- AGI that must add back foreign or territory exclusions (line 8 footnote).
