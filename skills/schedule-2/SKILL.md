---
name: schedule-2
description: Additional taxes (Schedule 2, 2025). Adds excess advance premium tax credit repayment, repayment of clean vehicle credits transferred to a dealer (lines 1b and 1c), alternative minimum tax, self-employment tax, the additional tax on IRAs (Form 5329), household employment taxes (Schedule H), tax on unreported tips (Form 4137) and uncollected tax on wages (Form 8919), Additional Medicare Tax and net investment income tax, and refers out the other taxes not built yet. Use whenever Form 8962, Form 8936, Schedule SE, Form 6251, Form 5329, Schedule H, Form 8959 or Form 8960 applies, or any other additional tax may apply.
license: Apache-2.0
metadata:
  display_name: "Schedule 2"
---
# Schedule 2: additional taxes

Beta. Not tax advice. Adds only. `calc/schedule_2.py`.

Built: line 1a (excess advance premium tax credit repayment, form-8962 line 29), lines 1b and 1c (repayment of a new or previously owned clean vehicle credit transferred to a dealer when you don't qualify, form-8936 Schedule A; line 1z = lines 1a-1c), line 2 (alternative minimum tax from form-6251), line 4 (self-employment tax from schedule-se), line 8 (additional tax on IRAs from form-5329, both spouses; the "not required" box is checked when the only tax is 10% on the full amount of code 1 distributions), line 9 (household employment taxes, schedule-h line 26), line 11 (Additional Medicare Tax, form-8959 line 18) and line 12 (net investment income tax, form-8960 line 17), and line 17c (20% on taxable HSA distributions, form-8889 line 17b; line 18 = 17c). Line 3 goes to Form 1040 line 17; line 21 (= lines 4 + 7 + 8 + 9 + 11 + 12 + 18) to line 23.

Also built: line 5 (social security and Medicare tax on unreported tips, form-4137 line 13), line 6 (uncollected tax on wages, form-8919 line 13), line 7 = 5 + 6, included in line 21.

Not built (refers out): uncollected tax on tips or group-term life from W-2 box 12 (line 13), Form 8889 Part III (line 17d), and the other line 17 taxes. Line list in `rules/2025/lines.json`.
