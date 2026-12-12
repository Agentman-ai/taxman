---
name: form-8938
description: Statement of specified foreign financial assets (Form 8938, Rev. December 2026) for 2025 and 2026 - decides whether it's required (more than $50,000 at year end or $75,000 at any time, doubled for joint returns, four times for people living abroad), converts each account at the Treasury year-end exchange rate, and fills Parts I-VI with one copy of page 2 per extra account. Use whenever anyone has a bank, brokerage, pension or other financial account outside the U.S., or holds foreign stock or securities directly.
license: Apache-2.0
metadata:
  display_name: "Form 8938"
---
# Form 8938: specified foreign financial assets

Beta. Not tax advice. All arithmetic in `calc/form_8938.py`; thresholds and line maps in `rules/<year>/constants.json`; exchange rates in `rules/<year>/treasury_rates.json`. Attached to the Form 1040. It doesn't replace the FBAR (see `fincen-114`).

## Is it required?
- **Assets that count:** accounts at foreign financial institutions (deposit, custodial, pension, cash-value insurance) and foreign stock, securities or interests held directly. Not counted: accounts a U.S. financial institution maintains (including its foreign branches) or located in the U.S. (including U.S. branches of foreign banks), accounts with only signature authority, and foreign social security.
- **Value:** each asset's fair market value in its own currency, converted at the Treasury Reporting Rate of Exchange for the last day of the tax year (or the rate on the account's own annual statement). A negative value counts as zero.
- **Thresholds** ("more than"), year end or any time:

  | | In the U.S. | Living abroad |
  |---|---|---|
  | Single, head of household, MFS | $50,000 / $75,000 | $200,000 / $300,000 |
  | Married filing jointly | $100,000 / $150,000 | $400,000 / $600,000 |

  Living abroad means a tax home abroad and either bona fide residence abroad for a whole tax year or 330 full days abroad in 12 consecutive months ending in the year.
- **Joint assets:** a joint return counts an asset owned with your spouse once; married filing separately counts half of it (the whole of it if the spouse isn't a U.S. citizen or resident); an asset owned with anyone else counts in full.
- **"At any time":** Taxman adds each asset's highest value. That can overstate it when the assets peaked on different days; if the combined value on the single highest day was under the threshold, give that day's total.

## The form
- **Parts I and II:** counts and total maximum values of deposit accounts, custodial accounts, and other assets; whether any were opened, closed, acquired or sold.
- **Part III:** income from these assets and where it's reported (interest on Form 1040 line 2b and Schedule B line 1, dividends on line 3b and Schedule B line 5, and so on).
- **Part IV:** how many Forms 3520, 3520-A, 5471, 8621 and 8865 report assets instead; those assets count toward the threshold but aren't listed.
- **Parts V and VI:** one account or asset per page 2; every extra one gets another copy of page 2, counted on page 1.

## Tax year 2026
Same thresholds (they aren't indexed). Until the Treasury publishes the December 31, 2026 rates, the 2026 draft uses the latest published (September 30, 2026); an estimate only reports whether the form looks required.

## Asks the person
For each foreign account or asset: what it is, who owns it, the institution and country, the currency, its highest and year-end values, whether it was opened or closed in the year, whether it's reported on another form, and any income from it. Whether they lived abroad (the presence abroad test).

## Refers out
Interests in foreign trusts and estates (their own valuation rules); nonresident and dual-status filers.
