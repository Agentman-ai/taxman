---
name: form-8889
description: Health savings accounts (Form 8889, 2025), one per person with an HSA - the contribution limit ($4,300 self-only, $8,550 family, +$1,000 at 55+) prorated by eligible months with the last-month rule, the family split between spouses, employer contributions (W-2 box 12 code W), the deduction to Schedule 1 line 13, taxable distributions to Schedule 1 line 8f and the 20% tax to Schedule 2 line 17c. Hands excess contributions to form-5329 Part VII. Use whenever anyone had an HSA, HDHP coverage with HSA contributions, or a Form 1099-SA.
license: Apache-2.0
metadata:
  display_name: "Form 8889"
---
# Form 8889: health savings accounts

Beta. Not tax advice. All arithmetic in `calc/form_8889.py`; amounts in `rules/2025/constants.json`. Each spouse with an HSA files their own; the line 13 amounts add on Schedule 1 line 13.

## Part I: contributions and deduction
- **Line 3** = (limit × eligible months) ÷ 12. Limit $4,300 self-only or $8,550 family; unmarried or self-only filers 55 or older by the end of 2025 add $1,000 here. A month counts if you were an eligible individual on the 1st and not on Medicare; eligible on December 1 = all 12 months (last-month rule).
- **Line 6:** married, family coverage, both spouses eligible: line 5 split equally unless you agree otherwise (`family_share`). Either spouse's family coverage makes both family.
- **Line 7:** married and 55 or older: $1,000 × eligible months ÷ 12 (each spouse's own, not split).
- **Lines 9-12:** employer and cafeteria-plan contributions (W-2 box 12 code W) and qualified HSA funding distributions use up the limit first.
- **Line 13** = smaller of line 2 (your own contributions) and line 12 → Schedule 1 line 13. Line 2 − line 13 is an excess contribution → form-5329 Part VII (6%), unless withdrawn with earnings by the due date.

## Part II: distributions
**Line 14c** = 1099-SA box 1 − rollovers and excess withdrawn; **line 15** qualified medical expenses (not also claimed on Schedule A); **line 16** taxable → Schedule 1 line 8f; **line 17b** 20% of line 16 → Schedule 2 line 17c, except after the account holder turns 65, becomes disabled or dies (line 17a).

## Asks the person
Self-only or family coverage; months eligible and any Medicare months; date of birth; own contributions; W-2 box 12 code W; 1099-SA amounts and medical expenses paid from the HSA; if 65 during 2025, how much was taken after the birthday; year-end HSA value if there's an excess.

## Refers out
Part III (losing HDHP coverage in the testing period after the last-month rule or a funding distribution); Archer MSA (Form 8853); employer contributions above the limit.
