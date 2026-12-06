# Provenance: form-8814, tax year 2025 (final)
- **Form 8814 (2025):** irs.gov/pub/irs-prior/f8814--2025.pdf: lines 1a-15, the $2,700 base (line 5), $1,350 (line 13), $135 maximum (line 15), the condition list at the top.
- **2025 Instructions for Form 8814:** irs.gov/pub/irs-prior/i8814--2025.pdf: parent's election conditions (under 19 / under 24 full-time student; income under $13,500; no estimated payments, no applied overpayment, no withholding), which parent may elect, the January 1 birthday rule, lines 7-10 to 3 decimal places, where line 9/10/12 go, net investment income (Form 8960 line 7), the example (dividends and capital gain distributions, 78%/22% split, tax $135).
- **Amounts:** Rev. Proc. 2024-40, section 3.04 (2025: $1,350 / $2,700 / $13,500).

Read through text extractions on 2026-12-05.

Checked: 3 unit tests (the instructions' example; eligibility including the January 1 birthday and the student age limit; income at or below $2,700). Pipeline household `mfj-parents-elect-8814-child-dividends`: AGI 124,300 matches PolicyEngine-US exactly; the tax differs by $137.40, explained (PolicyEngine-US doesn't add the $135 Form 8814 tax, plus the tax table).
