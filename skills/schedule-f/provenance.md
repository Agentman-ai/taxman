# Provenance: schedule-f, tax year 2025 (final)
- **2025 Schedule F (Form 1040)** (irs.gov/pub/irs-prior/f1040sf--2025.pdf): items A-G, Part I lines 1a-9, Part II lines 10-34 and 36, Part III lines 37-50 (with the line 49 footnote), Part IV codes, the caution list of activities that belong on Schedule C or Form 4797.
- **2025 Instructions for Schedule F**: lines 4a/4b (program payments), 5a-5c (CCC loans), 6a-6d (crop insurance deferral), 8, line 34 (at-risk and passive first; individuals to Schedule 1 line 6 and Schedule SE line 1a; earned income credit; CRP payments to Schedule SE line 1b for social security recipients), line 36.

Read through text extractions on 2026-12-05.

Checked: 3 unit tests (cash method with resale livestock and a crop insurance deferral, accrual method including the line 49 footnote, a loss with the at-risk question, CRP). Pipeline household `single-farmer-schedule-f` (line 34 62,000, SE tax 8,760, QBI 8,374) matches PolicyEngine-US on AGI, SE tax and QBI to the cent (tax $2 tax-table difference).
