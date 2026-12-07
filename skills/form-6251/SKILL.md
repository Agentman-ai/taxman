---
name: form-6251
description: Alternative minimum tax (Form 6251, 2025). Runs on every return - adds back the standard deduction or state and local taxes, the senior deduction, incentive stock option spreads and private activity bond interest, the investment interest, depletion, NOL/ATNOLD, estate K-1 and depreciation adjustments, applies the 2025 exemption and phase-out, the 26%/28% rates and the capital gain rates in Part III and the Form 2555 Foreign Earned Income Tax Worksheet for line 7, and gives Schedule 2 line 2. Use on every return; most households owe nothing.
license: Apache-2.0
metadata:
  display_name: "Form 6251"
---
# Form 6251: alternative minimum tax

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/form_6251.py`.

1. Start: AGI minus deductions other than the senior deduction (lines 1a, 1b).
2. Add back the standard deduction, or Schedule A line 7 taxes if itemizing (2a); private activity bond interest (2g); the spread on incentive stock options exercised and held (2i). Subtract a state tax refund included in income (2b).
3. Exemption $88,100 single/head of household, $137,000 joint, $68,500 separate, less 25% of income over $626,350 ($1,252,700 joint).
4. 26% up to $239,100 ($119,550 separate), 28% above (less $4,782 / $2,391). With qualified dividends or capital gains, Part III keeps the 0/15/20% rates; when the regular tax used the Schedule D Tax Worksheet, lines 13, 15, 20 and 27 come from it and lines 35-37 tax unrecaptured section 1250 gain (Schedule D line 19) at 25%.
5. AMT = tentative minimum tax minus regular tax (line 16). Goes to Schedule 2 line 2.
6. With Form 2555, line 7 comes from the Foreign Earned Income Tax Worksheet in the Form 6251 instructions: line 1 = Form 6251 line 6; 2a = Form 2555 lines 45 and 50; 2c = 2a less disallowed deductions; line 4 = 26%/28% tax on lines 1 + 2c, or with qualified dividends or gains Part III on line 3 (AMT capital gain excess, QDCG line 4 over line 6, taken off the gain and then the dividends for lines 13-15; lines 20 and 27 from the regular worksheet's line 5); line 5 = 26%/28% tax on 2c; line 7 = 4 − 5. When the regular tax used the Schedule D Tax Worksheet, the AMT capital gain excess is that worksheet's line 10 less Form 6251 line 6; it comes off worksheet line 9, then line 6, and off Schedule D line 19 before Part III lines 13-15 (line 15 capped at the reduced line 10); lines 20 and 27 are the regular worksheet's lines 14 and 21.
7. Adjustments built: 2c investment interest (regular Form 4952 line 8 less the AMT Form 4952 line 8, where private activity bond interest is investment income); 2d depletion (no more than the AMT adjusted basis at year end, except independent producers' percentage depletion); 2e the NOL deduction added back; 2f the ATNOLD, at most 90% of AMTI figured without it; 2j estates and trusts (K-1 1041 box 12 code A); 2l depreciation (from form-4562).
8. With Schedule J, line 10 uses the tax figured without Schedule J (the pipeline passes it).

## Asks the person
Did you exercise incentive stock options in 2025 and still hold the shares at year end? Any private activity bond interest (1099-INT box 9, 1099-DIV box 13)?

## Refers out (not built)
Depletion when the taxable-income limits apply, ATNOLs exempt from the 90% limit, passive activity, loss limitation and disposition adjustments, lines 2o-2t and 3, small business stock, the AMT foreign tax credit, Part III with 28% gain, and the prior-year minimum tax credit (Form 8801).
