---
name: form-7206
description: Self-employed health insurance deduction (Form 7206, 2025). Limits health, dental, vision and qualified long-term care premiums to business profit less the deductible half of SE tax and retirement contributions, and excludes months an employer-subsidized plan was available; with a Schedule SE optional method, uses Schedule SE line 4b in place of profit. Use when a self-employed person paid their own health insurance.
license: Apache-2.0
metadata:
  display_name: "Form 7206"
---
# Form 7206: self-employed health insurance

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/form_7206.py`. Run once per business under which the plan is established.

1. Premiums for months with no employer-subsidized plan available (yours, spouse's, dependent's or child under 27's employer), plus long-term care premiums up to the 2025 age limits.
2. Limit: net profit, less this business's share of the deductible SE tax, less retirement contributions for it.
3. With a Schedule SE optional method, lines 4 and 5 use Schedule SE Part I line 4b instead of net profit (2025 Form 7206, footnote to lines 4-5), so the deduction can be more than the profit.
4. The smaller amount goes to Schedule 1 line 17. Those premiums can't also go on Schedule A.

## Asks the person
Which months, if any, an employer-subsidized plan was available.

## Refers out (not built)
S corporation shareholders, an optional method with more than one self-employment business (splitting line 4b), the foreign earned income exclusion, and Marketplace coverage with the premium tax credit (needs the joint calculation in Pub. 974).
