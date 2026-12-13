# IRS ATS tax year 2026 (draft scenarios)

The IRS posts Modernized e-File test scenarios (irs.gov/pub/irs-efile, Form 1040 scenarios dated 09/22/2026). They give the
inputs and leave the computed lines blank, so every expected value here is worked by hand from the 2026 draft forms and
Rev. Proc. 2025-32; each file shows the hand work and the lines left out of the comparison with the reason.
`evals/2026/test_ats_2026.py` runs them through the 2026 draft estimate.

| Scenario | Return | Status |
|---|---|---|
| 1 | Single, two W-2s, household employee (Schedule H), 2025 clean energy carryforward | matches; FUTA question and Form 1062 left out |
| 2 | MFJ, statutory employee (Schedule C), itemized by election (Schedule A, Form 8283), CTC/ACTC, EIC | matches |
| 3 | Single, 1099-R, Schedules D, E, F, SE (farm optional method), Form 4835, cooperative patron | matches; Form 4835 income not treated as QBI |
| 4 | HOH, blind, Forms 2441, 8862, 8863, EIC, Schedule 8812, Schedule 3-A | matches; Schedule 3-A not built ($0 for a citizen) |
| 5 | Single, one W-2, Form 8888 | matches; refund split not modeled |
| 6 | Dependent, W-2 with code TT, W-2G, gambling partnership (Schedule E) | not compared (below) |
| 12-14 | | not posted under the same file names on Dec 12, 2026 |

## Scenario 6: why it isn't compared

The scenario's own facts point two ways, and the expected lines depend on which:
- The partnership is in the trade or business of gambling, with $2,200 of nonpassive income and a $1,000 nonpassive loss on
  Schedule E. If that income is self-employment income, Schedule SE is needed (not in the scenario's form list); if it isn't,
  the dependent's unearned income ($2,200 W-2G + $1,200) is over $2,700 and Form 8615 may apply (not listed either), depending on
  whether earned income was more than half of support, which the scenario doesn't give.
- The W-2 shows $200 of qualified overtime (box 12 code TT), but Schedule 1-A isn't in the form list.
Taxman would ask about each of these rather than pick one. When the IRS posts answers or a corrected scenario, add it.
