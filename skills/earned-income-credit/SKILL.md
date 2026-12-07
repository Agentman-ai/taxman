---
name: earned-income-credit
description: Earned income credit (Form 1040 line 27a, Schedule EIC, 2025) using the IRS EIC Table method, with the eligibility rules - valid SSNs, investment income limit $11,950, age 25-64 without a qualifying child, married filing separately only when living apart, and children counted by the dependents skill. Use on every return with earned income.
license: Apache-2.0
metadata:
  display_name: "Earned Income Credit"
---
# Earned income credit

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/earned_income_credit.py`.

1. Eligibility: SSN valid for work for you (and your spouse if joint); investment income $11,950 or less; not anyone's qualifying child; married filing separately only with a qualifying child and living apart from your spouse for the last 6 months; without a qualifying child, age 25 to 64 and main home in the U.S. over half the year.
2. Credit: looked up on earned income, and also on AGI when AGI is at or above the phase-out start; the smaller applies. The table method (each $50 band) reproduces the 88 printed 2025 EIC Table values checked in tests.
3. Earned income: wages plus self-employment profit less the deductible half of SE tax.

## Refers out (not built)
Form 8862 (credit reduced or disallowed in an earlier year), nontaxable combat pay election.
