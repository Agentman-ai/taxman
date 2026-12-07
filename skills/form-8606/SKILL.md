---
name: form-8606
description: Nondeductible IRAs (Form 8606, 2025), one per person - basis from nondeductible traditional IRA contributions, the pro-rata taxable part of traditional IRA distributions and Roth conversions (backdoor Roth), and the taxable part of nonqualified Roth IRA distributions. Lines 15c, 18 and 25c to Form 1040 line 4b. Use whenever someone made a nondeductible IRA contribution, has IRA basis, converted to a Roth, or took a Roth IRA distribution that isn't qualified.
license: Apache-2.0
metadata:
  display_name: "Form 8606"
---
# Form 8606: nondeductible IRAs

Beta. Not tax advice. All arithmetic in `calc/form_8606.py`. Each spouse files their own.

## Part I: traditional IRA basis
- **Line 1** nondeductible contributions for 2025 (from ira-deduction); **line 2** basis from the last Form 8606 (line 14); **line 3** = 1 + 2. No distributions or conversions: line 14 = line 3, stop.
- **Line 4** contributions on line 1 made Jan 1-Apr 15, 2026; **line 5** = 3 − 4.
- **Line 6** value of all traditional, SEP and SIMPLE IRAs at Dec 31, 2025 plus outstanding rollovers; **line 7** distributions (not rollovers, conversions, QCDs, returned contributions); **line 8** net conversions; **line 9** = 6 + 7 + 8.
- **Line 10** = 5 ÷ 9, at most 1. The form says "at least 3 places"; the skill uses 5 so rounding never treats more than the basis as nontaxable (and caps lines 11 + 12 at line 5 in any case).
- **Line 11** = 8 × 10; **line 12** = 7 × 10; **line 13** = 11 + 12; **line 14** basis carried to 2026 = 3 − 13; **line 15c** = 7 − 12 → Form 1040 line 4b.

## When the IRA deduction depended on this year's distributions (Pub 590-B Worksheet 1-1)
If ira-deduction used Worksheet 1-1 and line 5 is at least worksheet line 8: skip lines 6-12; line 13 = worksheet line 8; line 14 = 3 − 13; line 15a = worksheet line 9 (line 11 with a conversion); line 17 = worksheet line 8 and line 18 = worksheet line 10. If line 5 is less than worksheet line 8, lines 6-15c are completed the usual way.

## Part II: conversions
**Line 16** = line 8; **line 17** = line 11; **line 18** = 16 − 17 → line 4b.

## Part III: Roth IRA distributions
**Line 19** nonqualified Roth distributions; **line 20** first-home expenses (lifetime $10,000 less prior use); **line 21** = 19 − 20; **line 22** basis in regular Roth contributions; **line 23** = 21 − 22 (0: stop); **line 24** basis in conversions (prior conversions + this year's line 16); **line 25c** = 23 − 24 → line 4b.

## Asks the person
Basis from the last Form 8606 (line 14); year-end value of all traditional, SEP and SIMPLE IRAs; for Roth distributions, total regular Roth contributions and conversions not yet withdrawn.

## Refers out
Qualified disaster distributions (Form 8915-F, line 15b/25b); repayments treated as rollovers; inherited IRAs with basis; Worksheet 1-1 with both a conversion and other distributions (Pub 590-B doesn't say how the nontaxable amount splits between lines 13 and 17).
