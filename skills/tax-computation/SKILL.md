---
name: "tax-computation"
description: "Regular income tax on taxable income for a personal return, self-contained, tax year 2025 (final): the tax table method for income under $100,000, the rate schedule at or above it, the lower rates on qualified dividends and long-term capital gains through the 25-line gains worksheet, and the 47-line Schedule D Tax Worksheet when there is unrecaptured section 1250 gain (Schedule D line 19). Hands the tax line to the main return. Use whenever tax on taxable income must be figured, including inside other worksheets. Supplies the tax function form-8615 uses for a child taxed at a parent's rate. Runs the Foreign Earned Income Tax Worksheet when Form 2555 excludes income. Refers out collectibles gain; schedule-j calls it for farm income averaging. Beta."
version: "0.2.0"
category: "tax-schedule"
tags: ["tax", "form-1040", "tax-table", "capital-gains", "qualified-dividends", "tax-year-2025", "beta"]
author_name: "Agentman"
author_url: "https://agentman.ai"
related-skills:
  - form-1040
metadata:
  display_name: "Tax Computation"
---

# Tax computation

**Status: beta. Tax year 2025 (final rules) and 2026 (draft rules, from Rev. Proc. 2025-32 and the 2026 draft Tax Table).**

Everything needed is in this folder. Do the arithmetic only by running `calc/tax_computation.py`. Never read a tax amount from memory or work it out by hand.

## What this skill is for

Once taxable income is known, this skill figures the regular income tax on it. It picks the right method and returns one number for the main return.

## How to run it

```python
from calc.tax_computation import run
result = run({"filing_status": "mfj", "taxable_income": 142200,
              "qualified_dividends": 2500, "net_capital_gain": 1000}, 2025)
```

`result["gives_lines"]["form_1040.tax"]` is the tax. `result["values"]["method"]` says which method was used. `result["worksheets"]` holds every line of the worksheet used.

`net_capital_gain` is the long-term gain taxed at the lower rates: when the capital gains schedule is filed, the smaller of its net long-term gain or its overall net gain (zero if either is a loss); otherwise capital gain distributions reported straight on the main return. When Schedule D is filed, also pass `schedule_d: {"15", "16", "18", "19"}`.

## How it works

**Under $100,000: the table method.** The official table groups income into bands ($50 wide from $3,000 up, narrower below) and gives one tax amount per band: the tax on the middle of the band. Two people $40 apart in the same band owe the same tax. The code reproduces this exactly.

**$100,000 or more: the rate schedule.** The seven rates (10% to 37%) applied exactly, rounded to the dollar.

**Qualified dividends or long-term gains: the gains worksheet.** These are taxed at 0%, 15% or 20% depending on total taxable income, and the rest of the income is taxed the usual way. For 2025 the 0% rate ends at $48,350 (single or married filing separately), $96,700 (joint) or $64,750 (head of household), and the 15% rate ends at $533,400, $300,000, $600,050 and $566,700 for single, separate, joint and head of household. The final tax is the smaller of the worksheet result and the ordinary tax on everything.

**Unrecaptured section 1250 gain: the Schedule D Tax Worksheet.** When Schedule D line 19 is more than zero and lines 15 and 16 are gains, the 47-line worksheet in the Schedule D instructions replaces the gains worksheet. Depreciation on a sold rental (line 19) is taxed at ordinary rates but no more than 25% (line 40). Line 19 of the worksheet uses $197,300 (single, separate, head of household) or $394,600 (joint). Without line 19 it gives the same tax as the gains worksheet (a test checks this).

A qualifying surviving spouse uses the joint amounts.

## What it does not do yet

Each of these changes the method, so the skill refers the return out with a plain sentence: gains on collectibles or section 1202 stock (Schedule D line 18, 28%). Farm or fishing income averaging is schedule-j, which uses this skill's tax for its line 4. Electing to treat qualified dividends and gains as investment income is handled: Form 4952 lines 4g and 4e (from form-4952) go on Schedule D Tax Worksheet lines 3 and 4.

## Files

`contract.json`, `rules/2025/constants.json`, `calc/tax_computation.py`, `tests/`, `provenance.md`. The tests include 48 amounts read from the official 2025 tax table.

## Foreign Earned Income Tax Worksheet (Form 2555)
Pass `foreign_earned_income_tax_worksheet: {"2a": Form 2555 lines 45 + 50 (both spouses), "2b": disallowed itemized deductions}`. Line 3 = taxable income + 2c; line 4 = tax on line 3 (gains worksheet when there are qualified dividends or gains, after taking any capital gain excess, its line 4 over Form 1040 line 15, off worksheet line 3 and then line 2); line 5 = tax on 2c by the Tax Table or Tax Computation Worksheet; line 6 = 4 − 5 → Form 1040 line 16. When the Schedule D Tax Worksheet applies, line 4 uses it on line 3: capital gain excess = its line 10 less Form 1040 line 15; with an excess, a second worksheet takes it off line 9, then line 6, and off Schedule D lines 18 and 19. Its first lines 6, 9, 10 and final lines 14, 21 go to form-6251. The excluded income still sets the bracket the rest is taxed in.

## Child taxed at a parent's rate
A return flagged `child_with_investment_income` is referred to form-8615. form-8615 calls this skill's tax (tax table, rate schedule, or the gains worksheet with qualified dividends and net capital gain) for its lines 9, 15 and 17; the larger result goes on the child's Form 1040 line 16.
