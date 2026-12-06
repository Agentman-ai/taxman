# Provenance: form-8283, tax year 2025 (final)
| Rule | Source |
|---|---|
| Who must file ($500), Section A and B, similar items, columns (a)-(i), appraisal requirements ($5,000; 60 days; art $20,000; $500,000), not-good-condition items, vehicles and Form 1098-C | Instructions for Form 8283 (Rev. 12/2025), irs.gov/instructions/i8283 |
| Good used condition, vehicle rules ($500 and the two exceptions), ordinary income property, capital gain property and the 30% limit, unrelated use | Pub. 526 (2025), irs.gov/publications/p526 |

Read through a text extraction (2026-12-05).

Checked: 10 unit tests. Pub. 526's examples: the used car (bought 9,000, guide value 6,000, sold by the charity for 2,900: 2,900 with Form 1098-C), stock held 5 months (value 1,000, basis 800: 800) and the thrift-store coat (50). The rest are worked from the rules. One pipeline household (tax-benchmark) matches PolicyEngine-US on itemized deductions and tax.

Updated 2026-12-05: appreciated long-term property is no longer referred out; each gift's deduction is handed to schedule-a by Pub. 526 Worksheet 2 category (capital gain property or other, 50% limit organization or not). 10 unit tests.
