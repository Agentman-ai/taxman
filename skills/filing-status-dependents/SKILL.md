---
name: "filing-status-dependents"
description: "Standard deduction for a personal tax return, self-contained, tax year 2025 (final): the basic amount by filing status, the extra amounts for age 65 or older and blindness, the lower limit for someone who can be claimed as a dependent, and the cases where the standard deduction is zero. Hands the household's filing status, standard deduction and whether itemizing is forced to the main return. Use at the start of every return, whenever the standard deduction is needed, or when comparing standard and itemized deductions. Filing status and dependents are taken as the taxpayer states them in this version. Beta."
version: "0.1.0"
category: "tax-schedule"
tags: ["tax", "form-1040", "standard-deduction", "filing-status", "dependents", "tax-year-2025", "beta"]
author_name: "Agentman"
author_url: "https://agentman.ai"
license: "Apache-2.0"
related-skills: ["taxman", "form-1040", "schedule-a"]
metadata:
  display_name: "Filing Status and Standard Deduction"
---

# Filing status, dependents and the standard deduction

**Status: beta. Tax year 2025 (final rules) and 2026 (draft rules).** See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

Everything needed is in this folder. Do the arithmetic only by running `calc/filing_status_dependents.py`.

## What this skill is for

Every return starts with who is on it: the filing status, and whether the taxpayer or spouse is 65 or older or blind. That decides the standard deduction, the fixed amount a household can subtract instead of itemizing.

## How to run it

```python
from calc.filing_status_dependents import run
result = run(facts, 2025)
```

`result["gives_lines"]` holds `household.filing_status`, `household.standard_deduction` and `household.must_itemize`. If `out_of_scope` is not empty, tell the person plainly and do not present the return as ready.

## How it works

**Basic amount (2025).**

| Filing status | Basic amount |
|---|---|
| Single, or married filing separately | $15,750 |
| Married filing jointly, or qualifying surviving spouse | $31,500 |
| Head of household | $23,625 |

**Extra for age or blindness.**
- Count one box for each of: taxpayer 65 or older, taxpayer blind, spouse 65 or older, spouse blind.
- For 2025, 65 or older means born before January 2, 1961.
- Each box adds $2,000 for single or head of household, and $1,600 for the married statuses.
- Spouse boxes always count on a joint return. On a separate return they count only when the spouse had no income, is not filing, and cannot be claimed as a dependent; ask before counting them.

**Someone else can claim the taxpayer as a dependent.** The deduction is the larger of $1,350 or earned income plus $450, capped at the basic amount. Age and blindness boxes are added on top.

**Zero cases.** A married person filing separately whose spouse itemizes gets no standard deduction, and neither does someone with a dual-status year. The skill reports `must_itemize`.

## What it does not do yet

- **Choose the filing status or test who qualifies as a dependent.** This version takes both as the taxpayer states them; the `taxman-intake` interview collects them. The `dependents` skill applies the qualifying-child and qualifying-relative tests for the credits.
- **The larger standard deduction after a qualified disaster loss.** Referred out.

## Files

- `contract.json`, `questions.json`, `rules/2025/constants.json`, `calc/filing_status_dependents.py`, `tests/`, `provenance.md`.
- The tests check every amount in the official chart for people 65 or older or blind.
