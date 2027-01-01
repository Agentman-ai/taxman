# Provenance: md-502, tax year 2025 (final)
- Lines, rates, brackets, worksheets, counties, towns and addresses: 2025 Maryland State and Local Tax Forms and Instructions (resident booklet) and Forms 502, 502B, 502CG, 502CR, 502R, 502SU and PV, Comptroller of Maryland, marylandcomptroller.gov.
- Line 17b when the federal limit on state and local taxes applies: property tax counts toward the limit first. That is the Comptroller's own example of a reasonable interpretation (What's New for the 2026 Tax Filing Season, KB0010023, services.marylandcomptroller.gov).
- Later law: House Bill 926 of 2026 would have cut 2025 itemized deductions by property tax. It didn't pass (mgaleg.maryland.gov, 2026 session), so nothing changes.
- Tax Table: the formula in state_tax() was compared with all 2,000 rows printed in the booklet, and the county table's formula with Anne Arundel's rows under $50,000, with no differences.
- Design choices: for the two-income subtraction, each spouse keeps their own wages, pensions and business profit, and everything else is split in half, unless lower_spouse_maryland_income is given. An unidentified pension is taxed in full until its kind is known. Form 502CR Part A takes New York taxable income times its income percentage as the income taxed by both states, as the note on its line 2 asks.
- PDFs: the Comptroller's 2025 fill-in forms, SHA-256 in forms/2025/maps.json.
- Checked: the booklet's own example (the Jones family's $7,200 exemption adjustment), other tests worked by hand, and filled forms read back and rendered by eye.
