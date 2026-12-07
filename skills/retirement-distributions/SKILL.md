---
name: retirement-distributions
description: IRA, pension, annuity and Roth distributions from Form 1099-R (2025) to Form 1040 lines 4a-4c and 5a-5c. Handles fully taxable distributions, qualified and nonqualified Roth distributions, Roth conversions and backdoor Roths (with form-8606), direct and 60-day rollovers, qualified charitable distributions, early distributions (hands form-5329 the amounts subject to the 10% or 25% tax) and withholding. Use whenever the household has any Form 1099-R.
license: Apache-2.0
metadata:
  display_name: "Retirement Distributions"
---
# Retirement distributions (Form 1099-R)

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/retirement_distributions.py`. One row per 1099-R; each row has an owner (taxpayer or spouse).

1. IRA (box IRA/SEP/SIMPLE checked, or Roth codes Q/T/J, or code S) goes to line 4; everything else to line 5.
2. Fully taxable: total on line 4b or 5b, line 4a or 5a left blank.
3. Code Q (qualified Roth IRA) and H: taxable 0. Code T: taxable 0 if a Roth contribution was made for 2020 or earlier.
4. Rollovers: rolled amount is not taxable unless it went into a Roth; line 4c/5c box 1 is checked.
5. Qualified charitable distributions from an IRA at age 70 1/2 or older, up to $108,000: excluded; line 4c box 2.
6. Box 4 withholding goes to line 25b.
7. **Form 8606 routing.** Runs twice. First pass: traditional IRA distributions of an owner with basis (or nondeductible contributions this year), and every traditional-to-Roth conversion, go to form-8606 lines 7 and 8; nonqualified Roth distributions (code J, or T without a 2020-or-earlier Roth) go to line 19. Second pass: the taxable amounts form-8606 returns (lines 15c, 18, 25c) are split back across the owner's 1099-Rs in proportion, rounded so they add up.
8. **Early distributions.** Codes 1, S and J become form-5329 rows with the taxable amount. Code 1 at age 59 1/2 or older (date of birth and date given) gets exception 12. The person's stated exception (number and amount) passes through.

## Asks the person
For a direct rollover (code G) with taxable amount shown: how much was rolled over and whether into a Roth. For code T: first Roth contribution year. For a charitable distribution: date of birth and date. For code 1: whether an exception applies (Form 5329 exception number and amount).

## Refers out (not built)
The Simplified Method when the payer did not figure the taxable amount; the part of an early Roth distribution that comes from conversions in the last 5 years (Form 5329 line 1 recapture); and codes 5, 8, P, D, E, K, N, R, U, W, A, B, M, Y.
