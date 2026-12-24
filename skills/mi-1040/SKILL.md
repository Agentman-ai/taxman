---
name: mi-1040
description: Michigan resident income tax return (Form MI-1040) for tax year 2025, for a full-year Michigan resident - federal AGI with Schedule 1 (other states' bond interest and the self-employment tax deduction added; Social Security, military pensions, U.S. obligation interest, state refunds and MESP contributions subtracted), the deduction by birth year (Michigan Standard Deduction or Form 4884 retirement subtraction, whichever is larger), exemptions, the 4.25% tax, the credit for tax paid to another state, use tax, the 30% earned income credit, the homestead property tax credit for owners and renters (MI-1040CR) and Schedule W withholding, with the Department of Treasury's PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Michigan all year.
license: Apache-2.0
metadata:
  display_name: "Michigan Form MI-1040"
---
# Michigan Form MI-1040 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/mi_1040.py`; every amount in `rules/2025/constants.json` with its source in the 2025 MI-1040 book. The Department of Treasury's 2025 MI-1040, Schedule 1, Schedule W, Form 4884 and MI-1040CR and their field maps are in `forms/2025/`; `calc/fill_mi.py` fills them.

## When it runs
`taxman prepare` adds the Michigan return when `facts.json` has a `michigan` block or a Michigan address. The result is `result-mi.json` and `return-mi-packet.pdf`; `taxman review` adds a `michigan` section. Tax year 2025 only. When the facts also have a New York nonresident return (`new_york.residency: nonresident`), Taxman prepares it first and line 18 uses its New York income and tax.

## The return
- **Income (lines 10-14, Schedule 1):** federal AGI, plus other states' bond interest and the federal deduction for self-employment tax; less U.S. obligation interest, military and railroad retirement, taxable Social Security, active duty pay, state refunds, and Michigan 529, MiABLE and MET contributions.
- **Deduction by birth year (Schedule 1 lines 24-28, Form 4884), based on the older spouse.** Taxman works out each option the book allows and uses the largest:
  - born before 1946, or a Michigan police, fire or county corrections retiree of any age: all public benefits plus private benefits up to $65,897 ($131,794 joint); before 1946 also the senior investment income deduction;
  - born 1946-1952: the Tier 2 Michigan Standard Deduction, $20,000 ($40,000 joint);
  - born 1953 through January 1, 1959: the Tier 3 Michigan Standard Deduction, the same amount less Social Security and personal exemptions;
  - born before 1967: up to $49,423 ($98,846 joint) of retirement benefits (Form 4884 Section D);
  - pensions from jobs outside Social Security: Sections B and C, or $15,000 more on the standard deduction.
- **Exemptions (line 15):** $5,800 each, $3,400 for each deaf, blind or disabled person, $500 for a disabled veteran.
- **Tax (line 17):** 4.25%. There is no head of household status; heads of household file as single.
- **Credit for other states (line 18):** the lesser of the tax paid there and the Michigan tax times the share of income taxed there. Not for wages from Illinois, Indiana, Kentucky, Minnesota, Ohio or Wisconsin, which only Michigan taxes.
- **Homestead property tax credit (MI-1040CR):** for owners (taxable value up to $165,400) and renters (23% of rent) with household resources of $71,500 or less, up to $1,900, including the alternate credit for renters 65 and older.
- **Earned income credit (line 28):** 30% of the federal credit.
- **Payments:** Schedule W, estimated payments; refund or amount due.

## Asks the person
W-2 boxes 15-17; school district; the kind of each pension; home ownership or rent and untaxed household income (for the property tax credit); Michigan bond interest; other states' tax; use tax. See `questions.json`.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Schedule NR); homeowners who moved during the year, special housing, and separate returns on the MI-1040CR; MI-1040CR-2 (veterans and blind homeowners), the home heating credit (MI-1040CR-7) and farmland credit; benefits based on a deceased spouse (Form 4884 Part 2); gains needing the MI-1040D; assets placed in service in 2025 (Michigan's own depreciation under Public Act 24 of 2025); partnership and S corporation income; net operating losses; city income tax returns (Detroit and others).
