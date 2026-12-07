---
name: form-8995
description: Qualified business income deduction, simplified (Form 8995, 2025). Figures QBI per business after the deductible half of SE tax, SE health insurance and retirement contributions, adds REIT dividends, applies the 20% taxable income limit and carryforwards. Use when there is business income or section 199A dividends and taxable income before the deduction is at or below $197,300 ($394,600 joint).
license: Apache-2.0
metadata:
  display_name: "Form 8995"
---
# Form 8995: qualified business income deduction

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/form_8995.py`. Amounts keep cents, as on the form.

1. QBI per business = Schedule C net profit (or K-1 QBI from schedule-e: box 20 code Z / 1120-S box 17 code V, and rentals treated as a trade or business) less the business's share of the deductible half of SE tax (split by profit, or the share each row carries), the SE health insurance deduction and retirement contributions attributable to it.
2. 20% of total QBI (after any loss carried from last year), plus 20% of REIT dividends (1099-DIV box 5).
3. Limit: 20% of (taxable income before this deduction less qualified dividends and net capital gain).
4. The smaller goes to Form 1040 line 13a. Negative totals carry to next year.

## Known disagreement with the IRS test return
IRS e-file test scenario 12 uses Schedule C profit as QBI with no reductions (deduction 4,865.60). The 2025 instructions and Reg. 1.199A-3(b)(1)(vi) require the reductions (deduction 4,321.80). PolicyEngine-US agrees with this skill. The test scenario checks e-file transmission, not tax correctness.

## Refers out (not built)
Cooperative patrons and publicly traded partnership income. Taxable income over the threshold goes to form-8995-a.
