---
name: md-502
description: Maryland resident income tax return (Form 502) for tax year 2025, for a full-year Maryland resident, with the county tax for all 23 counties and Baltimore City - federal AGI with Maryland additions and subtractions (pension exclusion, military and public safety retirement, Social Security, child care, 529 plans, union dues, two-income couples), the standard deduction or federal itemized deductions less state income tax, exemptions, the 2025 tax brackets and 2% capital gain tax, and the earned income, poverty level, child, child care, senior, teacher, long-term care and other-state credits (Forms 502B, 502SU, 502R, 502CG, 502CR) - with the Comptroller's PDFs. Use whenever someone files a 2025 federal return with Taxman and lived in Maryland all year.
license: Apache-2.0
metadata:
  display_name: "Maryland Form 502"
---
# Maryland Form 502 (full-year resident), tax year 2025

Beta. Not tax advice. All arithmetic in `calc/md_502.py`; every amount in `rules/2025/constants.json`, county rates and town codes in `rules/2025/local.json`, each with its source. The Comptroller's PDFs and their field maps are in `forms/2025/`; `calc/fill_md.py` fills them.

## When it runs
`taxman prepare` adds the Maryland return when `facts.json` has a `maryland` block or a Maryland address. The result is `result-md.json` and `return-md-packet.pdf`; `taxman review` adds a `maryland` section. Tax year 2025 only. With a New York nonresident return in the facts, Form 502CR uses its figures.

## The return
- **Income:** federal AGI, so the federal deductions for tips, overtime, car loans and seniors don't lower Maryland tax. Additions: other states' bond interest, the state retirement pickup, and others by code.
- **Subtractions:** state tax refunds; child care costs; the pension exclusion ($41,200 a person less Social Security, at 65 or with a total disability); Social Security and railroad retirement; Form 502SU (U.S. interest and the exemptions it restores, military and public safety pensions, 529 and ABLE accounts, union dues, others by code); up to $1,200 for two-income couples.
- **Deduction:** $3,350 or $6,700, or the federal itemized deductions less state income tax and the phase-out over $200,000. Maryland allows itemizing only if the federal return itemizes. When that could pay, a note says by how much Maryland tax would fall; run again with `elect_to_itemize` and compare the two totals.
- **Tax:** the Tax Table or the 2025 schedules; 2% on capital gain when federal AGI is over $350,000 (Form 502CG); then the county tax. Anne Arundel taxes by brackets. Frederick applies one rate to the whole amount.
- **Credits:** earned income (state, county and refundable, including workers under 25 without children), poverty level, and Form 502CR: other states' tax, child care, teachers' tuition, long-term care insurance, seniors, student loan debt relief, and the refundable child tax credit.

## Refers out (says so, doesn't guess)
Part-year residents and nonresidents (Form 502 with Instruction 26, Form 505); spouses living in different counties; the earned income credit for ITIN filers; assets placed in service in 2025 (Form 500DM) unless you give the adjustment; Maryland Schedules K-1; business credits (Form 500CR, filed electronically only); Form 502CR Parts D and F to L; the retired ranger exclusion; tax preference items (502TP); interest on underpaid estimated tax (502UP).
