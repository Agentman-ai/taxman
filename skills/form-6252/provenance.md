# Provenance: form-6252, tax year 2025 (final)
- **Form 6252 (2025):** irs.gov/pub/irs-prior/f6252--2025.pdf: lines 1-37 (Part I gross profit and contract price, Part II installment sale income, Part III related party).
- **2025 Instructions for Form 6252:** irs.gov/pub/irs-prior/i6252--2025.pdf: who files, what doesn't qualify (inventory, dealers, publicly traded stock), lines 5-22 (mortgage assumed, excess over basis as a payment, recapture added to basis on line 12), line 24 and where it goes (Schedule D, Form 4797 lines 4 and 10, line 13 for recapture), the section 453A and pledge rules, related-party rules.
- **Publication 537 (2025), Installment Sales:** examples used in tests: gross profit percentage (25%), mortgage assumed (50%), mortgage over basis (100% with the deemed payment), the Adrian related-party resale example (500,000 sale at 50%; resale for 500,000 gives 200,000 of income in 2025, for 400,000 gives 150,000), and the depreciation recapture example.

Read through text extractions on 2026-12-05.

Checked: 7 unit tests from those examples plus section 1245 recapture (6,000 recapture, 333 installment gain). Pipeline household `single-land-installment-sale-6252`: 60% gross profit percentage, 30,000 long-term gain on Schedule D line 11; AGI and taxable income match PolicyEngine-US exactly.
