---
name: form-4684
description: Casualty and theft losses of personal-use property, tax year 2025 - Form 4684 Section A. Deductible only for federally declared disasters ($100 per casualty and 10% of AGI, to Schedule A line 15) or qualified disasters ($500, no 10% floor, Schedule A line 16 or added to the standard deduction), with other losses only up to casualty gains. Use whenever a home, car or belongings were damaged, destroyed or stolen.
license: Apache-2.0
metadata:
  display_name: "Form 4684"
---
# Form 4684 Section A: personal casualty and theft losses

Beta. Not tax advice. All arithmetic in `calc/form_4684.py`; amounts in `rules/2025/constants.json`.

## What's deductible for 2025
- Only losses from a **federally declared disaster**, except that other casualty and theft losses can offset personal casualty gains.
- **Qualified disaster losses** (major disasters declared January 1, 2020 to September 2, 2025, incident period starting December 28, 2019 to July 4, 2025 and ending by August 3, 2025; not COVID-19): $500 instead of $100 per casualty, no 10% of AGI floor, and non-itemizers add the net qualified disaster loss to the standard deduction.

## The lines (one Form 4684 per casualty)
- For each property: line 2 basis, 3 insurance (expected or received), 4 gain if 3 > 2; 5-6 value before and after, 7 the decrease, 8 the smaller of 2 and 7, 9 = 8 − 3.
- Line 10 total; line 11 $100 ($500 qualified disaster); line 12 = 10 − 11.
- Line 13 all gains; line 14 all losses (non-disaster losses only up to gains).
- Line 15: net qualified disaster loss → Schedule A line 16 (or standard deduction, Form 1040 line 12e). A net gain goes to Schedule D (refers out).
- Line 16 = 14 − (13 + 15); line 17 10% of AGI; line 18 = 16 − 17 → Schedule A line 15.

## How it runs
`run({"casualties": [{description, kind: federal_disaster | qualified_disaster | other, properties: [...]}], "agi"}, 2025)`. Gives `schedule_a.line_15`, `schedule_a.line_16_net_qualified_disaster_loss` and `form_1040.standard_deduction_increase`.

## Refers out
A net casualty gain (Schedule D), business and income-producing property (Section B), the election to deduct on the 2024 return, Ponzi-type theft losses.

## Files
`calc/form_4684.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
