---
name: form-1062
description: Section 1062 election (Form 1062, Rev. December 2026, with Schedule A) for 2026 on - pays the net income tax on gain from selling qualified farmland to a qualified farmer in four equal annual installments. Figures the tax with and without the gain, the deferred liability (Schedule 3 line 13e) and the first 25% installment (Form 1040 line 24b). Use when someone sold farmland to a farmer under a 10-year farming covenant.
license: Apache-2.0
metadata:
  display_name: "Form 1062"
---
# Form 1062: section 1062 installments on a farmland sale

Beta. Not tax advice. Logic in `calc/form_1062.py`; rules in `rules/2026/constants.json` (draft). Section 1062 applies to tax years beginning after July 4, 2025, so there are no 2025 rules.

## Who qualifies (Schedule A, per sale)
- The land was used as a farm, or leased to a qualified farmer, for substantially all of the 10 years before the sale.
- The buyer is an individual actively engaged in farming (a qualified farmer).
- The land is under a section 1062 covenant: farming only for the 10 years after the sale. Attach a copy.
- A partner or S corporation shareholder enters only line 13, their share of the gain from the K-1 (code ZZ).
Any "no" means the election isn't available for that sale; a missing answer is asked.

## Lines
1. **Part I:** line 1 = Form 1040 line 16; line 2 = Schedule 2 line 1z; credits 4a foreign tax credit, 4b Schedule 3 line 8 less lines 1, 6a and 6b, 4c general business credits, 4d other subpart A/B/D credits (the child tax credit and credit for other dependents); line 5 = net income tax.
2. **Part II:** line 7 = the elected gain (Schedule A line 13 totals); line 8 = taxable income without it; line 9 = the tax refigured on line 8, with the gain also taken out of net capital gain; credits refigured against the lower tax, in the form's order; line 13.
3. **Part III:** line 14 = line 5 - line 13, to Schedule 3 line 13e (a payment); line 15 = 25% of line 14, to Form 1040 line 24b. Line 24c = 24a + 24b.
The other three installments are due with the next three returns. The 3.8% net investment income tax and other Schedule 2 Part II taxes aren't deferred.

## Facts
`farmland_sales [{description, date_sold, gross_proceeds, net_sales_price, unadjusted_basis, adjusted_basis (or k1_share_gain), farm_use_10_years, covenant_10_years, buyer_qualified_farmer, elect}]`. The sale itself is also a Schedule D / Form 4797 row as usual.

## Gives
`schedule_3.line_13e` (line 14), `form_1040.line_24b` (line 15), `remaining_installments`, a note.
