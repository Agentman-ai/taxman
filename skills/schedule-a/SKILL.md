---
name: schedule-a
description: |
  Itemized deductions (Schedule A) for a personal tax return, self-contained, tax year 2025 (final). Covers who should itemize, what to ask, and how each line is worked out: medical costs, state and local taxes with the cap and phase-down, home mortgage interest including the Pub. 936 Table 1 loan limit, points and loans partly used for other purposes, and gifts to charity, with noncash gifts from form-8283. Also covers the dollar limits and line layout, the calculation code and the tests. Use whenever a household has mortgage interest, property or state income tax, charitable gifts or large medical bills, or when deciding standard versus itemized deductions. Beta.
version: "0.3.0"
author_name: Agentman
author_url: https://agentman.ai
category: tax-schedule
tags: [tax, form-1040, schedule-a, itemized-deductions, tax-year-2025, beta]
related-skills:
  - slug: taxman
  - slug: form-1040
  - slug: filing-status-dependents
  - slug: form-8283
  - slug: form-8829
metadata:
  display_name: "Schedule A"
---

# Schedule A: itemized deductions

**Status: beta. Tax year 2025, final rules.** See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). `rules/2026/` holds draft work toward the 2026 release; this release doesn't use it.

Everything needed to complete this schedule is in this folder. Don't look anything up while preparing a return. Do the arithmetic only by running `calc/schedule_a.py`; never work out a line yourself.

## What this schedule is for

A household subtracts either a fixed standard deduction or the total of certain actual expenses, whichever is larger. This schedule adds up those expenses and hands one number to the main return: total itemized deductions.

Run it whenever the household has any of: mortgage interest, property tax, state income tax, charitable gifts, or large medical bills. `form-1040` compares the total with the standard deduction and keeps the larger. Two cases force itemizing: married filing separately when the spouse itemizes, and a taxpayer who chooses to itemize anyway.

## How to run it

1. Ask the questions in `questions.json`, pre-filling from documents where it says so. Skip any the facts already answer.
2. Build the input from the facts and the shared lines listed in `contract.json`.
3. Run, always passing the tax year:
   ```python
   from calc.schedule_a import run
   result = run(facts, 2025)
   ```
4. Read `result`:
   - `values` holds every amount under a plain name; `lines` holds the same amounts under the official line numbers.
   - `gives_lines` holds the total for the main return, plus any home-loan interest that belongs on Schedule C or E.
   - `out_of_scope` lists situations this skill can't handle yet. If it isn't empty, tell the person plainly, in the words given, and don't present the return as ready.
   - `open_items` lists questions still to ask, another skill that must run first, or a note.
5. Explain the result in plain language: what counted, what was cut and why.

## How each part works

**Medical and dental.** Add what the household paid out of pocket, plus mileage to get care (21 cents a mile for 2025). Only the part above 7.5% of income is deductible. Many households get nothing here; say so rather than collecting receipts for no benefit.

**State and local taxes.**
- Add state and local income tax (or sales tax instead, if chosen), property tax and value-based vehicle tax.
- The 2025 cap is $40,000. It shrinks by 30 cents for each dollar of income above $500,000 ($250,000 married filing separately), but never below $10,000.
- A household with $10,000 or less of these taxes ($5,000 if married filing separately) deducts the full amount. Married filing separately gets half the limits.
- Income for this test is AGI plus any excluded foreign or territory income.

**Home mortgage interest.**
- Interest comes from the lender's year-end statement, plus any not on a statement.
- It's fully deductible when the loans total no more than $750,000 ($375,000 married filing separately) and were used to buy, build or improve the home.
- When the loans may be over that, the skill asks when each loan was taken out and its average balance for the year, then works Pub. 936 Table 1:
  - Loans from before December 16, 2017 keep a $1,000,000 limit ($500,000 married filing separately); later loans get $750,000 ($375,000).
  - Only the share of interest within the qualified loan limit is deductible.
  - An average balance can be estimated as interest paid divided by the interest rate.

**Loans partly used for something else.**
- Debt not used to buy, build or improve the home counts on Table 1 line 12 but not toward the limit, so its interest falls to line 16.
- That interest goes to the activity the money paid for, up to its share: a business (Schedule C), a rental (Schedule E) or investments (Form 4952). What's left is personal and not deductible.
- When one loan was split, `mixed_use_average` works out each part's average balance; principal payments go first to the part not used for the home.

**Points.**
- Points on a loan to buy or build the main home that meet Pub. 936's tests are deductible in the year paid, up to the cash the buyer put in plus any points the seller paid. Seller-paid points also reduce the home's basis.
- Points on a loan to improve the main home can be deductible the same way.
- Refinance points, second-home points and any excess are spread over the loan: points ÷ loan months × payments made. What's left is deducted when the loan is paid off, unless it's refinanced with the same lender.
- When Table 1 limits the interest, deductible points are multiplied by line 14.

**Mortgage insurance premiums.** Not deductible for 2025; the skill leaves them out and says so.

**Gifts to charity.**
- Handles the simple case: this year's cash and ordinary goods given to public charities, totalling no more than 20% of income.
- Refers out carryovers, gifts of property that rose in value, gifts to private foundations, and larger totals.
- Gifts of $250 or more need a written receipt.
- Noncash gifts over $500 are valued by `form-8283`, which hands back the line 12 amount.

**Casualty and theft losses.** Only losses from a federally declared disaster; the amount comes from `form-4684`.

**Other itemized deductions.** Gambling losses, up to the amount of gambling winnings. The rarer listed deductions are referred out.

**Total.** Line 17 is the sum of the parts.

**Homes also used for business or rented out.** `form-8829` (home office) and `schedule-e` (a home rented out part of the year) take the business or rental share of mortgage interest and real estate taxes. Pass only the personal share here.

## What this skill does not do

- Decide standard versus itemized; it supplies the total and `form-1040` compares.
- Anything listed under `not_supported_yet` in `contract.json`.

## Files

| File | What it holds |
|---|---|
| `contract.json` | Facts and shared lines needed, the line produced, what isn't supported |
| `triggers.json` | When to run this schedule and when itemizing is required |
| `rules/2025/lines.json` | The 2025 line layout: official number, plain name, where the value comes from |
| `rules/2025/constants.json` | The 2025 limits, rates and feature switches, each with its source |
| `calc/schedule_a.py` | The arithmetic |
| `questions.json` | Interview questions with the reason for each |
| `tests/` | Hand-worked cases |
| `provenance.md` | Where each rule came from, and open points; for reviewers |
