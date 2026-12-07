---
name: form-6252
description: Installment sale income (Form 6252, 2025) - one form per sale where at least one payment comes after the year of sale; gross profit percentage (gross profit / contract price, with a mortgage assumed over basis counted as a payment), the part of each year's payments that is taxable gain, section 1245 recapture in the year of sale, and where the gain goes (Schedule D short or long term, or Form 4797 lines 4 and 10, recapture on 13). Use whenever someone sold property in 2025 or earlier and got or is getting payments over time.
license: Apache-2.0
metadata:
  display_name: "Form 6252"
---
# Form 6252: installment sale income

Beta. Not tax advice. All arithmetic in `calc/form_6252.py`; amounts in `rules/2025/constants.json`.

## When
- A sale with at least one payment received after the year of sale. Not for inventory, dealer sales, stock or securities traded on an established market, or a loss. Electing out means reporting the full gain in the year of sale (no Form 6252).
- File it for the year of sale and every later year a payment is received.

## Part I (year of sale)
- Line 5 selling price; line 6 mortgages and debts the buyer assumes or takes subject to (not new debt); line 7 = 5 − 6.
- Lines 8-11: cost or basis, depreciation, adjusted basis; line 12 = section 1245/1250 recapture (from Form 4797 Part III), taxed in full in the year of sale; line 13 = 11 + 12 + selling expenses.
- Line 14 = gross profit (5 − 13); line 15 = gain excluded on a main home; line 16 = 14 − 15; line 17 = mortgage over basis (6 − 13 if positive); line 18 = contract price (7 + 17); line 19 = gross profit percentage (16 / 18, 4 decimals).
- Line 20 = line 17 (mortgage over basis, treated as a payment in the year of sale); line 21 = payments received this year excluding interest; line 22 = 20 + 21 (later years: line 21 only).

## Part II (each year)
- Line 23 = payments received in prior years; line 24 = installment sale income = line 22 × line 19; line 25 = the part that is ordinary income under sections 1252/1254/1255 (not built, 0); line 26 = 24 − 25 → Schedule D (short or long term), or Form 4797 (line 4 for section 1231 property held more than a year, line 10 otherwise).
- Part III (related party, the year of sale and 2 years after): a second disposition by the related buyer brings in more gain (lines 30-37) unless an exception applies (line 29).

## Section 1245 recapture
In the year of sale, the recapture is the smaller of the depreciation and the gain; it is added to basis for the gross profit percentage and goes to Form 4797 line 13 in full.

## Refers out
Contingent payment sales, section 1250 property with depreciation (unrecaptured gain on installment payments), related-party sales of depreciable property (section 453(g)), interest on deferred tax over $5 million (section 453A), the pledge rule, dispositions of installment obligations, repossessions, like-kind exchanges, reduced selling prices, sections 1252/1254/1255.

## Files
`calc/form_6252.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
