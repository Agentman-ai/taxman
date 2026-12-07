---
name: foreign-tax-credit
description: Foreign tax credit on Schedule 3 line 1 (2025) using the election to claim it without Form 1116 - for foreign tax of $300 or less ($600 joint) shown on Forms 1099-DIV and 1099-INT from passive income such as international funds. Anything else is routed to form-1116. Use when any 1099 or other statement shows foreign tax paid.
license: Apache-2.0
metadata:
  display_name: "Foreign Tax Credit"
---
# Foreign tax credit without Form 1116

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/foreign_tax_credit.py`.

1. Adds the foreign tax shown on every Form 1099-DIV and 1099-INT, plus any other foreign tax the person reports.
2. **The election is allowed only if all of these hold** (2025 Form 1116 instructions):
   - all foreign source income is passive category income (most interest and dividends);
   - all of it and the tax were reported on a qualified payee statement (1099-DIV, 1099-INT);
   - total creditable foreign tax is no more than $300 ($600 joint).

   If any of these fails, or the filer chooses Form 1116 (for example, to carry unused tax to other years), the skill hands off to form-1116.
3. **Dividend holding period.** The stock or fund must be held at least 16 days within the 31-day period that begins 15 days before the ex-dividend date. If this isn't answered, the skill asks. If it isn't met, the tax isn't creditable.
4. **Credit.** The credit is the smaller of the total foreign tax or the regular tax (Form 1040 line 16 plus Schedule 2 line 1z, less any Form 4972 tax). It goes to Schedule 3 line 1.
5. **No carryover.** Making the election means no carryover to or from other years.
6. **Deduction instead.** If the person chooses to deduct the foreign tax instead, it goes to Schedule A as an other tax and no credit is taken.

## Asks the person
- Whether each fund or stock that paid foreign tax met the 16-day holding period.

## Hands off
- form-1116: foreign tax over $300 / $600, non-passive foreign income, foreign tax not on a 1099-DIV or 1099-INT (for example, a K-1), or the filer's choice.
