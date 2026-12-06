# TurboTax 2025 test returns: manifest

TurboTax 2025 Desktop (Mac), update r2025.r54.069, entered 2026-12-06. Made-up names, no SSNs or EINs.
The return files and PDFs are kept privately in `~/Downloads/turbotax-2025-tests/` on the tester's computer, not in the repo (Intuit software output). PDFs are printed with all calculation worksheets.
Comparison detail: results/turbotax-2025.md.

| Household | Our input | Return file SHA-256 | PDF pages | PDF SHA-256 | TurboTax key figures | Result vs ours |
|---|---|---|---|---|---|---|
| ats-2025-scenario-12 | `fixtures/ats-2025/scenario-12.json` | `f7898658e76150f75784322fc30c2df045917f317539d3f3c1e5867b1e203e08` | 26 | `bd5734ffee59d74744452c789748fe5e1a429f76226d1486e6898e3741b279f6` | AGI 122,445; 13a 4,666; line 24 20,798 | All lines match except QBI 13a (ours 4,322); TurboTax tax $76 too low |
| single-consultant-sep-health-insurance-ira | `fixtures/households-2025/single-consultant-sep-health-insurance-ira.json` | `8d5c2f04c2b9c0e75f1f58ac71750b6b888262ed74317f84a95ee7f50304819a` | 35 | `a53a2b346b6e4d35972e7c6238d35b80982179a78c89556b1117319420684148` | AGI 132,018; SEP 22,304; 13a 18,099; line 24 33,469 | All lines match except QBI 13a (ours 16,403.60); TurboTax tax $374 too low |
| single-rental-sale-unrecaptured-1250 | `fixtures/households-2025/single-rental-sale-unrecaptured-1250.json` | `4498f32896b175d3937a91f5ccd0a1af0e90fd2c804a4bdbb3623dd94005d219` | 35 | `c165068c0166212be69c5a7aaec1ad6474bb17e36af3c5f2bcb538ebb19675a8` | AGI 278,617; 7a 159,667; NIIT 2,987; line 24 50,102 | Every line matches (TurboTax also figures a 2210 penalty) |
| single-broker-adjustments-8949-codes | `fixtures/households-2025/single-broker-adjustments-8949-codes.json` | `1c8a64226193776b1d6613047af145a50ddf091a6408a85ca8110b4e29ffc014` | 25 | `fa4d2917b851ba377e63a42995cf2fa212fd37c95af96acadd1f67f3909437c6` | AGI 112,000; 7a 1,700; line 24 15,976 | Every line matches (market discount entered as code D plus a 1099-INT) |

File names: `tt2025_<household>_r2025.r54.069_2026-12-06.tax2025` and `.pdf`.

Not saved: hoh-two-kids-eic-child-care (TurboTax's form pane stopped accepting input; not completed).
