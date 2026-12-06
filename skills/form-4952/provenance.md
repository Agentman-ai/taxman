# Provenance: form-4952, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1-8 and their arithmetic; line 8 to Schedule A line 9 | 2025 Form 4952, irs.gov/pub/irs-pdf/f4952.pdf (draft created 5/28/25; same lines as the 2024 and 2026 forms) |
| Schedule D Tax Worksheet needed when Form 4952 line 4g has an amount; worksheet lines 3-4 are Form 4952 lines 4g and 4e | 2025 Instructions for Schedule D (Schedule D Tax Worksheet) |
| No line 5 investment expenses (miscellaneous itemized deductions not allowed) | 2025 Instructions for Schedule A |

The Instructions for Form 4952 (PDF and HTML) failed to fetch on 2026-12-05, so the lines were read from the form itself and the Schedule D instructions.

Checked: 5 unit tests worked by hand from the form's lines (for example 12,000 of interest with 5,000 on line 4c: 5,000 deducted, 7,000 carried; electing "needed" puts 7,000 on line 4g). One pipeline household (`single-investment-interest-4952-election`): 12,000 paid, 3,000 interest income, 6,000 qualified dividends elected, 9,000 deducted, 3,000 carried. PolicyEngine-US deducts all 12,000 (it doesn't apply the Form 4952 limit federally), so that household's deduction, taxable income, tax and AMTI differences are explained, not compared as errors.
