# Where each rule came from

For reviewers. Retrieved 2026-11-27. Documents were read through a text extraction of each PDF; a second reader should check each number against the PDF.

## Tax year 2025 (final)

| Rule | Source |
|---|---|
| Rate schedules, all four filing statuses | Rev. Proc. 2024-40 sec. 2.01, Tables 1 to 4 (irs.gov/pub/irs-drop/rp-24-40.pdf). A test checks that each base amount equals the tax built up from the rows below it |
| Table method under $100,000; rate schedule at or above | 2025 Form 1040 instructions, line 16 |
| Table bands: $5, $10, $25 and $50 wide; tax on the middle of the band | 2025 Tax Table in the Form 1040 instructions. The band widths and 48 printed amounts (12 rows by 4 columns) were read from the table and are used as test values |
| Gains worksheet, lines 1 to 25 | 2025 Form 1040 instructions, Qualified Dividends and Capital Gain Tax Worksheet, line 16. Read as a line-by-line summary, not verbatim |
| 0% and 15% rate limits | Same worksheet, lines 6 and 13; Rev. Proc. 2024-40 sec. 2.03 |
| When a different method applies | 2025 Form 1040 instructions, line 16 |
| Schedule D Tax Worksheet, lines 1 to 47, with $197,300 / $394,600 on line 19, 25% on line 40 and 28% on line 43 | 2025 Instructions for Schedule D, Schedule D Tax Worksheet (irs.gov/instructions/i1040sd), read verbatim on 2026-12-03. Two households match PolicyEngine-US within $0.08 |

## Open points

1. The official Tax Computation Worksheet for $100,000 and over was not read. The code applies the rate schedule exactly, which gives the same result by arithmetic. Confirm with one worked row from the worksheet.
2. The gains worksheet was read as a summary. Compare each line's wording against the PDF.
3. The printed table was read only up to about $85,400. Rows near $100,000 were not checked.

Updated 2026-12-05: Form 4952 line 4g and 4e now feed Schedule D Tax Worksheet lines 3 and 4 (2025 Instructions for Schedule D: the worksheet is required if you file Form 4952 and have an amount on line 4g); without Schedule D, lines 15 and 16 are the net capital gain. 11 unit tests.
- **Foreign Earned Income Tax Worksheet—Line 16 (2026-12-05):** 2025 Instructions for Form 1040, line 16 (lines 1, 2a, 2b and the Qualified Dividends and Capital Gain Tax Worksheet line 1 note); capital gain excess modifications from the worksheet footnote and the 2025 Instructions for Form 6251 'Form 2555' section (reduce line 3, then line 2). Two unit tests (4,800 by the Tax Computation Worksheet; a 10,000 capital gain excess). PolicyEngine-US's section 911 worksheet matches on two households.
- **2026-12-06:** the Foreign Earned Income Tax Worksheet now returns its Qualified Dividends and Capital Gain Tax Worksheet lines 4 and 5 for Form 6251 Part III lines 20 and 27 (2025 Instructions for Form 6251, Form 2555 under lines 20 and 27). Schedule J line 4 calls this skill's tax.
- **2026-12-06:** the Foreign Earned Income Tax Worksheet with the Schedule D Tax Worksheet (2025 Instructions for Form 1040, line 16 footnote, modifications 1-4: line 9, line 6, Schedule D line 18, Unrecaptured Section 1250 Gain Worksheet line 16), read from irs.gov/pub/irs-prior/i1040gi--2025.pdf. Unit test worked by hand (tax 4,500).
