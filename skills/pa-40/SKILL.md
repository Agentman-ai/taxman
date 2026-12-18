---
name: pa-40
description: Pennsylvania resident income tax return (Form PA-40) for tax year 2025, for a full-year Pennsylvania resident - the eight income classes built from the federal facts with Pennsylvania's rules (box 16 compensation including 401(k) deferrals, early retirement payouts above contributions, interest without U.S. and Pennsylvania obligations, mutual fund capital gain distributions as dividends, every sale on its own without the wash-sale rule, each rental's net before passive limits, gambling winnings less wagers), no loss across classes or spouses, Schedule O deductions (529, ABLE, HSA, student loan interest), the 3.07% tax, the resident credit for tax paid to another state (Schedule G-L, fed by a New York nonresident return), Tax Forgiveness (Schedule SP), the child and dependent care credit (Schedule DC), use tax, and an estimate of the new Working Pennsylvanians Tax Credit, with the Department's PDFs filled. Use whenever someone files a 2025 federal return with Taxman and lived in Pennsylvania all year.
license: Apache-2.0
metadata:
  display_name: "Pennsylvania Form PA-40"
---
# Pennsylvania Form PA-40 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/pa_40.py`; every amount in `rules/2025/constants.json` with its source in the 2025 PA-40 instructions and schedule instructions. The Department of Revenue's fillable PDFs (PA-40, Schedules A, B, D, E, T, O, SP, DC, G-L) and their field maps are in `forms/2025/`; `calc/fill_pa.py` fills them (fields are mapped by position: some schedules' field names don't match their lines).

## When it runs
`taxman prepare` adds the Pennsylvania return when `facts.json` has a `pennsylvania` block or a Pennsylvania address. The result is `result-pa.json` and `return-pa-packet.pdf`; `taxman review` adds a `pennsylvania` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and Schedule G-L uses its New York income and tax.

## The return
- **Compensation (line 1):** W-2 box 16 for Pennsylvania W-2s (it includes 401(k) deferrals, which Pennsylvania taxes); box 5 for another state's W-2, with a note to reconcile. 1099-Rs: rollovers, death benefits, qualified Roth payouts, IRA payouts at 59½ or older and an eligible employer plan's payments after retiring aren't taxed; an early payout is compensation above the contributions already taxed.
- **Interest and dividends (lines 2-3, Schedules A and B):** federal amounts less U.S. obligations and Pennsylvania bonds, plus other states' bond interest; mutual fund capital gain distributions are dividends.
- **Gains (line 5, Schedule D):** each sale on its own, at proceeds less cost: no wash-sale rule, no $3,000 loss limit, no carryover. One schedule per spouse.
- **Rents (line 6, Schedule E):** each property's net before the federal passive-loss limits, three properties a schedule.
- **Gambling (line 8, Schedule T):** winnings less the cost of wagers, per spouse.
- **Losses:** a net loss on lines 4-6 is shown (oval filled) but not added; one spouse's loss doesn't reduce the other's income in a class (PA-40 IN, Lines 4-6).
- **Deductions (line 10, Schedule O):** 529 and PA ABLE contributions (up to $19,000 per beneficiary per contributor), HSA and MSA contributions and student loan interest (up to $2,500) allowed federally; each spouse's total limited to that spouse's income.
- **Tax (line 12):** 3.07% of line 11.
- **Credits:** resident credit (Schedule G-L: the lesser of the other state's tax and 3.07% of the income both taxed; reciprocal states IN, MD, NJ, OH, VA, WV give none on wages); Tax Forgiveness (Schedule SP: 100% up to $6,500 single or $13,000 married plus $9,500 per child, then 10 points less per $250); child and dependent care (Schedule DC: the federal Form 2441 line 9a credit, capped by the chart, refundable).
- **Use tax (line 25)**, payments, refund or amount due, refund donations.
- **Working Pennsylvanians Tax Credit:** 10% of the federal EIC, up to $805. The 2025 PA-40 has no line for it; the Department figures it from the federal return enclosed. Taxman reports the estimate and lists the federal return in the checklist.

## Asks the person
W-2 boxes 15-17; school district and code; retirement status and contributions behind early payouts; Pennsylvania bond interest and U.S. obligation dividends; 529 and ABLE contributions; tax paid to another state; gambling wagers; Tax Forgiveness eligibility income; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents; business and farm income (PA Schedules C and F with Pennsylvania's adjustments); partnership, S corporation, estate and trust income (PA Schedules RK-1, NRK-1, J); unreimbursed employee expenses (Schedule UE); sales of business property, installment sales and a home sale; rentals with personal use or short-term stays; assets placed in service in 2025 (no bonus depreciation); retirement distribution codes other than 1, 2, 4, 7, G, H, Q; active-duty military pay outside Pennsylvania; local earned income tax returns (filed with the local collector).
