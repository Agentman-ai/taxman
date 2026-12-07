---
name: irs-pdf-output
description: Fills the official IRS 2025 fillable PDFs (Form 1040, Schedules 1, 1-A, 2, 3, A, B, C, D, E, EIC, F, H, J, R, SE, 8812, and 42 other forms from 1116 to 8995-A) from a finished return computed by the taxman engine, and builds one flattened packet to review, print, sign and mail. Use after the return is computed; it does no tax math.
license: Apache-2.0
metadata:
  display_name: "IRS PDF Output"
---

# IRS PDF output (tax year 2025)

Takes what the engine's pipeline returns (`run()` in `evals/2025/harness/pipeline.py` in the repo; `skills/tax-benchmark/harness/pipeline.py` inside the `taxman` engine) and writes the numbers onto the IRS's own forms. Every number comes from the skills that computed it. If a skill didn't produce a number, its box stays empty.

## What it needs
- The `irs-forms` library skill, next to this one (or at `TAXSKILLS_IRS_FORMS_LIBRARY`): the 59 IRS PDFs in `irs-forms/forms/2025/` and their field maps in `irs-forms/maps/2025/maps.json`, which lists each file's URL and sha256. The filler stops if a file is missing or is a different revision, because the IRS renumbers fields between revisions.
- The pipeline result: `lines` (Form 1040 by line number) and `forms` (each schedule's own lines, the Form 8949 rows, Schedule E properties and K-1 rows).
- Python with pypdf, and the `qpdf` command (it draws the filled values and flattens the packet).
- The return's `facts` for names, SSNs, address, dependents, payers and business details. Missing identity fields are left blank for the person to write in.

## Use
```python
import fill_pdf
out = fill_pdf.fill_return(result, facts, 2025, "out/", "smith-2025")
out["packet"]    # one flattened PDF, in attachment order
out["files"]     # each form separately, still fillable
out["skipped"]   # forms or parts the return needs that aren't filled yet
```

## Rules it follows
- Amounts are whole dollars, rounded half up. The 1040 instructions allow rounding if every amount is rounded. QBI 4,321.80 prints as 4,322, and lines 14 and 15 still agree.
- Zeros are left blank. Losses print in parentheses, except where the form already prints them (Schedule 1 lines 8a, 8d, 8s; Schedule D lines 6, 14, 21; Schedule E lines 22, 25, 31, 36; Schedule SE line 1b).
- Form 8949: one page per box (A, B, C, G, H, I short-term; D, E, F, J, K, L long-term), 11 rows a page, with more pages as needed. Schedule D lines 1a and 8a take the sales that need no Form 8949. Its other table rows are the Form 8949 totals for that box.
- Schedule E: three properties a page, with more pages as needed. Up to four K-1s on line 28. Estate and trust rows (line 33) are mapped but not filled yet; their totals (lines 34-37) are.
- Schedule B: up to 14 interest payers and 15 dividend payers. More than that is reported as needing a continuation statement.
- Schedule C Part V: rows come from `other_expenses_detail`. Without it, line 48 gets the line 27b total and one row says the list wasn't provided.
- Packet order is each form's Attachment Sequence No. (1040, Schedules 1, 1-A, 2, 3, then 2210 (06) through 8915-F (915)).
- Line-by-line forms (Schedules F, H, J, R and Forms 1116, 2210, 2441, 2555, 3800, 4137, 4562, 4684, 4835, 4952, 5329, 5695, 6198, 6251, 6252, 6781, 7203, 8582-CR, 8615, 8814, 8829, 8835, 8839, 8863, 8880, 8889, 8911, 8915-F, 8919, 8936, 8959, 8962, 8995-A) take each skill's own lines. One form per person, business, property or category where the skill gives several (Form 1116 by category, 6198 per activity, 7203 per S corporation, 4562 and 8829 per business).
- Schedule EIC: up to three qualifying children (the credit is the same for three or more). Year of birth in its four boxes; lines 4a-4b only for a child born before 2007. SSNs only from the facts.
- Form 8283 Section A: one row per item or group of similar items, four rows a page. Columns (e)-(g) are left blank for an item or group of $500 or less, as the form allows.
- Form 7203: the IRS PDF uses one field name for line 16 column (d) and line 30 column (c), so line 16 is written in column (a) only and its total is left for the person.
- Checkboxes: filing status, Form 1040 line 7a (Schedule D not required) and line 12 (born before January 2, 1961 or blind), Schedule B lines 7a and 8, Schedule D (opportunity fund, lines 17, 20), Schedule C lines F, G, 32, Schedule 8812 lines 12, 19, 20.

## Not built
- Table parts not filled yet (their totals are): Form 2441 Parts I-II rows (care providers, qualifying persons), Form 8863 Part III (per student), Form 4562 lines 19-20 rows and Part V, Form 3800 Part III, Form 2210 Schedule AI, Form 8839 per-child columns, Form 8283 Section B (listed in `skipped` when a return has one). Form 8862 (yes/no questions) is not filled.
- A few single lines: 1116 line 3f, 6252 lines 1-2b (text), 6781 lines 2b-2c, 4835 line 34, 8889 line 1 and Schedule R Part I (checkboxes).
- Form 8582 Parts IV-IX (the activity worksheets on pages 2-3): Parts I-III are filled; the per-activity tables are not yet.
- Form 4797: more than four rows in Part I or II, or more than four properties in Part III, is reported as needing a continuation statement.
- Signature, preparer, third-party designee, direct deposit and Identity Protection PIN boxes are left for the person.
- E-file (MeF XML) output.

## How the maps were made
Each field's position on the page was matched to the line number printed beside it. Then every form was filled from test returns, rendered and checked by eye, and every mapped value was read back across all 133 test returns. See `provenance.md` here and in `irs-forms`.
