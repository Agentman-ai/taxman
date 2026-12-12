---
name: foreign-currency
description: Expat intake helpers for 2025 and 2026 - moves pay from a non-calendar tax year (the U.K.'s April 6 to April 5, Australia's July to June) onto the calendar year from payslip year-to-date figures, converts foreign-currency income and foreign tax to dollars (IRS yearly average rates, or the rate on each payment date where the Form 1116 instructions require it), and turns foreign-currency share lots into Schedule D sales with each side at its own date's rate. Use whenever income, tax or investments are in a foreign currency or on a foreign tax year.
license: Apache-2.0
metadata:
  display_name: "Foreign Currency and Tax Years"
---
# Foreign currency and foreign tax years

Beta. Not tax advice. Arithmetic in `calc/foreign_currency.py`; IRS yearly average rates in `rules/<year>/irs_yearly_average.json`. Run with `taxman convert worksheet.json [--year 2025]`; it prints dollar amounts and Schedule D sales to put into `facts.json`.

## Pay on a foreign tax year
A U.S. return covers January to December. With pay on a tax year like the U.K.'s (April 6 to April 5), the calendar year is put together from three documents, field by field (pay, tax, pension contributions):
- the year-end statement for the tax year that ended this April (the U.K. P60): its total;
- last December's payslip: its year-to-date, which is the part of that tax year that fell in the previous calendar year;
- this December's payslip: its year-to-date for the tax year that started this April.

Calendar year = (year-end total - last December's year-to-date) + this December's year-to-date. A job that started during the year simply leaves out the missing parts.

## Converting to dollars
- **Income received through the year** (pay, interest): the IRS has no official rate and generally accepts any posted rate used consistently. The IRS publishes yearly averages; divide the foreign amount by the rate. Taxman uses the IRS yearly average unless a rate is given.
- **Foreign tax paid or withheld:** the rate on the day it was paid or withheld (each payday for tax taken from pay), not the yearly average, unless the person accounts for foreign taxes on the accrual basis, an election on Form 1116 that applies to later years too. Taxman asks for the payday-by-payday dollar total rather than guessing.
- **2026:** the IRS publishes the 2026 averages after the year ends; until then a rate must be given.

## Shares and funds in a foreign currency
For each lot: the cost and the rate on the purchase date, the proceeds and the rate on the sale date. Each side converts at its own rate, so the dollar gain includes the currency's move (it can differ from the gain in pounds, and even have the opposite sign). Rates by date come from the Federal Reserve (H.10), the Treasury, or another posted source used consistently. The result is Schedule D sales (`sales` in `facts.json`, not reported on a 1099-B).

## Refers out
Gains and losses on the foreign currency itself (section 988), a foreign functional currency (a qualified business unit keeping its books in another currency), and blocked or inflationary currencies.
