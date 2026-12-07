---
name: form-7203
description: S corporation shareholder stock and debt basis, tax year 2025 - Form 7203 (Rev. 12-2022). Figures stock basis (income, distributions, nondeductible expenses), debt basis for a shareholder loan (restoration, repayments and the gain on repaying a reduced-basis loan), and how much of the K-1 losses and deductions are allowed this year, pro rata, with the rest carried forward. Use whenever an S corporation shareholder has a K-1 loss, takes distributions, repays a loan from the company or sells stock.
license: Apache-2.0
metadata:
  display_name: "Form 7203"
---
# Form 7203: S corporation stock and debt basis

Beta. Not tax advice. All arithmetic in `calc/form_7203.py`; line map in `rules/2025/constants.json`.

## Order (default, without the Regs. 1.1367-1(g) election)
1. Stock basis (line 1, never below 0) + contributions (line 2) + income items (lines 3a-3m) = line 5.
2. Distributions (line 6) reduce it, not below 0 (line 7); any distribution above basis is capital gain (Form 8949).
3. Nondeductible expenses, oil and gas depletion, business credits (lines 8a-8c) = line 10; any excess reduces debt basis (line 28) and doesn't carry over.
4. Losses and deductions (Part III, current year plus carryover) are allowed against stock basis (column c) then debt basis (column d), each pro rata across the items; the rest carries forward indefinitely (column e).
5. Debt basis (Part II, one loan): restored first by a net increase (income over distributions, nondeductible items and losses), up to the loan balance. A repayment is part return of basis (line 25 ratio) and part gain: capital for a formal note, ordinary (Form 4797) for open account debt.

## How it runs
`run({beginning_stock_basis, contributions, income, distributions, nondeductible, other_decreases, losses, carryover, loan}, 2025)`. Gives `schedule_e.allowed_losses` (by K-1 item), `carryover_to_2026`, `form_8949.distribution_gain`, `loan_repayment_gain`, and ending stock and debt basis. In the pipeline, an S corporation K-1 with `form_7203` facts fills the income and loss items from the K-1, limits the Schedule E losses, and (with `amounts_at_risk_equal_basis`) answers the basis question.

## Refers out
The Regs. 1.1367-1(g) election, more than one loan, debt basis restoration in a year with distributions.

In the pipeline, a distribution above stock basis goes to Form 8949 as a capital gain (box C or F by how long the stock was held: `stock_acquired`, `distribution_date`), a formal note repaid above its basis goes to Form 8949 (`loan.date_made`, `loan.repayment_date`), and open account debt goes to Form 4797 Part II as ordinary gain. Partial stock sales are taken as given on line 13.

## Files
`calc/form_7203.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
