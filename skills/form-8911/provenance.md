# Provenance: form-8911, tax year 2025 (final)
| Rule | Source |
|---|---|
| Item A, Part I lines 1-3, Part II lines 4-10 (line 5 = Form 1040 line 16 + Schedule 2 line 1z; line 8 = Form 6251 line 9; line 10 to Schedule 3 line 6j) | Form 8911 (Rev. December 2025), irs.gov/pub/irs-pdf/f8911.pdf |
| Qualified property; main home; eligible census tract (GEOID, Appendix B); 30% and $1,000 personal; 6% / 30% and $100,000 business; line 6b credits; unused personal credit lost; basis reduction; termination after June 30, 2026 (P.L. 119-21) | Instructions for Form 8911 (Rev. December 2025), irs.gov/instructions/i8911 |

Read through a text extraction (2026-12-05). The text of Schedule A lines 17-21 wasn't in the extraction; their meaning (main home, personal share of cost, 30%, $1,000, smaller of the two) is taken from the instructions and matches the values printed in IRS ATS scenario 13 (cost 1,000; lines 18-21: 1,000, 300, 1,000, 300). A second reader should check the line wording against the PDF.

Line 6b leaves out this credit itself (Schedule 3 line 6j), which would otherwise be circular; the instructions list Schedule 3 line 7 without naming 6j.

Checked: 5 unit tests worked by hand, and IRS ATS scenario 13 (see evals/2025 in the Taxman repo; its draft uses a 30,000 joint standard deduction, so the credit is 162 there and 11 here).
- **Part I (2026-12-05):** Form 3800 (2025) Part III line 1s 'Form 8911, Part I'.
