---
name: form-8959
description: Additional Medicare Tax (Form 8959, 2025) - 0.9% on Medicare wages and self-employment income above $200,000 ($250,000 joint, $125,000 separate), with the withholding reconciliation that credits the extra 0.9% employers withheld. Line 18 to Schedule 2 line 11; line 24 to Form 1040 line 25c. Use when wages (W-2 box 5) plus self-employment earnings could pass the threshold.
license: Apache-2.0
metadata:
  display_name: "Form 8959"
---
# Form 8959: Additional Medicare Tax

Beta. Not tax advice. All arithmetic is in `calc/form_8959.py`; amounts in `rules/2025/constants.json`.

Threshold (not indexed): married filing jointly $250,000; married filing separately $125,000; single, head of household or qualifying surviving spouse $200,000. Rate 0.9%.

## Part I: Medicare wages
- **Line 1**: W-2 box 5, all W-2s (both spouses on a joint return).
- **Line 2**: unreported tips (form-4137 line 6). **Line 3**: wages from Form 8919 line 6 (form-8919).
- **Line 4** = lines 1-3. **Line 6** = line 4 − threshold (not below 0). **Line 7** = 0.9% × line 6.

## Part II: self-employment income
- **Line 8**: Schedule SE line 6 (both spouses' on a joint return); a loss counts as 0.
- **Line 11** = threshold − line 4 (not below 0), so wages use up the threshold first. **Line 12** = line 8 − line 11 (not below 0). **Line 13** = 0.9% × line 12.

## Part IV and V
- **Line 18** = lines 7 + 13 + 17 → Schedule 2 line 11.
- **Line 19**: W-2 box 6. **Line 21** = 1.45% × line 1 (regular Medicare withholding). **Line 22** = line 19 − line 21 (not below 0): the extra 0.9% employers withheld on pay over $200,000.
- **Line 24** → Form 1040 line 25c, with federal income tax withholding.

Employers withhold on pay over $200,000 per employee whatever the filing status, so a couple can owe more than was withheld (two earners each under $200,000) or have withheld more than they owe (one earner over $200,000 on a joint return under $250,000). The reconciliation handles both.

## Asks the person
- W-2 box 5 and box 6 when box 5 isn't given and wages could be near the threshold. Box 5 includes 401(k) deferrals, so it can be higher than box 1. The skill asks when wages + self-employment income + $34,750 per W-2 earner (the 2025 maximum 401(k) deferral with the age 60-63 catch-up) could pass the threshold.

## Refers out
- Railroad retirement (RRTA) compensation (Part III).
