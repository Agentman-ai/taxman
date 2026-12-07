---
name: form-8862
description: Form 8862 (Rev. December 2025) - claiming the earned income credit, child tax credit / additional child tax credit / credit for other dependents, or American opportunity credit again after the IRS reduced or disallowed it for a reason other than a math or clerical error. Decides whether the form is needed, applies 2-year and 10-year bans, and fills its yes/no questions. Use whenever an IRS notice disallowed one of those credits in an earlier year.
license: Apache-2.0
metadata:
  display_name: "Form 8862"
---
# Form 8862: information to claim certain credits after disallowance

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All logic is in `calc/form_8862.py`. This skill doesn't compute any credit; it tells the credit skills (earned-income-credit, schedule-8812, form-8863) whether they may claim it and for whom.

1. **Is the form needed?** For each earlier disallowance, the form is needed only if the credit was reduced or disallowed for a reason other than a math or clerical error. It isn't needed if:
   - the credit was allowed in a later year after a Form 8862 was filed; or
   - you now claim the EIC without a qualifying child, and the only earlier problem was that a child wasn't your qualifying child.
2. **Bans.** A ban runs for 2 years after the most recent tax year with a final finding of reckless or intentional disregard, or 10 years after one of fraud. During a ban the credit is $0. Contesting the ban needs a mailed paper return with Form 8862, because e-filed returns claiming the credit are rejected; the skill refers that out.
3. **Part I.** Line 1 is the tax year; line 2 marks each credit claimed.
4. **Part II (EIC).**
   - Line 3: if the only problem was misreported earned or investment income, the rest of Part II is skipped.
   - Line 4: if you or your spouse could be someone's qualifying child, no EIC.
   - Lines 5-8: each child must have lived with you in the U.S. at least 183 days (184 in a leap year), unless born or died during the year.
   - Without a child, lines 9-11: main home in the U.S. at least 183 days; at least 25 but under 65; not claimable as a dependent.
5. **Part III (CTC/ACTC/ODC), lines 12-17.** A "no" to any of lines 14-17 removes that child or dependent:
   - lived with you more than half the year;
   - qualifying child tests met;
   - is your dependent;
   - U.S. citizen, national or resident.
6. **Part IV (AOTC), lines 18-19.** A "no" on 19a (eligible student) or a "yes" on 19b (AOTC or Hope claimed in 4 earlier years) removes that student.

## Asks the person
- The year and reason for each disallowance, and whether a ban was imposed.
- The yes/no and day-count answers above for each child, dependent and student.

## Refers out
- Contesting a ban (paper return).
