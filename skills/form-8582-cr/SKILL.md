---
name: form-8582-cr
description: Passive activity credit limits (Form 8582-CR, Rev. December 2024, for 2025) - sorts credits from passive activities into Worksheets 1-4, allows them up to the tax on net passive income plus the special allowances for rental real estate with active participation (phased out from $150,000 MAGI), rehabilitation and pre-1990 low-income housing (from $250,000) and post-1989 low-income housing (no phase-out), allocates allowed and unallowed credit by activity (Worksheets 5-9) and hands the allowed credit to Form 3800 lines 3 and 33. Use when a K-1 or a business you don't materially participate in has a general business credit, or there are prior-year unallowed passive credits.
license: Apache-2.0
metadata:
  display_name: "Form 8582-CR"
---
# Form 8582-CR: passive activity credit limitations

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/form_8582_cr.py`; amounts are in `rules/2025/constants.json`.

## What it does
1. Sorts each credit (current year and prior-year unallowed) into Worksheet 1 (rental real estate with active participation, other than rehabilitation and low-income housing credits), 2 (rehabilitation credits and low-income housing credits for property placed in service, or interests acquired, before 1990), 3 (low-income housing after 1989) or 4 (everything else). A prior-year rental credit counts on Worksheet 1 only if you actively participated in both years; married filing separately and living together, everything goes on Worksheet 4 and Parts II-IV are skipped.
2. Line 6: tax on net passive income (Form 8582 line 3, less an overall loss from an entire disposition) = tax on taxable income less tax on taxable income without it, by the method used on the return. If that covers line 5, all credits are allowed.
3. Part II: $25,000 special allowance ($12,500 married filing separately and lived apart), reduced by 50% of MAGI over $150,000 ($75,000) and by Form 8582 line 9; credit allowed is the tax on that amount (line 15).
4. Part III: the same with $250,000 ($125,000); skipped to line 15 when Part II was done with MAGI of $100,000 or less ($50,000).
5. Part IV: post-1989 low-income housing, not phased out by MAGI; line 35 worksheet (tax on $25,000 less Form 8582 line 9, less lines 16 and 30).
6. Line 37 = lines 6 + 16 + 30 + 36. Worksheets 5-7 share each special allowance by credit; Worksheet 8 spreads the unallowed credit (line 5 − 37) over Worksheet 4 and what's left from 5-7; Worksheet 9 gives the allowed credit per activity.
7. Hands Form 3800 Part I lines 2-3 (non-specified) and Part II lines 32-33 (specified credits, Part III line 4), plus the allowed items so Form 3800 can track carryforwards. Unallowed credits carry forward by activity.

## Asks the person
For each passive credit: the activity, which Form 3800 line it is (from the K-1 or the credit form), whether it's a rental real estate activity you actively participated in, a rehabilitation or low-income housing credit (and when the property was placed in service or the interest acquired), and any 2024 unallowed amount (2024 Worksheet 9 column (b)).

## Refers out (not built)
Publicly traded partnership credits, the empowerment zone credit (Form 3800 lines 23-24), Part VI (election to increase basis on a disposition), estates and trusts.

## Files
`calc/form_8582_cr.py`, `rules/2025/constants.json`, `tests/`, `provenance.md`, `triggers.json`, `questions.json`.
