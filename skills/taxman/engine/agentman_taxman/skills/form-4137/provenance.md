# Provenance: form-4137, tax year 2025 (final)
- **Form 4137 (2025)**: lines 1-13 (line 4 to Form 1040 line 1c; line 5 tips under $20; line 6 to Form 8959 line 2; line 7 $176,100; line 8 W-2 boxes 3 and 7 and RRTA tier 1; line 11 × 0.062; line 12 × 0.0145; line 13 to Schedule 2 line 5) and its instructions, read in full.
- **Schedule SE (2025)** line 8b (Form 4137 line 10).

Read through text extractions on 2026-12-05.

Checked: 2 unit tests (a basic case, and line 8 at and below the wage base). Pipeline household `single-server-unreported-tips-4137` (tax 459) matches PolicyEngine-US on AGI and taxable income; Schedule 2 line 7 is taken out of PolicyEngine's SE tax comparison, which then matches (0).
