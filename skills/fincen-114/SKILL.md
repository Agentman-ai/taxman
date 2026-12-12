---
name: fincen-114
description: FBAR (FinCEN Form 114, Report of Foreign Bank and Financial Accounts) for 2025 and 2026 - decides for each spouse whether it's required (foreign accounts together worth more than $10,000 at any time in the year), lists each account's highest value in dollars rounded up at the Treasury year-end rate, and gives the due date. The FBAR is filed online through FinCEN's BSA E-Filing System, never with the tax return. Also answers Schedule B lines 7a and 7b.
license: Apache-2.0
metadata:
  display_name: "FBAR (FinCEN 114)"
---
# FBAR: FinCEN Form 114

Beta. Not tax advice. All arithmetic in `calc/fincen_114.py`; threshold and dates in `rules/<year>/constants.json`; exchange rates in `rules/<year>/treasury_rates.json`.

## What it is
A report to the Treasury's Financial Crimes Enforcement Network, separate from the tax return. Taxman doesn't file it and can't put it in the mailed packet: it's filed online through the BSA E-Filing System (bsaefiling.fincen.treas.gov). Taxman works out whether it's required and lists what to enter.

## Is it required?
- **Each U.S. person decides separately.** Count every account at a financial institution outside the U.S. in which you have a financial interest (you own it, alone or jointly) or signature authority.
- **Over $10,000:** required when one account's maximum value, or the maximum values of all the accounts added together, is more than $10,000 (FinCEN's test). A negative value counts as zero.
- **Not counted:** accounts located in the U.S. (even at a U.S. branch of a foreign bank), U.S. IRAs and U.S. tax-qualified retirement plans. Shares or other assets held directly, outside an account, aren't accounts.
- **Joint accounts:** each owner reports the account's full value. When every account is owned jointly with a spouse, one spouse can file for both if the other signs FinCEN Form 114a (kept, not filed).

## What it reports
For each account: the institution, country, account number, type, and the highest value during the year in U.S. dollars, converted at the Treasury Reporting Rate of Exchange for December 31 and rounded up to the next dollar.

## Due date
April 15 of the following year, with an automatic extension to October 15 (no request needed).

## Schedule B
Schedule B line 7a asks whether you had a foreign account and whether you must file FinCEN 114; line 7b lists the countries. This skill answers both.

## Asks the person
An account at a foreign branch of a U.S. bank is a foreign account for the FBAR, though Form 8938 leaves it out.

For each foreign account: owner or signer, institution, country, account number, currency and the highest balance. For a pension, insurance policy or other foreign asset: whether it's an account at a foreign institution.

## Refers out
Consolidated FBARs for entities, and accounts held through trusts or entities; whether a foreign pension is a reportable account is left to the person and a tax professional.
