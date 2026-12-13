---
name: "form-1040"
description: "The main personal tax return (Form 1040), self-contained, tax year 2025 (final) line layout: adds up income to adjusted gross income, applies the standard-or-itemized choice and other deductions to reach taxable income, then combines tax, credits, other taxes and payments into total tax and the refund or amount owed. Holds no limits or rates; every figure it does not add up itself comes from another schedule skill through shared lines. Use on every return, as the frame the other schedule skills plug into, and to map results to official line numbers. Beta."
version: "0.1.0"
category: "tax-schedule"
tags: ["tax", "form-1040", "main-return", "adjusted-gross-income", "refund", "tax-year-2025", "beta"]
author_name: "Agentman"
author_url: "https://agentman.ai"
license: "Apache-2.0"
related-skills: ["taxman", "filing-status-dependents", "schedule-a", "tax-computation"]
metadata:
  display_name: "Form 1040"
---

# Form 1040: the main return

**Status: beta. Tax year 2025 line layout (final) and the 2026 draft layout (`rules/2026/lines.json`).**

Everything needed is in this folder. Do the arithmetic only by running `calc/form_1040.py`.

## What this skill is for

The main return is mostly addition. It collects totals from the other schedules and works out three things in order: adjusted gross income, taxable income, and the refund or amount owed. It contains no dollar limits or tax rates of its own.

## How to run it

It runs in three stages, because other schedules need the result of each stage before they can run.

```python
from calc import form_1040 as m

inc = m.income(facts)                       # stage 1: adjusted gross income
# ... run filing-status-dependents and schedule-a with inc["agi"] ...
ded, which = m.choose_deduction(standard, itemized, must_itemize, elect_to_itemize)
ti = m.taxable_income(inc["agi"], ded, business_income_deduction, additional_deductions_schedule_1a)   # stage 2
# ... run tax-computation with ti["taxable_income"] ...
tot = m.totals({"tax": tax, "withholding_w2": ..., ...})     # stage 3
lines = m.to_lines({**inc, **ti, **tot}, 2025)                # official line numbers
```

Any input not supplied counts as zero. Supplying a figure that belongs to a schedule skill that has not run (for example taxable Social Security) is the core skill's job to prevent.

## How it works

**Stage 1, income.** Wages, taxable interest, ordinary dividends, the taxable parts of retirement and Social Security income, capital gain or loss, and other income from Schedule 1, less the Schedule 1 adjustments. Tax-exempt interest and qualified dividends are recorded but not added again.

**Stage 2, taxable income.** The deduction is the larger of the standard deduction and the itemized total, unless itemizing is required or chosen. Then subtract the business income deduction and the Schedule 1-A deductions. Never below zero.

**Stage 3, totals.** Tax plus additional tax, less credits (not below zero), plus other taxes, gives total tax. Withholding, estimated payments and refundable credits give total payments. The difference is the refund or the amount owed. Any part of an overpayment the person applies to next year reduces the refund. The estimated tax penalty (line 38, from form-2210) is added to the amount owed; with an overpayment it comes out of the overpayment first (lines 35a + 36 + 38 = 34), and if it is larger, line 37 = line 38 − line 34.

## What changes between years

Line numbers move. For 2025 the business income deduction is line 13a and Schedule 1-A is line 13b; the 2026 draft swaps them. `rules/{year}/lines.json` holds each year's layout, and the code works in plain names and maps to line numbers at the end.

## What it does not do

- Any calculation that belongs to another schedule: taxable Social Security, capital gains, credits, self-employment tax, the underpayment penalty itself (form-2210 figures it; this skill only places it on line 38).
- Deciding the order to run schedules; the `taxman` skill's engine does that.
- Bank details for a refund. The person enters those when filing.

## Files

`contract.json`, `rules/2025/lines.json`, `calc/form_1040.py`, `tests/`, `provenance.md`.
