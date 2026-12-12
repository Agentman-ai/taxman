# Provenance: taxman-cross-check, tax year 2025 (final)
- Form 1040 arithmetic (`rules/2025/identities.json`): the instruction printed on each line of the 2025 Form 1040 (irs.gov/pub/irs-pdf/f1040.pdf), read from the IRS PDF in `irs-forms/forms/2025/f1040--2025.pdf`: line 1z, 9, 11a, 14, 15, 18, 21, 22, 24, 25d, 32, 33, 34, 37 (with the estimated tax penalty on line 38 allowed inside line 37).
- Document totals: the same checks `taxman review` runs on a Taxman return (`trace` in the engine's review.py).
- Design choices: $1 tolerance for rounding; when an early line differs from Taxman's figure, computed totals after it are marked as following from it and aren't asked separately.
- Checked: integration tests on benchmark households with planted errors (evals/2025/integration/test_cross_check.py).
