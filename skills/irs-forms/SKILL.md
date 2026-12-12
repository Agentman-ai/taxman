---
name: irs-forms
description: Library of the official blank IRS 2025 fillable PDFs (Form 1040, its schedules and 41 supporting forms, 60 files) with a field map for each, locked to the exact IRS revision by sha256, plus the tools to download and map the next year's forms. Use when filling or reading an IRS form; irs-pdf-output fills from here. Holds no tax logic.
license: Apache-2.0
metadata:
  display_name: "IRS Forms"
---

# IRS forms library

The blank IRS PDFs and, for each, the map from line number to PDF field name. Kept together because the IRS renumbers fields between revisions: a map is only right for the exact file it was made from.

## What's here
- `forms/<year>/` - the IRS PDFs, unchanged (US government works, public domain). Named `<irs name>--<year>.pdf`.
- `maps/<year>/maps.json` - `sources.forms`: each file's URL and sha256; `forms`: each form's header fields, line fields, table rows, checkboxes, and the fields where the form prints the parentheses itself.
- `tools/` - `download.py` (fetch a year's PDFs and record their hashes), `map_form.py` (draft a map from field geometry), `overlay.py` (render a blank form with each field labeled by its mapped line), `geo.py` (field positions and labels), `lineorder.py`.
- `provenance.md` - how the maps were made and checked.

## Forms, tax year 2025 (60)
| Form | Map key | File | sha256 (first 16) |
|---|---|---|---|
| Form 1040 | `form_1040` | `forms/2025/f1040--2025.pdf` | `3d31c226df0d189c` |
| Schedule 1 | `schedule_1` | `forms/2025/f1040s1--2025.pdf` | `8dafec719f6a4716` |
| Schedule 1-A | `schedule_1a` | `forms/2025/f1040s1a--2025.pdf` | `64f97b38ff4218e2` |
| Schedule 2 | `schedule_2` | `forms/2025/f1040s2--2025.pdf` | `64d867b683334cfc` |
| Schedule 3 | `schedule_3` | `forms/2025/f1040s3--2025.pdf` | `008cfd3fe3ebd086` |
| Schedule 8812 | `schedule_8812` | `forms/2025/f1040s8--2025.pdf` | `6936462d67e2309d` |
| Schedule A | `schedule_a` | `forms/2025/f1040sa--2025.pdf` | `c14acf3478f4c33f` |
| Schedule B | `schedule_b` | `forms/2025/f1040sb--2025.pdf` | `dd1ec3719954532b` |
| Schedule C | `schedule_c` | `forms/2025/f1040sc--2025.pdf` | `ddf401dbe060467d` |
| Schedule D | `schedule_d` | `forms/2025/f1040sd--2025.pdf` | `90564c8b7e492803` |
| Schedule E | `schedule_e` | `forms/2025/f1040se--2025.pdf` | `c5e2c8fa0ec5ee91` |
| Schedule EIC | `schedule_eic` | `forms/2025/f1040sei--2025.pdf` | `b6dab52511ece16e` |
| Schedule F | `schedule_f` | `forms/2025/f1040sf--2025.pdf` | `c6f7f19e1a4f5729` |
| Schedule H | `schedule_h` | `forms/2025/f1040sh--2025.pdf` | `d04de932bd7d960b` |
| Schedule J | `schedule_j` | `forms/2025/f1040sj--2025.pdf` | `5c888d02d8f12d99` |
| Schedule R | `schedule_r` | `forms/2025/f1040sr--2025.pdf` | `9b1acf56189a88a3` |
| Schedule SE | `schedule_se` | `forms/2025/f1040sse--2025.pdf` | `05bc2b3e1dfca65d` |
| Form 1116 | `form_1116` | `forms/2025/f1116--2025.pdf` | `2575162f86c37297` |
| Form 2210 | `form_2210` | `forms/2025/f2210--2025.pdf` | `6899ce672648b280` |
| Form 2441 | `form_2441` | `forms/2025/f2441--2025.pdf` | `6c3c2d19163fa4c4` |
| Form 2555 | `form_2555` | `forms/2025/f2555--2025.pdf` | `979a90f0f83723a4` |
| Form 3800 | `form_3800` | `forms/2025/f3800--2025.pdf` | `cdfb169a69206370` |
| Form 4137 | `form_4137` | `forms/2025/f4137--2025.pdf` | `f2f7a8220e10c98e` |
| Form 4562 | `form_4562` | `forms/2025/f4562--2025.pdf` | `c05f9d1f5e26b1b2` |
| Form 4684 | `form_4684` | `forms/2025/f4684--2025.pdf` | `911e0fe84adab9c7` |
| Form 4797 | `form_4797` | `forms/2025/f4797--2025.pdf` | `e8ab787f2caab6a5` |
| Form 4835 | `form_4835` | `forms/2025/f4835--2025.pdf` | `8ecc6172e79daf02` |
| Form 4952 | `form_4952` | `forms/2025/f4952--2025.pdf` | `5113c1669c7ca4ab` |
| Form 5329 | `form_5329` | `forms/2025/f5329--2025.pdf` | `2ad77023aebb280c` |
| Form 5695 | `form_5695` | `forms/2025/f5695--2025.pdf` | `e2ac6a5c4b39e903` |
| Form 6198 | `form_6198` | `forms/2025/f6198--2025.pdf` | `8ae169186ad9f629` |
| Form 6251 | `form_6251` | `forms/2025/f6251--2025.pdf` | `6995bfd29c6fe1b8` |
| Form 6252 | `form_6252` | `forms/2025/f6252--2025.pdf` | `b2d42f3194dc715c` |
| Form 6781 | `form_6781` | `forms/2025/f6781--2025.pdf` | `69212af20e69e628` |
| Form 7203 (Rev. 12-2022) | `form_7203` | `forms/2025/f7203--2025.pdf` | `e138560a8c5d591f` |
| Form 7206 | `form_7206` | `forms/2025/f7206--2025.pdf` | `822203c9bbd958e6` |
| Form 8283 | `form_8283` | `forms/2025/f8283--2025.pdf` | `389ab1b7c01b5427` |
| Form 8582 | `form_8582` | `forms/2025/f8582--2025.pdf` | `d929884fe07b58ac` |
| Form 8582-CR (Rev. 12-2024) | `form_8582_cr` | `forms/2025/f8582cr--2025.pdf` | `1aee00af8e65a879` |
| Form 8606 | `form_8606` | `forms/2025/f8606--2025.pdf` | `748a2bf2ef45918e` |
| Form 8615 | `form_8615` | `forms/2025/f8615--2025.pdf` | `f1a9ce61a62faa91` |
| Form 8814 | `form_8814` | `forms/2025/f8814--2025.pdf` | `d88849a33a390cee` |
| Form 8829 | `form_8829` | `forms/2025/f8829--2025.pdf` | `994834c9eeacdb37` |
| Form 8835 | `form_8835` | `forms/2025/f8835--2025.pdf` | `e0e3aa20718d90e9` |
| Form 8839 | `form_8839` | `forms/2025/f8839--2025.pdf` | `3d3102f9b3dc3e4e` |
| Form 8862 | `form_8862` | `forms/2025/f8862--2025.pdf` | `fd783d1f46f1f286` |
| Form 8863 | `form_8863` | `forms/2025/f8863--2025.pdf` | `a251a1cfbd613d5d` |
| Form 8880 | `form_8880` | `forms/2025/f8880--2025.pdf` | `ba2b28770bc82d31` |
| Form 8889 | `form_8889` | `forms/2025/f8889--2025.pdf` | `15ed4587f75bec57` |
| Form 8911 | `form_8911` | `forms/2025/f8911--2025.pdf` | `0960be0efb864a6b` |
| Form 8915-F | `form_8915_f` | `forms/2025/f8915f--2025.pdf` | `8923937e0ad78ad9` |
| Form 8919 | `form_8919` | `forms/2025/f8919--2025.pdf` | `84102b1217260252` |
| Form 8936 | `form_8936` | `forms/2025/f8936--2025.pdf` | `de9c6988fbe34811` |
| Form 8938 (Rev. 12-2026) | `form_8938` | `forms/2025/f8938--2025.pdf` | `dbc61d2a5b9828fe` |
| Form 8949 | `form_8949` | `forms/2025/f8949--2025.pdf` | `274513891e4e281d` |
| Form 8959 | `form_8959` | `forms/2025/f8959--2025.pdf` | `13e64004948331d2` |
| Form 8960 | `form_8960` | `forms/2025/f8960--2025.pdf` | `9b323b7166b5845a` |
| Form 8962 | `form_8962` | `forms/2025/f8962--2025.pdf` | `dc7d2c6b566cac66` |
| Form 8995 | `form_8995` | `forms/2025/f8995--2025.pdf` | `55380ad230303e15` |
| Form 8995-A | `form_8995_a` | `forms/2025/f8995a--2025.pdf` | `3362db81b8ef60cf` |

## Map entries
- `lines` {line: field}; `header` {name, ssn}; `paren_fields` (the form prints the parentheses).
- `raw_lines`: decimals written as figured. `split_decimal` {line: [whole field or null, fraction field]}.
- `lines_also` {line: field}: the same value in a second box. `column_lines` {person: {line: field}}: You / Spouse columns.
- `part_iii` {row: {column: field}} plus `part_iii_total`: a grid (Form 7203 Part III).
- Hand-mapped tables: `children` (Schedule EIC), `section_a_rows` (Form 8283), `dependents` (1040), row lists on Schedules B, D, E and Form 8949.
- `ambiguous`: line numbers that label several fields (tables, columns); not filled until mapped by hand.
- `auto_mapped: true`: lines labeled by geometry only. Every one in use has been checked by eye and by read-back (see provenance).

## Use
- `irs-pdf-output` looks for this folder next to itself, or at `TAXSKILLS_IRS_FORMS_LIBRARY`. `TAXSKILLS_IRS_FORMS` can point at a different folder of the same PDFs.
- Before using a PDF, check its sha256 against `maps.json`. A different hash means a different revision; don't fill it with these maps.

## Adding next year's forms (2026)
1. `python tools/download.py 2026` fetches every form listed for 2025 into `forms/2026/` and writes `maps/2026/maps.json` sources. Annual forms come from `irs.gov/pub/irs-prior/<name>--2026.pdf` once the IRS posts them (January 2027); before that, from `irs-pdf/`. Forms revised less often (7203, 8582-CR) are saved under the 2026 name with their revision noted. Check the revision printed on each form.
2. For each form, `python tools/map_form.py forms/2026/<file> <key>` drafts its entry. Compare with the 2025 entry: the IRS often renumbers fields even when lines don't change. Carry over hand-mapped tables only after checking each field's position with `overlay.py`.
3. Fill test returns, render them and check placement by eye (read-back alone only proves a value reached the mapped field, not that the field sits on the right line), then read back every mapped value. Record it in `provenance.md`.
4. irs-pdf-output picks the year from the return: `forms/2026/` and `maps/2026/` are used for tax year 2026.

## Not mapped yet
- Tables: Form 2441 Parts I-II rows (providers, qualifying persons), Form 8863 Part III (per student), Form 4562 line 19-20 rows and Part V, Form 3800 Part III, Form 2210 Schedule AI, Form 8839 per-child columns, Form 8283 Section B, Form 8862 (mostly yes/no questions).
- Single lines: 1116 line 3f, 6252 lines 1-2b (text), 6781 lines 2b-2c, 8814 lines 5 and 13 (printed amounts), 8915-F lines 3a-3b, 4835 line 34, Schedule H line 13, 8889 line 1 and Schedule R Part I (checkboxes).
- Not here: state forms, e-file (MeF) schemas.
