# Provenance

## Sources
The IRS 2025 fillable PDFs, from https://www.irs.gov/pub/irs-prior/ (f1040, f1040s1, f1040s1a, f1040s2, f1040s3, f1040sa, f1040sb, f1040sc, f1040sd, f1040se, f1040sse, f1040s8, f8949, f4797, f7206, f8582, f8606, f8960, f8995; each file name ends --2025.pdf). They were downloaded December 6, 2026, and their sha256 hashes are in irs-forms/maps/2025/maps.json ("sources"). The PDFs and maps moved from irs-pdf-output to the irs-forms library skill on December 6, 2026. 40 more forms followed the same day, 38 from irs-prior and two revised less often from irs-pdf (f7203, Rev. 12-2022; f8582cr, Rev. 12-2024), saved under the --2025 names.

The current-year URLs (irs.gov/pub/irs-pdf/) already serve the 2026 forms. Those have different lines and field names, so the maps don't fit them.

## Method
1. Read every widget (name, page, rectangle) with pypdf. The forms carry no tooltips naming the lines.
2. Took each text field's line number from the nearest printed line number within 45 points to its left on the same row, using pdfplumber word positions.
3. Mapped the table forms (Schedules B, D, E and Form 8949) by row and column positions. Labeled the checkboxes from the text printed beside them.
4. Found the fields where the form prints the parentheses itself, from "(" characters at the field's left edge.
5. Hand-corrected four cases: the 1040's 2025 "tax year ending" field, the "3" text fields on lines 4c, 5c and 16, Schedule 2's inner line-3 box, and Schedule E line 26 (mislabeled "2").

## Checks
- Filled and rendered ATS scenario 12 and five households, and checked them by eye: 1040, Schedules 1, 2, A, B, C, D, E (both pages), SE, 8812, and Form 8949 boxes A, D and F.
- Read back every mapped line on Form 1040 and Schedules 1, 1-A, 2, 3, A, C, SE and 8812 for all 132 test returns (3 ATS scenarios, 129 households): 0 mismatches.
- Added December 6, 2026: Forms 4797, 7206, 8582 (Parts I-III), 8606, 8960 and 8995, mapped the same way. Form 7206 line 6 and Form 8606 line 10 are decimals, written as figured (8606 line 10 split at the decimal point into its two boxes). Rendered and checked by eye: 8995, 7206 and 8606 (SEP household), 4797 both pages, 8960 and 8582 (rental-sale household). Read back every mapped line on these six forms for all 133 test returns (3 ATS scenarios, 130 households; 25 Forms 8995, 4 Forms 7206, 7 Forms 8606, 10 Forms 8960, 4 Forms 8582, 4 Forms 4797): 875 values, 0 mismatches.
- Added December 6, 2026: 40 more forms (the irs-forms list), mapped with irs-forms/tools/map_form.py and by hand for tables. Filled from the test returns that need them, rendered all 37 line-by-line forms' pages side by side and checked placement by eye. Fixed what the look found: Form 7203 line 16 shared a field name with line 30 column (c) (now column (a) only); Form 8835 line 4 is a date in Part I and an amount in Part II (the amount now goes to Part II only). Mapped Schedule EIC's child table and Form 8283 Section A by hand and checked them by eye. Read back every mapped line of the line-by-line forms across all 133 test returns: 1,872 values, 0 mismatches. Nothing a test return needs is skipped any more.
- 10 unit tests in irs-pdf-output/tests/ (Schedule EIC, Form 8283, a read-back sweep of the line-by-line forms).


## Tools
- tools/map_form.py drafts an entry with the rules above; it reproduces the 2025 Form 4137 map exactly.
- tools/download.py fetches a year's forms and records their sha256s. tools/overlay.py renders a blank form with each field showing its mapped line.
