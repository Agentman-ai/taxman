# Provenance: form-7203, tax year 2025 (final)
| Rule | Source |
|---|---|
| Lines 1-47 and columns (a)-(e) | Form 7203 (Rev. December 2022), irs.gov/pub/irs-pdf/f7203.pdf, the current revision for 2025 |
| Stock basis never below zero; ordering (nondeductible items before losses unless the 1.1367-1(g) election); pro rata allocation of losses against stock then debt basis; indefinite carryover keeping character; distributions above stock basis are capital gain; debt basis restoration from a net increase; gain on repayment (formal note capital, open account ordinary) | Instructions for Form 7203 (Rev. December 2022), irs.gov/instructions/i7203 |

Read through text extractions on 2026-12-05. Design choices: net increase for restoration is line 4 less distributions, nondeductible items and current-year losses (Regs. 1.1367-2(c)); pro rata allocation rounds down per item and gives leftover dollars to the largest items.

Checked: 7 unit tests worked by hand (for example a 15,000 ordinary loss with 6,000 of stock basis and 4,000 of debt basis: 6,000 + 4,000 allowed, 5,000 carried; a 10,000 loan with 5,000 of basis repaid 4,000: 2,000 return of basis, 2,000 gain). One pipeline household (`single-s-corp-loss-limited-by-basis-7203`): a 30,000 K-1 loss limited to 15,000; PolicyEngine-US takes the allowed S corporation income as an input, so it checks the wiring (AGI exact).

Updated 2026-12-05: gains carried on. Distribution above basis: capital gain on Form 8949 (i7203 line 6); Form 8949 instructions (2025), Nondividend distributions: Part I box C or Part II box F by how long the stock was held, the taxable part in columns (d) and (h). Loan repayment (i7203 line 34): formal note capital (Form 8949), open account ordinary (Form 4797). One new pipeline household (`single-s-corp-distribution-over-basis-note-repayment`): 5,000 over basis plus 2,000 on the note = 7,000 long-term gain; PolicyEngine-US matches AGI exactly and tax within $6 (tax table).
