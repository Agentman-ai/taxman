---
name: form-8960
description: Net investment income tax (Form 8960, 2025) for individuals - 3.8% of the smaller of net investment income (interest, dividends, capital gains, rents and royalties, passive business and K-1 income from schedule-e) or modified AGI over $200,000 ($250,000 joint, $125,000 separate). Line 17 to Schedule 2 line 12. Use whenever AGI is over the threshold and there is any interest, dividends or capital gain.
license: Apache-2.0
metadata:
  display_name: "Form 8960"
---
# Form 8960: net investment income tax (individuals)

Beta. Not tax advice. All arithmetic is in `calc/form_8960.py`; amounts in `rules/2025/constants.json`.

## Part I: investment income
- **Line 1**: taxable interest (Form 1040 line 2b). Tax-exempt interest isn't included.
- **Line 2**: ordinary dividends (line 3b).
- **Line 3**: annuities. IRA, 401(k), 403(b), 457(b) and Roth distributions aren't investment income; 1099-R code D annuities are (referred out).
- **Line 4a**: Schedule 1 line 3 (Schedule C) and line 5 (schedule-e line 41); Schedule 1 line 6 (schedule-f line 34) is a business like Schedule C; Form 4835 and K-1 farm income refer out. **Line 4b**: removes a business you materially participate in (not trading), and nonpassive K-1 business income or loss from schedule-e. The skill asks if participation isn't known.
- **Line 5a**: Form 1040 line 7a + Schedule 1 line 4 (the line 7a capital loss is already limited to $3,000).
- **Line 7**: a child's interest and dividends included on this return by Form 8814 (Form 8814 line 12; the line 9 and 10 parts are already on lines 2 and 5a through the parent's Form 1040).
- **Line 8**: total.

## Part II: deductions
- **Line 9a**: investment interest actually deducted on Schedule A (from form-4952 line 8), given as `investment_interest_deducted`.
- **Line 9b**: state and local income tax allocable to investment income. The instructions allow any reasonable method. The skill takes the income-tax share of the SALT deduction actually taken on Schedule A, times (line 8 ÷ AGI). It's 0 with the standard deduction or the sales tax election.
- **Line 9c**: 0 (miscellaneous itemized deductions aren't allowed).
- **Line 12** = line 8 − line 11 (not below 0).

## Part III: tax
- **Line 13**: modified AGI = AGI plus the Line 13 MAGI Worksheet line 2: Form 2555 line 42 (the foreign earned income exclusion, not the housing exclusion) less the line 44 deductions allocable to it (section 1411(d)). The pipeline allocates line 44 by line 42 ÷ line 43.
- **Line 14**: threshold: $250,000 joint or qualifying surviving spouse, $125,000 separate, $200,000 single or head of household.
- **Line 16** = smaller of line 12 or line 15 (MAGI over the threshold). **Line 17** = 3.8% × line 16 → Schedule 2 line 12.

## Refers out
Farm rental income (Form 4835) and K-1 farm income; trading businesses and passive businesses; Form 4797 property of a nonpassive trade or business (line 5b); code D annuities; CFC/PFIC; estate or trust distributions; section 1411 NOL; nonresident aliens.

## Modeling choice
Line 9b uses the ratio method above. PolicyEngine-US doesn't subtract line 9b, so itemizers' NIIT is $5 to $136 lower here than there.
