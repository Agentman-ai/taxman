---
name: form-8995-a
description: Qualified business income deduction above the simplified-form threshold, tax year 2025 - Form 8995-A Parts II-IV. Applies the W-2 wage and property (UBIA) limit, the phase-in between $197,300 and $247,300 ($394,600-$494,600 joint), the specified service business applicable percentage (Schedule A), loss netting across businesses (Schedule C), and the income limitation. Use whenever taxable income before the QBI deduction is over $197,300 ($394,600 joint) and there is business, K-1 or REIT income.
license: Apache-2.0
metadata:
  display_name: "Form 8995-A"
---
# Form 8995-A: QBI deduction above the threshold

Beta. Not tax advice. All arithmetic in `calc/form_8995_a.py`; amounts in `rules/2025/constants.json`. Amounts keep cents, as the form does.

## The lines
- **Per business (Part II):** line 2 QBI (net profit less the deductible part of SE tax, SE health insurance and retirement contributions); 3 = 20%; 4 W-2 wages, 5 = 50%, 6 = 25%; 7 UBIA, 8 = 2.5%; 9 = 6 + 8; 10 = the larger of 5 and 9; 11 = the smaller of 3 and 10.
- **Phase-in (Part III):** when taxable income is over the threshold but not more than $50,000 ($100,000 joint) above it and line 10 is less than line 3: line 26 = line 3 − (line 3 − line 10) × (taxable income over the threshold ÷ the range); line 13 = the larger of 11 and 26. Above the range, line 13 = line 11.
- **Specified service businesses (Schedule A):** in the range, QBI, W-2 wages and UBIA are multiplied by the applicable percentage (100% − the share of the range used); above it the business gets nothing.
- **Losses (Schedule C):** a business loss and a prior-year QBI loss are apportioned to the businesses with positive QBI in proportion to their QBI; a net loss carries forward.
- **Part IV:** line 27 total + 20% of REIT dividends (lines 28-31) = 32; income limit 20% × (taxable income − net capital gain and qualified dividends) = 36; line 39 = the smaller → Form 1040 line 13a.

## How it runs
`run({filing_status, taxable_income_before_qbi, net_capital_gain_plus_qualified_dividends, businesses: [{name, net_profit, deductible_se_tax, self_employed_health_insurance, retirement_contributions, w2_wages, ubia, specified_service}], qbi_loss_carryforward, reit_dividends}, 2025)`. The pipeline uses it instead of form-8995 when taxable income before the deduction is over the threshold. It asks for W-2 wages, UBIA and whether the business is a specified service business when they're missing.

## Refers out
Aggregation (Schedule B), patrons of cooperatives (Schedule D, DPAD on line 38), publicly traded partnership income.

## Files
`calc/form_8995_a.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
