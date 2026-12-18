---
name: il-1040
description: Illinois resident income tax return (Form IL-1040) for tax year 2025, for a full-year Illinois resident - federal AGI plus federally tax-exempt interest, less federally taxed Social Security and retirement income (Illinois doesn't tax them), the Illinois refund, U.S. obligation interest and Bright Start/Bright Directions and ABLE contributions (Schedule M), the $2,850 exemptions (with the 65-or-older and blind amounts and the income limits), the 4.95% tax, the credit for tax paid to another state (Schedule CR, fed by a New York nonresident return), the property tax and K-12 education credits (Schedule ICR), use tax, withholding (Schedule IL-WIT), and the refundable Illinois EITC and child tax credit (Schedule IL-E/EITC), with the Department's PDFs filled. Use whenever someone files a 2025 federal return with Taxman and lived in Illinois all year.
license: Apache-2.0
metadata:
  display_name: "Illinois Form IL-1040"
---
# Illinois Form IL-1040 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/il_1040.py`; every amount in `rules/2025/constants.json` with its source in the 2025 IL-1040 instructions and schedule instructions. The Illinois Department of Revenue's fillable PDFs (IL-1040, Schedules M, ICR, IL-E/EITC, CR, IL-WIT) and their field maps are in `forms/2025/`; `calc/fill_il.py` fills them.

## When it runs
`taxman prepare` adds the Illinois return when `facts.json` has an `illinois` block or an Illinois address. The result is `result-il.json` and `return-il-packet.pdf`; `taxman review` adds an `illinois` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and Schedule CR uses its New York income and tax.

## The return
- **Income (lines 1-4):** federal AGI (Form 1040 line 11) plus federally tax-exempt interest and dividends (line 2a). Schedule M additions are rare for this scope and aren't figured.
- **Subtractions (lines 5-7):** federally taxed Social Security and retirement income (Form 1040 lines 4b, 5b and 6b); an Illinois income tax refund included in federal income; Schedule M: U.S. Treasury and agency interest (1099-INT box 3, and fund dividends you give), Bright Start, Bright Directions and College Illinois contributions and Illinois ABLE contributions (each up to $10,000, $20,000 on a joint return), and other states' refunds included federally.
- **Exemptions (line 10):** $2,850 each for you and your spouse (the line 10a chart when someone can claim you), $1,000 more for 65 or older and for legally blind, and $2,850 per dependent (Schedule IL-E/EITC). None with federal AGI over $250,000 ($500,000 joint).
- **Tax (lines 11-14):** 4.95% of net income.
- **Credits (lines 15-18):** tax paid to another state (Schedule CR: the lesser of the other state's tax and the Illinois tax times the share of income taxed there, three decimals; Iowa, Kentucky, Michigan and Wisconsin wages are covered by reciprocity and get none); Schedule ICR: 5% of property tax paid on the main home and the K-12 education expense credit (25% above $250, up to $750), both lost over the income limits. Credits can't exceed the tax.
- **Use tax (line 21):** your figure, 0, or the Department's table by AGI. The line can't be blank.
- **Payments (lines 25-31):** Illinois withholding from W-2s with box 15 IL (Schedule IL-WIT), estimated payments, the Illinois EITC (20% of the federal EIC) and the child tax credit (40% of the Illinois EITC with a dependent child under 12 at year end), both refundable.
- **Refund or amount owed (lines 32-41)**, with the mailing address in the checklist.

## Asks the person
W-2 boxes 15-17; property tax paid on the main home in 2025 (the 2024 bill) and any business portion; K-12 tuition, book and lab fees per student; Bright Start, Bright Directions and ABLE contributions; tax paid to another state; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Schedule NR); partnership, S corporation, estate and trust items (Schedules K-1-P and K-1-T); Schedule 1299-C credits; military pay; interest on the Illinois obligations on Schedule M Line 34; assets placed in service in 2025 (Form IL-4562 bonus depreciation addback); the expanded Illinois EITC for ITIN filers and filers 18 or older without a qualifying child (worksheet on Schedule IL-E/EITC; Taxman notes it when it may apply); estimated tax penalty (Form IL-2210); the volunteer emergency worker credit.
