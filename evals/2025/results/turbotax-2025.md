# Commercial software comparison, tax year 2025

The same inputs (IRS test scenarios and our made-up households) entered in commercial tax software, line by line against our skills and, where there is one, the IRS test return.

## 2026-12-06: single-consultant-sep-health-insurance-ira (SEP, health insurance, IRA) in TurboTax 2025 Desktop
Wages 50,000 (withheld 6,000); Schedule C 150,000 receipts less advertising 5,000, office 10,000, travel 15,000; health insurance 7,200; SEP at a 25% plan rate with 25,000 contributed; traditional IRA 7,000. Same made-up names as scenario 12, separate test return. The health insurance amount was entered as an override on Form 7206 line 1 (an input line; Forms mode wouldn't take it otherwise).

| Form 1040 line | Ours | TurboTax 2025 |
|---|---|---|
| 1a wages | 50,000 | 50,000 |
| 8 Schedule 1 income | 120,000 | 120,000 |
| 10 adjustments (SE tax 8,478 + SEP 22,304 + health insurance 7,200 + IRA 0) | 37,982 | 37,982 |
| 11 AGI | 132,018 | 132,018 |
| **13a QBI deduction** | **16,403.60** | **18,099** |
| 15 taxable income | 99,864 | 98,169 |
| 16 tax | 16,887 | 16,513 |
| 23 SE tax | 16,956 | 16,956 |
| 24 total tax | 33,843 | 33,469 |

- SEP deduction: both 22,304 (Pub. 560: 111,522 × 0.200), with 2,696 over the limit. TurboTax's Keogh/SEP worksheet matches every step.
- IRA: both treat a SEP participant as covered by a plan, so the 7,000 is nondeductible (Form 8606).
- The only difference is QBI again. TurboTax's QBI Component Worksheet shows 90,496 = 120,000 − 7,200 − 22,304: it subtracts health insurance and the SEP but not the deductible half of SE tax (8,478). Ours is 82,018. Same pattern as scenario 12; TurboTax's tax is $374 too low here.

## 2026-12-06: single-broker-adjustments-8949-codes (four sales with 8949 codes B, W, D, E) in TurboTax 2025 Desktop
Wages plus four broker sales entered on the Capital Asset Sales worksheet with adjustment codes B (+800), W (wash sale 600), D (accrued market discount −300) and E (selling expenses −800).

| Form 1040 line | Ours | TurboTax 2025 |
|---|---|---|
| 2b taxable interest | 300 | 300 |
| 7a capital gain | 1,700 | 1,700 |
| 11 AGI | 112,000 | 112,000 |
| 15 taxable income | 96,250 | 96,250 |
| 16 tax | 15,976 | 15,976 |
| 24 total tax | 15,976 | 15,976 |

- Every line matches.
- Market discount: TurboTax's "accrued market discount" box did not by itself create the 300 of interest or the code D adjustment in our entry. Entered as code D −300 on the sale plus a 1099-INT for 300, it matches.

## Not completed: hoh-two-kids-eic-child-care (EIC, ACTC, child care credit)
Started in a duplicated test return, but TurboTax's form pane stopped accepting clicks and typing partway through the W-2 (the outline still worked). Not compared. Ours: AGI 22,000, taxable income 0, EIC 7,152, ACTC 2,925, refund 10,077. Even when entered, TurboTax may hold back EIC/CTC without SSNs, which we don't type.

## 2026-12-06: single-rental-sale-unrecaptured-1250 (rental sold, suspended loss freed) in TurboTax 2025 Desktop
Wages 120,000; rental bought June 2019 (building 275,000, land 50,000, appliances 4,000 fully depreciated), sold August 20, 2025 (building 360,000 less 21,600 costs, land 90,000 less 5,400, appliances 1,000); rents 16,000, insurance 800, mortgage interest 5,000, taxes 2,000; 4,000 suspended passive loss from earlier years; entire disposition.

| Form 1040 line | Ours | TurboTax 2025 |
|---|---|---|
| 1a wages | 120,000 | 120,000 |
| 7a capital gain | 159,667 | 159,667 |
| 8 Schedule 1 (Form 4797 recapture 1,000; Schedule E −2,050) | −1,050 | −1,050 |
| 11 AGI | 278,617 | 278,617 |
| 15 taxable income | 262,867 | 262,867 |
| 16 tax (Schedule D Tax Worksheet, 25% on 61,667) | 47,115 | 47,115 |
| 17 AMT | 0 | 0 |
| 23 other taxes (NIIT) | 2,987 | 2,987 |
| 24 total tax | 50,102 | 50,102 |

- Every line matches, including 2025 depreciation 6,250 (mid-month, 7.5 months), the building gain 125,067, land 34,600, appliance recapture 1,000 and the freed 4,000 suspended loss.
- TurboTax also figured a Form 2210 penalty because nothing was withheld; our household has no prior-year tax, so we don't figure one. Total tax (line 24) is compared, not the amount owed.

## 2026-12-06: ATS scenario 12 run through TurboTax 2025 Desktop
Same inputs as the fixture, made-up names (Sam Gardenia, 100 Test Street, Houston TX; employer "Acme"), no SSN or EIN, entered in a separate test return.

| Form 1040 line | Ours | TurboTax 2025 | IRS test return |
|---|---|---|---|
| 1a wages | 100,836 | 100,836 | 100,836 |
| 8 Schedule 1 income | 24,328 | 24,328 | 24,328 |
| 10 adjustments | 2,719 | 2,719 | 2,719 |
| 11 AGI | 122,445 | 122,445 | 122,445 |
| 12e standard deduction | 15,750 | 15,750 | 15,750 |
| **13a QBI deduction** | **4,322** | **4,666** | **4,866** |
| 15 taxable income | 102,373 | 102,029 | 101,829 |
| 16 tax | 17,436 | 17,360 | 17,316 |
| 23 SE tax | 3,438 | 3,438 | 3,438 |
| 24 total tax | 20,874 | 20,798 | 20,754 |
| 25a withholding | 14,444 | 14,444 | 14,444 |
| amount owed (24 - 25a) | 6,430 | 6,354 | 6,310 |

- The only difference is QBI. Ours 21,609 (Schedule C 24,328 less SE health insurance 1,000 less deductible SE tax 1,719); TurboTax 23,328 (its QBI Component Worksheet subtracts health insurance only); IRS test return 24,328 (no reductions).
- The 2025 Form 8995 instructions list the deductible part of SE tax, the SE health insurance deduction and retirement contributions as items that reduce QBI. PolicyEngine-US gives 4,321.86. TurboTax's QBI deduction is too high, so its tax is $76 too low on this return; we didn't find a TurboTax setting that changes it.
- Source file: TurboTax-ATS12-test.pdf (26 pages; 1040 on pages 8-9, Form 8995 page 18, QBI Component Worksheet page 20), kept on the tester's computer, not in the repo.
