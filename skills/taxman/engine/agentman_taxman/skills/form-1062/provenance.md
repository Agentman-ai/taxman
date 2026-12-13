# Provenance: form-1062, tax year 2026 (draft)
Form 1062 (Rev. December 2026, draft at irs.gov/pub/irs-dft, created 7/16/26): Parts I-III, lines 1-15.
Instructions for Form 1062 (draft): Purpose of Form, Definitions (qualified farmland property, qualified farmer, section 1062 covenant, net income tax liability), lines 2, 4a-4d, 7-15, Schedule A lines 9-13 and the partner / shareholder rule (K-1 code ZZ), acceleration.
Schedule 3 (Form 1040) (2026 draft) line 13e; Form 1040 (2026 draft) lines 24b and 24c. IRC 1062 (P.L. 119-21).
Checked: 3 unit tests (installment, credits refigured against the lower tax, qualification questions) and evals/2026/test_law_2026.py (MFJ, $250,000 farmland gain, worked by hand).
Modeling choices: line 9 removes the gain from net capital gain as well as taxable income (the gain is long-term: 10 years of farm use); credits are refigured in the form's order against line 11.
