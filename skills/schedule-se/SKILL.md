---
name: schedule-se
description: Self-employment tax (Schedule SE, 2025). Figures net earnings from self-employment, social security tax up to the 2025 wage base after W-2 wages, Medicare tax, and the deductible half. Run once per person with self-employment income. Takes farm profit (Schedule F, with CRP payments on line 1b), Form 4137 and 8919 amounts on lines 8b and 8c, and the farm and nonfarm optional methods (Part II). Use whenever Schedule C, Schedule F or partnership self-employment earnings show a profit.
license: Apache-2.0
metadata:
  display_name: "Schedule SE"
---
# Schedule SE: self-employment tax

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/schedule_se.py`. Never compute these numbers yourself.

1. Net earnings = profit x 92.35%. Under $400 (before rounding) means no SE tax.
2. Social security part: 12.4% of the smaller of net earnings or ($176,100 minus W-2 social security wages, boxes 3 and 7).
3. Medicare part: 2.9% of net earnings.
4. SE tax goes to Schedule 2 line 4; half goes to Schedule 1 line 15.
5. Each spouse files their own Schedule SE with their own W-2 wages.
6. Line 6 (net earnings) goes to form-8959 Part II, which figures Additional Medicare Tax.
7. Line 1a: farm profit (schedule-f line 34). Line 1b: Conservation Reserve Program payments included on Schedule F line 4b, subtracted when the person also gets social security retirement or disability benefits.
8. Line 8b: unreported tips subject to social security tax (form-4137 line 10); line 8c: wages subject to social security tax (form-8919 line 10). Both use up the $176,100 wage base before self-employment earnings.
9. Part II optional methods (when elected), line 14 $7,240:
   - Farm: allowed if gross farm income (Schedule F line 9, K-1 box 14 code B) is $10,860 or less, or net farm profits (less line 1b) are under $7,840. Line 15 = two-thirds of gross farm income, up to $7,240; lines 1a and 1b are skipped. No limit on years.
   - Nonfarm: allowed if net nonfarm profits are under $7,840 and under 72.189% of gross nonfarm income (Schedule C line 7, K-1 box 14 code C), you had $400 or more of net earnings in 2 of the 3 prior years, and you've used it fewer than 5 times. Line 17 = two-thirds of gross nonfarm income, up to line 16 (line 14 less line 15); line 2 is skipped. Not allowed if line 17 would be less than your actual net nonfarm earnings.
   - Lines 15 + 17 go to line 4b. An election that fails a test is dropped with a note and the regular method is used.
10. Earned income for the EIC, child tax credit and child care credit is line 3 + line 4b − line 13 (EIC Worksheet B line 1e).

## Asks the person
When the optional method could help (small or negative self-employment income): do you want to elect it, how many earlier years used the nonfarm method, and did you have $400 or more of net earnings in 2 of 2022-2024?

## Refers out (not built)
Approved minister exemptions (Form 4361), Form 7206 with an optional method.

## Files
`rules/2025/constants.json` (final), `triggers.json`, `tests/`, `provenance.md`.
