---
name: schedule-r
description: Credit for the elderly or the disabled (Schedule R, 2025) - picks the Part I box from ages, disability and filing status, figures lines 10-22 and the credit limit, and hands the credit to Schedule 3 line 6d. Use when the taxpayer or spouse was 65 or older (born before January 2, 1961) or under 65 and retired on permanent and total disability with taxable disability income.
license: Apache-2.0
metadata:
  display_name: "Schedule R"
---
# Schedule R: credit for the elderly or the disabled

Beta. Not tax advice. All arithmetic in `calc/schedule_r.py`; amounts in `rules/2025/constants.json`.

**Who qualifies.** 65 or older at the end of 2025 (born before January 2, 1961), or under 65, retired on permanent and total disability, with taxable disability income, and not yet at the employer's mandatory retirement age on January 1, 2025. Married filing separately only if you lived apart all year.

**Part I box** (one per return): 1 single/HOH/QSS 65+; 2 single/HOH/QSS disabled; 3 joint both 65+; 4 joint both under 65, one disabled; 5 joint both disabled; 6 joint one 65+, other disabled; 7 joint one 65+, other neither; 8 separate 65+; 9 separate disabled.

**Part III**
- Line 10: $5,000 (boxes 1, 2, 4, 7); $7,500 (3, 5, 6); $3,750 (8, 9).
- Line 11 (boxes 2, 4, 5, 6, 9): taxable disability income; box 6 is $5,000 plus the under-65 spouse's disability income. Line 12 = smaller of 10 and 11.
- Line 13: nontaxable social security (Form 1040 line 6a − 6b) plus other nontaxable pensions excluded outside the Internal Revenue Code (veterans' pensions; not military disability).
- Lines 14-17: AGI over $7,500 (boxes 1, 2), $10,000 (3-7) or $5,000 (8, 9), halved.
- Line 19 = 12 − (13c + 17); line 20 = 15%; line 21 = Form 1040 line 18 − Schedule 3 lines 1, 2 and 6l; line 22 = smaller → Schedule 3 line 6d.

**In practice for 2025:** a taxpayer who is 65 or older under the income limits gets the standard deduction, the extra deduction for age and the $6,000 senior deduction, so taxable income is almost always zero. The credit then is $0 unless they itemize. Under-65 disabled filers can get a small credit.

## Asks the person
Dates of birth; whether retired on permanent and total disability; taxable disability income; mandatory retirement age; whether a physician's statement (or VA Form 21-0172) is on file (kept, not filed); for separate filers, whether you lived apart all year.
