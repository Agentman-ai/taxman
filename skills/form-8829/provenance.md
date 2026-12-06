# Provenance: form-8829, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1-44 and their arithmetic | 2025 Form 8829, irs.gov/pub/irs-prior/f8829--2025.pdf |
| Line 5 (24 hours × days available), line 8, columns (a)/(b) and the $800 electric bill example, line 10 (itemizers: deductible interest figured as on Schedule A; standard deduction: nothing), line 11 ($10,000 / $5,000 test; Line 11 Worksheet), line 16 ($15,000 paid, $12,000 deductible: $3,000), line 17, lines 25 and 31 (2024 lines 43 and 44), line 41 table and 2.564%, lines 43-44 | 2025 Instructions for Form 8829, irs.gov/pub/irs-prior/i8829--2025.pdf |
| Simplified method: $5, 300 square feet, Simplified Method Worksheet lines 1-5, line A = Schedule C line 29, election made each year | 2025 Instructions for Schedule C, line 30, irs.gov/pub/irs-prior/i1040sc--2025.pdf |
| Monthly averaging (no month over 300; under 15 days counts as 0), the daycare fraction, Rene's daycare example, the deduction-limit example | Pub. 587 (2025), irs.gov/publications/p587 |

All read through a text extraction (2026-12-05); the HTML page for the instructions already shows the 2026 edition, so the 2025 PDF was used. The Line 11 Worksheet was later read line by line from the same PDF (2026-12-05): lines 1-11 with 7b ($10,000 / $5,000), 7c ($40,000 / $20,000), 7d (MAGI $500,000 / $250,000 from line 4 of the State and Local Tax Deduction Worksheet) and the six-step Iteration Instructions; line 10 to line 11 column (a), line 11 to line 17 column (a).

Design choices: the business percentage is kept to two decimal places of a percent (Pub. 587 shows 34.25% and 17.12%), worked from the unrounded hours fraction; a daycare area's direct expenses are multiplied by the daycare share, as Pub. 587 does with Rene's painting ($500 × 34.25% = $171).

Checked: 11 unit tests. From Pub. 587: Rene (50% × 34.25% = 17.12%; line 24 1,584, painting 171, line 26 1,755), the stopped-June-24 variation (35.71%, 17.86%), the nap-room variation (20.55%), the deduction-limit example (limit 1,000, operating 800, depreciation 200 of 1,600 allowed, 1,400 carried to 2026), and Jay, Jessie and Guadalupe's averages (125, 150, 175 square feet). The rest are worked by hand from the form's lines. Two pipeline households (tax-benchmark) match PolicyEngine-US on AGI, SE tax, QBI and itemized deductions to the cent (PolicyEngine takes the net profit as an input, so line 30 itself is checked by hand).

Updated 2026-12-05: Line 11 Worksheet built (15 unit tests; 4 for the worksheet, worked by hand: 7d, 7c with the excess to line 17, an overall limit of 25,000 at MAGI 550,000 and the 10,000 floor at 600,000). One new pipeline household (`mfj-home-office-line-11-worksheet-salt-over-cap`, state income tax 45,000) matches PolicyEngine-US on itemized deductions and tax within cents.
