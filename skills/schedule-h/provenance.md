# Provenance: schedule-h, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines A, B, C, 1-27; rates 12.4%, 2.9%, 0.9%, 0.6%, 6.0%, 5.4%; line 8 and line 26 to Schedule 2 line 9 | 2025 Schedule H (Form 1040), irs.gov/pub/irs-prior/f1040sh--2025.pdf |
| $2,800 cash wage test; $176,100 wage base (line 1); $200,000 per employee (line 5); $1,000 in any quarter of 2024 or 2025; $7,000 FUTA base; exclusions (spouse, child under 21, parent and its exception, under 18 unless household work is the main occupation); Section A/B; Worksheet 1 (90% of late contributions); Worksheet 2 credit reductions California 1.2% and U.S. Virgin Islands 4.5%; W-2 due February 2, 2026; EIN; estimated tax | 2025 Instructions for Schedule H, irs.gov/pub/irs-prior/i1040sh--2025.pdf |
| Who is a household employee; cash vs noncash wages; FUTA exclusions don't include the under-18 rule; employer paying the employee's share is income-tax wages only; no employer share of Additional Medicare Tax | Pub. 926, irs.gov/publications/p926 (the online edition is 2026; these rules are unchanged, the 2026 amounts aren't used) |

Read through a text extraction of each document (2026-12-05); a second reader should check each amount against the PDFs.

Checked: 10 unit tests, including the Pub. 926 (2025) Mary Brown / Jane A. Oak example (3,360 of wages; 208.32 social security and 48.72 Medicare from each side) and both FUTA worksheets worked by hand. PolicyEngine-US has no household employment tax, so there's no independent model check. IRS ATS scenario 1 (Tara Black) has Schedule H with 3,100 of wages on lines 1 and 3, but its main return and the rest of Schedule H are blank, so only lines 1-8 (474) can be checked against it.
