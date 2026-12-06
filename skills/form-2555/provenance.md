# Provenance: form-2555, tax year 2025 (final)
- **2025 Instructions for Form 2555** (irs.gov/pub/irs-pdf/i2555.pdf, Sep 17, 2025): Who Qualifies (tax home, bona fide residence, physical presence 330 full days), the $130,000 exclusion, ACTC/EIC/foreign tax/IRA consequences, line 20 (30% rule), line 25, line 28 expenses, line 29b ($39,000, $106.85 a day, Notice 2025-16, the 276-day example $29,491), line 31 (the 140-day example), line 34 (self-employed skip 34-35), Part VIII line 44 and line 45, Part IX and the Housing Deduction Carryover Worksheet.
- **Form 2555 (2025)**: line 32 ($56.99 times days, $20,800 for 365), lines 35, 36, 37-43 and 46-50.
- **2025 Instructions for Form 1040**, Foreign Earned Income Tax Worksheet line 2a (lines 45 and 50); **Pub. 54** (2025): the 30% example (54,147 → 16,244) and the half-employer housing example.

Read through text extractions on 2026-12-05.

Checked: 7 unit tests (the line 29b and line 31 examples, the 30% rule, full-year cap, housing exclusion with half from the employer, the self-employed housing deduction, the qualification tests). Pipeline households `single-expat-wages-feie-2555` (tax 3,900) and `mfj-expats-housing-exclusion-child-2555` (AGI 75,560, tax 10,574, CTC 2,200, no ACTC) match PolicyEngine-US's section 911 worksheet exactly (cents of rounding on the second).
