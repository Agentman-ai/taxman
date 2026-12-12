---
name: schedule-b
description: Interest and ordinary dividends (Schedule B, 2025). Totals 1099-INT and 1099-DIV statements, decides whether Schedule B must be filed, and passes taxable interest, dividends, qualified dividends and capital gain distributions to the main return and to schedule-d. Use whenever the household has any interest or dividend statement.
license: Apache-2.0
metadata:
  display_name: "Schedule B"
---
# Schedule B: interest and ordinary dividends

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

## What it does
1. Takes each interest statement (1099-INT) and dividend statement (1099-DIV) as facts, one row per payer.
2. Adds taxable interest (box 1 plus U.S. Treasury interest in box 3) and ordinary dividends (box 1a).
3. Decides whether Schedule B is required: interest or dividends over $1,500, a foreign financial account, or a foreign trust.
4. Hands over: taxable interest (1040 line 2b), tax-exempt interest (2a), ordinary dividends (3b), qualified dividends (3a), capital gain distributions (to schedule-d), withholding (line 25b), foreign tax paid (to the foreign tax credit skill), section 199A dividends (to form-8995).

All arithmetic is in `calc/schedule_b.py`, `run(facts, tax_year)`. Never compute these numbers yourself.

## Refers out (not built)
Nominee, accrued interest, original issue discount and bond premium adjustments; the savings bond education exclusion; seller-financed mortgage interest; foreign trust reporting.

## Asks the person
If a foreign account exists: whether the foreign bank account report (FinCEN 114) is required and which countries. With `foreign_accounts` listed, `fincen-114` answers both (lines 7a and 7b) and `form-8938` decides whether Form 8938 is required.

## Files
- `rules/2025/constants.json`: the $1,500 threshold (final).
- `triggers.json`, `questions.json`, `tests/`, `provenance.md`.
