---
name: taxman-cross-check
description: Cross-check a federal return that was already filed or prepared by someone else (a CPA, a firm, other software) against the person's own documents - the return's own arithmetic, its figures against the W-2s, 1099s and payments, Taxman's computation from the same documents, the page 1 answers and last year's carryovers - and turn every difference into a plain question for the preparer. Use when someone wants a second pair of eyes on a return, asks "is my preparer's return right?", or wants to check a return before signing it. Tax year 2025.
license: Apache-2.0
metadata:
  display_name: "Taxman Cross-Check"
---
# Cross-check a filed return

Beta. Not tax advice. A difference isn't necessarily an error: the preparer may have information or a reason Taxman doesn't. The output is questions to ask, not corrections to file.

## What it checks
1. **The return's own arithmetic:** each Form 1040 total against the lines it adds up, as printed on the form (`rules/<year>/identities.json`).
2. **The documents:** the return's wages, withholding, interest, dividends, retirement distributions, Social Security and estimated payments against the person's W-2s, 1099s and payment records.
3. **Taxman's computation** from the same documents, line by line, on Form 1040 and on any schedule lines given. When an early line differs, the later totals that follow from it are marked as following, and only the early line becomes a question.
4. **Page 1 answers:** filing status, the digital asset answer, whether the main home was in the U.S., and the number of dependents, against what the person says.
5. **Carryovers:** amounts carried in from last year (capital losses, foreign tax, passive losses, credits) against last year's return.

Parts of the return Taxman doesn't cover (see `not_checked` in the output) can't be recomputed; differences on lines that depend on them may be fine, but checks 1, 2, 4 and 5 still apply.

## How to run it
1. Show the disclaimer first, as for any return.
2. **Intake from the source documents**, exactly as for preparing a return (`taxman-intake`), into `facts.json`. Include last year's carryovers out, if the person has last year's return: `prior_year: {tax, agi, carryovers_out: {capital_loss, foreign_tax, ...}}`.
3. **Transcribe the filed return** into `filed.json`, figures exactly as printed, nothing recomputed:
   ```json
   {"tax_year": 2025,
    "form_1040": {"1a": 98000, "1z": 98000, "2b": 420, "9": 98420, "11a": 98420, "11b": 98420, "12e": 15750, "14": 15750, "15": 82670, "25a": 9100, "25d": 9100},
    "schedules": {"schedule_b": {"2": 420}},
    "page1": {"filing_status": "single", "digital_assets": false, "main_home_in_us": true, "dependents": 0},
    "carryovers_in": {"capital_loss": 3000}}
   ```
   Every line printed on Form 1040 goes in `form_1040`, blank lines left out. Schedule lines are optional; add the ones the person or the preparer's figures raise questions about. Read the transcription back to the person before comparing.
4. **Run** `taxman compare facts.json filed.json --out taxman-out`. It writes `compare.json`.
5. **Report:** the `verdict`; each item in `questions`, in plain words, grouped by topic; the `not_checked` list (what Taxman couldn't recompute); and `taxman_summary` beside `filed_summary`. Suggest the person send the questions to the preparer. Don't tell them their return is wrong.

## Limits
Tax year 2025 only (returns for 2026 can't be filed yet). Taxman checks lines it can see: something left off the return entirely shows up only when it's in the person's documents. State returns aren't checked.
