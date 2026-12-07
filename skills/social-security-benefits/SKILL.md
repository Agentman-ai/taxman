---
name: social-security-benefits
description: Taxable Social Security and tier 1 railroad benefits (Form 1040 lines 6a-6d, 2025) using the Social Security Benefits Worksheet, including the married-filing-separately lived-apart and lived-together rules. Use whenever the household has an SSA-1099 or RRB-1099.
license: Apache-2.0
metadata:
  display_name: "Social Security Benefits"
---
# Social Security benefits

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/social_security_benefits.py` (worksheet lines 1-18).

1. Half the benefits, plus other income (1040 lines 1z, 2b, 3b, 4b, 5b, 7a, 8) and tax-exempt interest, less Schedule 1 adjustments (lines 11-20, 23, 25).
2. Base amount $25,000 ($32,000 joint; $25,000 if married filing separately and lived apart all year; $0 if lived together). Second tier $9,000 ($12,000 joint).
3. Taxable part is at most 85% of benefits.

Runs after every other income skill, because it needs their totals.

## Asks the person
Married filing separately: did you live apart from your spouse all year (line 6d)?

## Refers out (not built)
Lump-sum election for back benefits (Pub. 915), negative net benefits (repayments), and add-backs for excluded foreign, savings bond, adoption or Puerto Rico income.
