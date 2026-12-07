---
name: form-4835
description: Farm rental income and expenses (Form 4835, 2025) for a landowner or sub-lessor paid in crop or livestock shares who didn't materially participate - gross farm rental income (lines 1-7), expenses (lines 8-31, with the 25% conservation limit and section 263A amounts on line 30g), net income or loss to Schedule E line 40 and line 7 to Schedule E line 42. A loss is a passive rental loss handled through form-8582 (Part IV with active participation). Not subject to self-employment tax. Use when someone rents farmland for a share of the crop or livestock.
license: Apache-2.0
metadata:
  display_name: "Form 4835"
---
# Form 4835: farm rental income and expenses

Beta. Not tax advice. All arithmetic in `calc/form_4835.py`; amounts in `rules/2025/constants.json`.

## Who uses it
A landowner (or sub-lessor) who received crop or livestock shares and did **not** materially participate in running the farm. Materially participating landowners and tenants use Schedule F; flat cash rent goes on Schedule E Part I; partnerships and S corporations use Form 8825.

## What it does
1. Line A: active participation (management decisions in a significant way); none if your and your spouse's interest was under 10%, or married filing separately and you lived with your spouse.
2. Part I lines 1-6 (taxable amounts in the right column) add to line 7, which also goes to Schedule E line 42.
3. Part II lines 8-30f; line 10 conservation expenses limited to 25% of gross income from farming (excess carried to 2026); line 30g subtracts amounts capitalized under section 263A; line 31 total.
4. Line 32 net income goes to Schedule E line 40. A loss (or a prior-year unallowed loss) is a passive rental activity: schedule-e hands it to form-8582 (Part IV with active participation, Part V without), and the deductible loss goes on line 34c and Schedule E line 40. Box 34b (some investment not at risk) needs Form 6198 first.
5. Net income: notes that income averaging (schedule-j) may lower the tax.

## Asks the person
Line A (management decisions), the interest share if under 10%, and for a loss whether all investment is at risk.

## Refers out
Material participation (Schedule F instead), cash rent (Schedule E Part I), Form 6198 for box 34b without its result.
