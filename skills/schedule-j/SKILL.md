---
name: schedule-j
description: Income averaging for farmers and fishermen (Schedule J, 2025) - spreads elected farm income over 2022-2024, taxing a third in each base year at that year's Tax Rate Schedules (or its Qualified Dividends and Capital Gain or Schedule D Tax Worksheet, which elected capital gain requires), and gives Form 1040 line 16 only when it is lower than the regular tax; Form 6251 line 10 keeps the tax figured without Schedule J. Use when someone with Schedule F, Form 4835 or fishing income had lower taxable income in 2022-2024.
license: Apache-2.0
metadata:
  display_name: "Schedule J"
---
# Schedule J: income averaging for farming or fishing

Beta. Not tax advice. All arithmetic in `calc/schedule_j.py`; rate schedules in `rules/2025/constants.json`.

## What it does
1. Line 2a: elected farm income, no more than taxable income or taxable income from farming or fishing (the person chooses the amount; land sales and development or grazing rights don't count).
2. Line 4: 2025 tax on line 3 by the regular method (passed in from tax-computation, so the Tax Table, worksheets and Foreign Earned Income Tax Worksheet apply).
3. Lines 5-16: each base year's taxable income (or the Schedule J amount if averaged that year, or the Taxable Income Worksheet result when it was zero or less) plus a third of line 2a; tax by that year's printed Tax Rate Schedules, or the base year's Qualified Dividends and Capital Gain Tax Worksheet when it had qualified dividends or net capital gain. Line 7 can't go below zero; lines 11 and 15 can, and give no tax.
4. Lines 2b and 2c (elected farm income that includes net capital gain): 2b is no more than line 2a or the total net capital gain; 2c is the unrecaptured section 1250 part (no more than 2b). Line 4 is then the 2025 tax with that gain taken out of the gain the worksheet taxes (Reg. 1.1301-1(a)(2)(i): tax as if taxable income were reduced by elected farm income). Each base year must use its own Schedule D Tax Worksheet (the same 47 lines in 2022-2024, with that year's limits), with a third of 2b added to its Schedule D lines 15 and 16 and a third of 2c to line 19; a base-year capital loss doesn't reduce the allocated gain. A base year that itself needed the Schedule D Tax Worksheet (lines 18 or 19, or Form 4952 line 4g) uses it too.
5. Lines 19-23: subtract the base years' section 1 tax; line 23 replaces Form 1040 line 16 when lower. Returns the amounts the 2026 Schedule J will need.

## Asks the person
For 2022, 2023 and 2024: filing status, taxable income and tax (or the Schedule J amounts), qualified dividends and net capital gain on those returns, and, when elected farm income includes a capital gain or that year used the Schedule D Tax Worksheet, that year's Schedule D lines 15, 16, 18 and 19 and Form 4952 lines 4g and 4e. How much of the elected farm income is net capital gain from the farm (2b), and how much of that is unrecaptured section 1250 gain (2c).

## Refers out
Base years with Form 2555 (the base-year Foreign Earned Income Tax Worksheets).

## Notes
- The 2025 instructions tell you to use the base-year Tax Rate Schedules on "lines 34 and 36" (2022), "42 and 44" (2023) and "44 and 46" (2024) of the Schedule D Tax Worksheet. All three years' worksheets have 47 lines with the tax figured on lines 44 and 46, which is what the skill uses.
- The instructions don't spell out line 4 when 2b has an amount; the skill follows the regulation (the gain in elected farm income comes out of the 2025 gain, as taxed at each base year's rates instead).
- The 2025 instructions print $32,528.00 for the 2023 joint rate schedule row over $190,750; Rev. Proc. 2022-38 gives $32,580 (and the schedule's own arithmetic), which is used.
