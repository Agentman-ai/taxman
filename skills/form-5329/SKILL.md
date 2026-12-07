---
name: form-5329
description: Additional taxes on IRAs and retirement plans (Form 5329, 2025), one per person - 10% on early distributions (25% for SIMPLE IRA within 2 years) with the exception numbers, 6% on excess traditional and Roth IRA contributions (with the Roth MAGI phase-out), and 6% on excess HSA contributions. Total to Schedule 2 line 8. Use when a 1099-R shows code 1, S or J, or IRA or HSA contributions may be over the limit.
license: Apache-2.0
metadata:
  display_name: "Form 5329"
---
# Form 5329: additional tax on IRAs and plans

Beta. Not tax advice. All arithmetic in `calc/form_5329.py`; amounts in `rules/2025/constants.json`.

## Part I: early distributions
- **Line 1** early distributions included in income (from retirement-distributions; for code J the form-8606 line 25c share). **Line 2** amount not subject to the tax, with the exception number (01-23, 99). 01 and 06 are plans only; 07, 08 and 09 IRAs only. **Line 3** = 1 − 2.
- **Line 4** = 10% of line 3, except 25% on the part from a SIMPLE IRA within 2 years of first participating (code S).
- No Form 5329 is needed when code 1 is on every 1099-R and the tax is on the full amount: the 10% goes straight to Schedule 2 line 8 with its box checked.

## Part III: excess traditional IRA contributions
**Line 9** 2024 excess (2024 line 16); **lines 10-12** this year's unused limit, taxable traditional IRA distributions and prior excess withdrawn; **line 14** = 9 − 13; **line 15** 2025 excess (from ira-deduction); **line 16** = 14 + 15; **line 17** = 6% of the smaller of line 16 and the Dec 31, 2025 value.

## Part IV: excess Roth IRA contributions
Roth limit by Pub 590-A Worksheet 2-2: phase-out joint $236,000-$246,000, single/HOH/separate living apart $150,000-$165,000, separate living together $0-$10,000; reduction ratio to 3 places, reduced limit rounded up to $10, at least $200; less traditional IRA contributions. Roth MAGI = AGI − conversion income + IRA deduction (+ the Worksheet 2-1 add-backs). **Lines 18-24** mirror Part III; **line 25** = 6% of the smaller of line 24 and the Dec 31 Roth value.

## Part VII: excess HSA contributions
**Line 42** 2024 excess (2024 line 48); **line 43** this year's unused HSA limit (Form 8889 line 12 − line 2); **line 44** taxable HSA distributions (Form 8889 line 16); **line 46** = 42 − (43 + 44); **line 47** 2025 excess (Form 8889 line 2 − line 13); **line 48** = 46 + 47; **line 49** = 6% of the smaller of line 48 and the Dec 31 HSA value.

## Asks the person
For code 1: does an exception apply, which number, how much. For excess contributions: year-end account values and any 2024 excess still in the account.

## Refers out
Parts II (education accounts), V-VI and VIII (Archer MSA, ABLE), IX (missed required minimum distributions), and the 5-year conversion recapture on early Roth distributions.
