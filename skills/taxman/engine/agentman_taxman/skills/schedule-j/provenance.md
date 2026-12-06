# Provenance: schedule-j, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1-23 | 2025 Schedule J (Form 1040), irs.gov/pub/irs-pdf/f1040sj.pdf (read in full, 2026-12-06) |
| Elected farm income; lines 2b-2c; line 4 methods; lines 8, 12, 16 (Tax Rate Schedules or worksheets; zero or less gives 0); Taxable Income Worksheets for lines 5, 9, 13; 2022, 2023 and 2024 Tax Rate Schedules; base-year QDCG worksheet limits | 2025 Instructions for Schedule J, irs.gov/instructions/i1040sj |
| 2023 Schedule Y-1 row over $190,750: $32,580 | Rev. Proc. 2022-38 sec. 3.01 Table 1 (the Schedule J instructions print $32,528.00; a test checks every schedule's continuity) |
| Form 6251 line 10 tax figured without Schedule J | 2025 Instructions for Form 6251, line 10 |

Checked: 5 unit tests worked by hand and one household end to end (tax 16,678 regular, 11,688 averaged). PolicyEngine-US doesn't model income averaging; the household matches it on AGI, SE tax, QBI and taxable income.
- **Lines 2b/2c with base-year Schedule D Tax Worksheets (2026-12-06):** 2025 Instructions for Schedule J (lines 2b, 2c, 4, 8, 12, 16 and the base-year Qualified Dividends and Capital Gain Tax Worksheets with Form 4952 line 4g), read from irs.gov/pub/irs-prior/i1040sj--2025.pdf; the 2022, 2023 and 2024 Schedule D Tax Worksheets (47 lines each; line 19 $170,050/$340,100, $182,100/$364,200, $191,950/$383,900) from i1040sd--2022/2023/2024.pdf; line 4 with elected gain from Reg. 1.1301-1(a)(2)(i) and Pub. 225 ('an equal portion of each type of income'). The instructions' tax-line references (34/36, 42/44, 44/46) don't match the 47-line worksheets; lines 44 and 46 are used. Four unit tests worked by hand (base-year taxes 3,635, 3,860, 4,208).
