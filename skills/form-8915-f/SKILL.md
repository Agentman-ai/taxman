---
name: form-8915-f
description: Qualified disaster retirement plan distributions and repayments (Form 8915-F, Rev. December 2025) for 2021 and later federally declared disasters - up to $22,000 per disaster, no 10% early withdrawal tax, income spread over 3 years unless you elect otherwise, repayments within 3 years reduce it, with Worksheets 2-5 for amounts carried from earlier years. Gives the taxable amounts for Form 1040 lines 4b and 5b. One form per person per disaster year. Use when someone took a retirement or IRA distribution because of a FEMA-declared disaster.
license: Apache-2.0
metadata:
  display_name: "Form 8915-F"
---
# Form 8915-F: qualified disaster retirement distributions

Beta. Not tax advice. All arithmetic in `calc/form_8915_f.py`; limits in `rules/2025/constants.json`.

## Qualifies when
Main home in the disaster area during the incident period, an economic loss from it, and the distribution made in the qualified disaster distribution period (FEMA major disaster declarations list the disasters and their numbers). The skill asks the person to confirm.

## Part I
- Line 1a-1e: available amount, $22,000 per disaster less earlier qualified disaster distributions for the same disasters.
- Lines 2-4 column (a): plan, traditional IRA (including SEP and SIMPLE) and Roth IRA distributions (1099-R box 1). Line 5a: the part that isn't a qualified disaster distribution. Line 5b: column (b) = the smaller of column (a) and line 1e, spread back over lines 2-4.
- **Line 6** = qualified disaster distributions: no 10% additional tax. **Line 7**: the rest, reported as an ordinary distribution.

## Parts II and III
- Plans: line 8 = line 2(b); line 9 cost; line 10 taxable; **line 11** = line 10 ÷ 3.0 (or all of it if you check the box). Line 12 = Worksheet 2 (last year's and the year before's line 11, for forms filed in the disaster year and the next two). Line 14 = Worksheet 3 repayments. **Line 15** → Form 1040 line 5b.
- IRAs: lines 20-22 the same way; line 23 Worksheet 4; line 25 Worksheet 5; **line 26** → line 4b.
- The election to include everything this year applies to both parts (lines 11 and 22 together). Repayments over the income carry to next year.

## Refers out
2020 disasters and coronavirus distributions, IRA distributions that go through Form 8606 (basis or Roth, lines 18-19), Part IV home-purchase distributions, and line 7 amounts (give them as ordinary 1099-Rs).

## Files
`calc/form_8915_f.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
