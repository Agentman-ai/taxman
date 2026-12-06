# Provenance: form-8615, tax year 2025 (final)
- **Form 8615 (2025):** irs.gov/pub/irs-prior/f8615--2025.pdf: lines 1-18; $2,700 (line 2) and the child's itemized-deduction rule.
- **2025 Instructions for Form 8615:** irs.gov/pub/irs-prior/i8615--2025.pdf: who must file (ages, support test, full-time student, parent alive, not filing jointly), which parent's return to use, the Child's Unearned Income Worksheet and its examples (Amanda 2,800; Roger 2,700), line 2 for itemizers, Line 5 Worksheets #1-#3 and examples (Eleanor 15,900 / 2,850; Persimmon decimals to 3 places), lines 6-18 with other children, the capital gain worksheet on lines 9, 15 and 17.
- **Amounts:** Rev. Proc. 2024-40, section 3.04 ($1,350 / $2,700).
- **Child AMT exemption:** IRC 55(d)(4)(A)(iii) as amended by Pub. L. 115-97 section 12001 — suspended for 2018-2025; PolicyEngine-US agrees (no child exemption limit for 2025).

Read through text extractions on 2026-12-05.

Checked: 7 unit tests (the worksheet examples above, a hand-worked line 18 of 1,742, and a Worksheet #1 case of 1,095). Pipeline household `single-child-kiddie-tax-8615`: line 18 = 1,299 (parent 150,000 MFJ, tax 22,828); AGI, deduction and taxable income match PolicyEngine-US; the tax isn't compared (PolicyEngine-US models the parent's rate differently for a standalone child).
