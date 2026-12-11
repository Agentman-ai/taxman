# Tax year 2026 (draft)

Tax year 2026 is a **draft estimate** in the 2026.0.x releases: `taxman estimate facts.json` (with `"tax_year": 2026`).
No PDFs are filled and nothing can be filed until the IRS finalizes the 2026 forms (release 2026.1.0).

- **Rules:** every skill's `rules/2026/` file is marked `"status": "draft"`. [RULES-2026.md](RULES-2026.md) lists every value: its 2026 amount and source, or why it doesn't change, and the four forms not in the draft.
- **Sources:** Rev. Proc. 2025-32 (2026 inflation adjustments and OBBBA notes), Rev. Proc. 2025-19 (HSA), Rev. Proc. 2025-25 (premium tax credit), Notice 2025-67 (retirement), Notice 2026-10 and Announcement 2026-11 (mileage), Rev. Proc. 2026-15 (vehicles), SSA 2026 determinations, IRS quarterly interest rates, and the IRS 2026 draft forms and instructions at irs.gov/pub/irs-dft as of December 11, 2026.
- **Tax Table:** the engine's tax for every row of the draft 2026 Tax Table that could be read from the PDF (1,937 of 2,062 rows, all four filing statuses, 7,748 cells) matches the IRS figure.
- **Reference returns:** [reference/](reference) holds five returns covering the 2026 law changes, each worked by hand first; `test_reference_2026.py` states the arithmetic and checks the engine against it.

Run: `python -m pytest evals/2026`.
