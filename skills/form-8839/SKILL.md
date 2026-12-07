---
name: form-8839
description: Adoption credit and employer adoption benefits (Form 8839, 2025). Part III excludes employer-paid benefits (W-2 box 12 code T) and sends any taxable excess to Form 1040 line 1f; Part II figures the credit up to $17,280 per child with the MAGI phase-out, up to $5,000 per child refundable (Form 1040 line 30), the rest nonrefundable (Schedule 3 line 6c) with a 5-year carryforward. Use whenever someone paid qualified adoption expenses or received employer adoption benefits.
license: Apache-2.0
metadata:
  display_name: "Form 8839"
---
# Form 8839: qualified adoption expenses

Beta. Not tax advice. All arithmetic in `calc/form_8839.py`; amounts in `rules/2025/constants.json`.

Part III runs first, before AGI, because a taxable excess goes on Form 1040 line 1f.

## Part III: employer benefits
- Line 21 = $17,280 − benefits for the same child in earlier years; line 22 = W-2 box 12 code T; line 24 = smaller (special-needs child final in 2025: line 21, even if box 12 shows less).
- MAGI (line 25) = AGI with all the box 12 code T benefits included, plus Form 2555/4563/Puerto Rico exclusions. Phase-out over $259,190: (MAGI − 259,190) ÷ 40,000, 3 places, at most 1.
- Line 29 excluded per child; line 31 = box 12 total − excluded → line 1f (can be negative).

## Part II: credit
- Per child: line 4 = $17,280 − expenses used for earlier credits; line 5 = qualified expenses allocable to 2025 less what Part III excluded (special-needs child final in 2025: $17,280 less earlier credit, whatever was spent); line 6 = smaller; phase-out as above; line 11a after phase-out; line 11b = smaller of 11a and $5,000.
- Line 13 (11c) refundable → Form 1040 line 30. Line 14 = 12 − 13; line 15 carryforward from earlier years; line 16 = 14 + 15.
- Line 17 = Form 1040 line 18 − (line 19 + Schedule 3 lines 1-4, 5b, 6d, 6f, 6g, 6l, 6m); line 18 = smaller of 16 and 17 → Schedule 3 line 6c. The rest carries to 2026 (up to 5 years; never refundable later).
- Runs after the child tax credit and before Form 5695 Part I, whose limit subtracts line 6c.

## Expense timing (the person applies it when stating `qualified_expenses`)
Domestic: expenses paid before the year the adoption is final count the year after they're paid; expenses in or after the final year count when paid. Foreign: nothing until final, then everything paid through that year. Not qualified: adopting a spouse's child, surrogacy, reimbursed or government-paid expenses.

## Asks the person
Per child: name, under 18 or unable to care for themselves, special needs, foreign, SSN/ATIN/ITIN, whether and when final, expenses, earlier credit or benefits for the same child; W-2 box 12 code T; any carryforward. Married filing separately: the lived-apart exception.

## Refers out
Expiry order when a carryforward from earlier years remains (needs the carryforward worksheet by year); more than 2% S corporation owners' benefits; 1040-NR filers.
