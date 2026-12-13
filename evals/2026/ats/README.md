# IRS ATS tax year 2026 (draft scenarios)

The IRS posts Modernized e-File test scenarios (irs.gov/pub/irs-efile, Form 1040 scenarios dated 09/22/2026). They give the
inputs and leave the computed lines blank, so every expected value here is worked by hand from the 2026 draft forms and
Rev. Proc. 2025-32; each file shows the hand work and the lines left out of the comparison with the reason.
`evals/2026/test_ats_2026.py` runs them through the 2026 draft estimate.

| Scenario | Return | Status |
|---|---|---|
| 1 | Single, two W-2s, household employee (Schedule H), 2025 clean energy carryforward | matches; FUTA question and the stray Form 1062 line 24b left out |
| 2 | MFJ, statutory employee (Schedule C), itemized by election (Schedule A, Form 8283), CTC/ACTC, EIC | matches |
| 3 | Single, 1099-R, Schedules D, E, F, SE (farm optional method), Form 4835, cooperative patron | matches; Form 4835 income not treated as QBI |
| 4 | HOH, blind, Forms 2441, 8862, 8863, EIC, Schedule 8812, Schedule 3-A | matches; Schedule 3-A $0 (citizen) |
| 5 | Single, one W-2, Form 8888 | matches; refund split not modeled |
| 6 | Dependent, W-2 with code TT, W-2G, gambling partnership (Schedule E) | matches on the reading below; Schedule 1-A claimed |
| 12-14 | | not posted under the same file names on Dec 12, 2026 |

## Scenario 6: the reading compared

The scenario's facts point more than one way, so the file compares the reading that fits its form list (Form 1040, W-2, W-2G,
Schedules 1 and E), and Taxman asks rather than assumes each point:
- W-2 boxes 3 and 5 are blank while boxes 4 and 6 are exactly 6.2% and 1.45% of box 1: read as 2,300 each. (Taxman's fact
  check flags a blank box 3 or 5 next to a withheld amount.)
- The gambling partnership's $1,200 isn't self-employment income (no Schedule SE listed).
- Form 8615: Jeremy is 18 with $3,400 of unearned income; with no Form 8615 listed, his earned income is read as more than half
  of his support. Taxman asks that question when it isn't given.
- The $200 qualified overtime (box 12 code TT) is claimed on Schedule 1-A, which the form list leaves out; without it the tax
  is 296 and the refund 689.
