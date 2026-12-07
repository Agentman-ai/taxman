---
name: form-8962
description: Premium tax credit (Form 8962, 2025) - reconciles Marketplace advance payments (APTC) from Form 1095-A against the credit allowed by household income, giving the net premium tax credit (Schedule 3 line 9) or the excess advance payment to repay, with the repayment limit (Schedule 2 line 1a). Use whenever anyone in the tax family had Marketplace (healthcare.gov or state exchange) coverage in 2025 or received a Form 1095-A.
license: Apache-2.0
metadata:
  display_name: "Form 8962"
---
# Form 8962: premium tax credit

Beta. Not tax advice. All arithmetic is in `calc/form_8962.py`; tables in `rules/2025/constants.json`.

## Part I: annual and monthly contribution
1. **Line 1**: tax family size (you, your spouse if filing jointly, and your dependents).
2. **Line 2a**: modified AGI = AGI + tax-exempt interest + the nontaxable part of Social Security (+ excluded foreign income). **Line 2b**: modified AGI of dependents required to file. **Line 3** = 2a + 2b (not below 0).
3. **Line 4**: the 2024 federal poverty line for the family size. 48 states and DC: $15,060 + $5,380 per additional person. Alaska: $18,810 + $6,730. Hawaii: $17,310 + $6,190.
4. **Line 5** = line 3 ÷ line 4 × 100, dropping digits after the decimal point; 401 if over 400.
5. **Line 7**: applicable figure from Table 2. It is 0.0000 at 150 or less and 0.0850 at 400 or more, rising in steps between (e.g. 200 → 0.0200, 300 → 0.0600, 350 → 0.0725). The skill computes the table by its bands; a unit test checks the result against all 250 printed rows.
6. **Line 8a** = line 3 × line 7, rounded to a whole dollar. **Line 8b** = 8a ÷ 12, rounded.

## Part II: credit and reconciliation
- **Line 10**: use the annual line 11 only with one policy covering all 12 months with the same premium and SLCSP every month; otherwise lines 12-23 by month.
- **Columns**: (a) enrollment premium, (b) SLCSP premium, (c) contribution (8a or 8b), (d) = b − c (not below 0), (e) = smaller of a or d, (f) APTC.
- **Unpaid premiums**: a month whose premium wasn't paid by the due date counts as 0.
- **Line 24** = credit allowed (0 if not an applicable taxpayer). **Line 25** = APTC.
- **Line 26** = net credit → Schedule 3 line 9.
- **Line 27** = excess APTC. **Line 28** = repayment limit (Table 5). **Line 29** = smaller of 27 or 28 → Schedule 2 line 1a.

| line 5 | single | any other status |
|---|---|---|
| under 200 | $375 | $750 |
| 200 to under 300 | $975 | $1,950 |
| 300 to under 400 | $1,625 | $3,250 |
| 400 or more | no limit | no limit |

## Not an applicable taxpayer (no credit; advance payments repaid up to line 28)
- Can be claimed as someone else's dependent.
- Married filing separately without the domestic abuse or spousal abandonment exception.
- Household income under 100% of the poverty line, unless the Marketplace estimated it would be at least 100% and APTC was paid (the skill asks).

## Refers out
- A policy shared with another tax family (Part IV) or the alternative calculation for year of marriage (Part V).
- Self-employed health insurance deduction for a Marketplace plan (Pub. 974 iterative calculation).
- Anyone eligible for job-based coverage, Medicaid, CHIP or Medicare during a covered month.
- Married filing separately with a policy that also covered the spouse's tax family (half-APTC rule).

## Asks the person
See `questions.json`.
