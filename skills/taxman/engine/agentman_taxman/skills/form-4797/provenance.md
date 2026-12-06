# Provenance: form-4797, tax year 2025 (final)
- **Line labels:** 2025 Form 4797, irs.gov/pub/irs-pdf/f4797.pdf. Covers lines 1a-18b and 19-32, and the line 26 rule that straight-line depreciation enters -0- on line 26g.
- **Instructions:** 2025 Instructions for Form 4797, irs.gov/instructions/i4797.
  - Building in Part III, land in Part I.
  - Part III for property held more than 1 year; Part II for 1 year or less.
  - Line 8: the 5-year lookback, with the $2,000 / $7,000 example used as a test.
  - Line 26: no section 1250 recapture for MACRS property.
  - Sale of a home used for business (section 121): refers out.
- **Unrecaptured Section 1250 Gain Worksheet lines 1-9:** 2025 Instructions for Schedule D, irs.gov/instructions/i1040sd.
- **Year-of-sale depreciation:** Pub. 946 (2025), Sale or Other Disposition Before the Recovery Period Ends (months in service, the month of sale counting as half).
- **Entire dispositions and passive losses:** 2025 Instructions for Form 8582, Dispositions.
- **Checked:**
  - 8 unit tests.
  - Two pipeline households. PolicyEngine-US matches the tax figured through the Schedule D Tax Worksheet within $0.08 and NIIT within $0.45, with unrecaptured section 1250 gain as an input.

Updated 2026-12-05: `open_account_repayment` disposition: the Form 7203 line 34 gain on S corporation open account debt is ordinary, Form 4797 (Instructions for Form 7203, line 34), entered in Part II line 10. Unit test added (9).

Updated 2026-12-05: lines 4, 10 and 13 take Form 6252 amounts (2025 Instructions for Form 4797, lines 4, 10 and 13; 2025 Instructions for Form 6252, line 24 and line 12). Unit test added (10).
