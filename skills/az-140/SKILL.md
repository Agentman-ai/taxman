---
name: az-140
description: Arizona resident income tax return (Form 140) for tax year 2025, for a full-year Arizona resident - federal AGI less 25% of long-term gain on assets bought after 2011, Social Security, military retirement, part of government pensions, 529 contributions and the 2025 tips, overtime, car loan and senior deductions; exemptions; the standard deduction plus 34% of charitable gifts, or Arizona itemized deductions; the 2.5% tax; the dependent, family, excise and property tax credits; the gift credits (Forms 321, 322, 323, 352) and the credit for other states' tax (Form 309) - with the Department of Revenue's PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Arizona all year.
license: Apache-2.0
metadata:
  display_name: "Arizona Form 140"
---
# Arizona Form 140 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/az_140.py`; every amount in `rules/2025/constants.json` with its source. The Department of Revenue's PDFs and their field maps are in `forms/2025/`; `calc/fill_az.py` fills them.

## When it runs
`taxman prepare` adds the Arizona return when `facts.json` has an `arizona` block or an Arizona address. The result is `result-az.json` and `return-az-packet.pdf`; `taxman review` adds an `arizona` section. Tax year 2025 only. With a New York nonresident return in the facts, Form 309 uses its figures.

## The return
- **Additions:** other states' bond interest; nonqualified 529 withdrawals.
- **Subtractions:** 25% of net long-term gain on assets known to be bought after 2011 (an unknown date doesn't count); U.S. interest; up to $2,500 per person of U.S. or Arizona government pension; military retirement and pay; Social Security and railroad retirement; 529 and ABLE contributions; adoption expenses; long-term care premiums when not itemizing; and the federal tips, overtime, car loan interest and senior deductions (HB 4168 of 2026, retroactive to 2025).
- **Deduction:** the larger of Arizona itemized deductions (medical expenses in full, less gifts taken as credits) and the standard deduction plus 34% of gifts.
- **Tax:** 2.5%. **Credits:** dependents, family income tax, gifts with carryovers, other states' tax, excise tax, and property tax for people 65 or older or on SSI with household income of $5,500 or less.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (140PY, 140NR); how a separated couple splits community income; the small business return (140-SBI); K-1 adjustments; net operating losses; Form 348 and business credits; bonus depreciation on assets from before 2017. More than three gifts on one credit form need its Continuation Sheet by hand.
