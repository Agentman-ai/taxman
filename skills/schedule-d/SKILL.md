---
name: schedule-d
description: Capital gains and losses (Schedule D with Form 8949, 2025). Sorts each sale into its Form 8949 box, figures wash sale adjustments from purchases (Pub. 550) and the Form 8949 adjustment codes (B, D, E, L, M, N, O, T, W), nets short- and long-term results, applies the $3,000 loss limit and carryovers, and gives 1040 line 7a and the net capital gain the tax computation needs. Takes Form 4797 gains on line 11, Form 6252 installment gains and Form 6781 section 1256 gains on lines 4 and 11, and figures unrecaptured section 1250 gain (line 19). Use whenever the household sold stock, funds, digital assets or other capital assets, has a loss carryover, or received capital gain distributions.
license: Apache-2.0
metadata:
  display_name: "Schedule D"
---
# Schedule D and Form 8949: capital gains and losses

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

## What it does
1. Each sale from a 1099-B, 1099-DA or the person's own records becomes a fact row (description, dates, proceeds, cost, whether the broker reported cost to the IRS, wash sale amount).
2. Holding period: long term when sold after the one-year anniversary; inherited property is always long term; "various" dates use the broker's term or ask.
3. Box: A/B/C (short, 1099-B reported cost / not reported / no statement), G/H/I (same for 1099-DA), D/E/F and J/K/L for long term.
4. Box A and D sales with no adjustment go as totals on lines 1a and 8a; everything else is listed on Form 8949.
5. Lines 1a-7 (short), 8a-15 (long, including capital gain distributions on line 13 and carryovers on 6 and 14), 16 net, 21 loss allowed ($3,000; $1,500 married filing separately).
6. If only capital gain distributions exist, Schedule D is not required: the amount goes on 1040 line 7a with the box checked.
7. Line 11 takes the Form 4797 gain (form-4797 line 7, or line 9 after the 5-year lookback). Line 19: when lines 15 and 16 are both gains, finishes the Unrecaptured Section 1250 Gain Worksheet (lines 10-18; lines 1-9 come from form-4797), reducing it by a short-term loss on line 7 and the long-term carryover.
8. Gives: `form_1040.capital_gain` (line 7a), `schedule_d.net_capital_gain_for_tax` (smaller of lines 15 and 16 when both are gains), lines 15, 16, 18 and 19 for the Schedule D Tax Worksheet, and lines 7, 15, 21 for next year's carryover.
9. Adjustment codes (column (f), sorted, column (g) amount): B (wrong basis on the 1099-B: corrected basis), D (market discount: the accrued market discount is ordinary interest, Market Discount Worksheet, unless already included each year), E (selling expenses or option premiums not reflected), L (nondeductible loss other than a wash sale), M (several transactions on one row), N (nominee), O (other), T (wrong term on the 1099-B: the box follows the correct term), W (wash sale). The market discount interest goes to Schedule B (`schedule_b.market_discount_interest`).
10. `wash_sale(sold, purchases)`: Pub. 550 rules: a loss is disallowed to the extent substantially identical shares were bought within 30 days before or after; shares are matched in the order bought; the disallowed loss is added to the replacement shares' basis and their holding period includes the sold shares'; an IRA purchase disallows the loss but adds no basis.
11. Line 4 takes Form 6781 lines 8, 11a and 13a and line 11 takes lines 9, 11b and 13b (form-6781: section 1256 contracts 40% short-term and 60% long-term, and straddles), as `form_6781_short` and `form_6781_long`.
12. `carryover_out()` runs the Capital Loss Carryover Worksheet once taxable income is known (1040 line 11 minus line 14, may be negative) and gives the 2026 short- and long-term carryovers.

All arithmetic is in `calc/schedule_d.py`. Never compute these numbers yourself.

## Refers out (not built)
Collectibles and small business stock (28% gain), unrecaptured section 1250 gain from fund statements, K-1s and installment sales (worksheet lines 4, 5, 10-12), gains marked ordinary, opportunity funds, contingent payment debt instruments, the other column (f) codes, gains from other forms (4684, 8824), and gains from K-1s.

## Asks the person
Holding period when dates say "various" and the broker gives no term; cost when not reported (otherwise the whole sale price is taxed).

## Files
- `rules/2025/constants.json` (loss limit, box table, supported codes) and `rules/2025/lines.json`, both final.
- `triggers.json`, `questions.json`, `tests/`, `provenance.md`.
