---
name: in-it40
description: Indiana resident income tax return (Form IT-40) for tax year 2025, for a full-year Indiana resident - federal AGI with Indiana add-backs and deductions (rent or home property tax, Social Security, military and civil service retirement, part of unemployment, U.S. interest), exemptions, the 3% state tax, the county tax for all 92 counties (CT-40), use tax, the elderly, earned income, Lake County, adoption, college, Indiana529 and other-state credits, and withholding (IN-W) - with the Department of Revenue's PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Indiana all year.
license: Apache-2.0
metadata:
  display_name: "Indiana Form IT-40"
---
# Indiana Form IT-40 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/in_it40.py`; every amount in `rules/2025/constants.json`, county rates in `rules/2025/counties.json`, each with its source. The Department of Revenue's PDFs and their field maps are in `forms/2025/`; `calc/fill_in.py` fills them.

## When it runs
`taxman prepare` adds the Indiana return when `facts.json` has an `indiana` block or an Indiana address. The result is `result-in.json` and `return-in-packet.pdf`; `taxman review` adds an `indiana` section. Tax year 2025 only. With a New York nonresident return in the facts, Schedule 6 uses its figures.

## The return
- **Income:** federal AGI, so the federal deductions for tips, overtime, car loans and seniors don't lower Indiana tax for 2025. Schedule 1 adds other states' bond interest and state income tax a business deducted.
- **Deductions (Schedule 2):** up to $3,000 of rent or $2,500 of property tax on the home; state refunds; U.S. interest; Social Security and railroad retirement; military pay and retirement; $1,000 per child in private school or homeschool; part of unemployment; civil service annuities up to $16,000 less Social Security.
- **Exemptions (Schedule 3):** $1,000 each; $1,500 more per child ($3,000 the first year); $1,000 if 65 or blind; $500 more at 65 with AGI under $40,000; $3,000 per adopted child.
- **Tax:** 3%, plus the county tax of the county lived in on January 1. Spouses from different counties are split on CT-40, with the dependents' exemptions at the higher rate.
- **Credits:** as listed above. For Lake County homeowners, Taxman compares the property tax deduction with the Lake County credit and uses the better one.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (IT-40PNR, IT-40RNR); assets placed in service in 2025 unless you give the add-back; net operating losses; K-1 modifications; household employers (IN-H); certified and business credits (IN-OCC, IN-EDGE).
