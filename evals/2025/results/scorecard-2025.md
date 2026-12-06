# Benchmark scorecard, tax year 2025

Latest run 2026-12-06 (sixteenth). PolicyEngine-US 2.154.1. Newest results first; earlier runs kept below for history.

## Current status

| IRS ATS scenario | Answer key on main return? | Result |
|---|---|---|
| 8 (Carter Lewis, MFS lived apart, age 72) | No (all lines blank) | **18 of 18 lines exact** against hand-computed values that PolicyEngine-US matches |
| 12 (Sam Gardenia, wages plus Schedule C) | Yes | **20 of 20 lines exact**; 8 scored against corrected values (IRS test return omits the required QBI reductions). TurboTax 2025 Desktop matches us on every line except 13a (see results/turbotax-2025.md) |
| 5 (Barker) | No (main return and W-2 blank) | Not run: the IRS left the 2025 values blank, so there's nothing to score. Forms 8863 and 8862 are now built; its other items (ACTC opt-out, moving expenses) haven't been checked |
| 1 (Tara Black, two W-2s, Schedule H, Form 5695) | No (main return blank) | Every form it uses is now built, but there's little to score: Schedule H shows 3,100 on lines 1 and 3, which gives line 8 of 474 by hand. Filing status and the Form 5695 entries can't be read from the PDF's text |
| 13 (William and Nancy Birch, W-2, home EV charger, Forms 8911 and 6251) | Partly (draft; refund lines don't come through the text) | **14 of 14 lines exact**; 6 scored against corrected values: the draft uses a 30,000 joint standard deduction, but the 2025 amount (and the one printed on the form) is 31,500. Taxable income 120 instead of 1,620, so the charger credit is 11 instead of 162; total tax is 0 and the 609 refund is the same either way |
| 2 (Jones: Schedules 1, A, C, Form 8283) | No (main return blank) | Not run: every form it uses is now built (Form 8283 since the seventh run), but the IRS left the return blank, so there's nothing to score |
| 3, 4 | No (main returns blank) | Not run: every form they use is now built (Form 4835 and Form 8835 since the twelfth run, the farm optional method on Schedule SE since the thirteenth), but the IRS left both main returns blank, so there's nothing to score |

TurboTax 2025 Desktop, four returns entered by hand (results/turbotax-2025.md): the rental-sale and stock-sales (8949 codes B, W, D, E) households match on every line; scenario 12 and the SEP household match on everything except the QBI deduction, where TurboTax doesn't subtract the deductible part of SE tax as the 2025 Form 8995 instructions require. The EIC/CTC household was not completed in TurboTax.

PolicyEngine-US, 130 made-up households: AGI matches on all 130 except the three Schedule SE optional-method households (PolicyEngine doesn't model Part II); deduction and taxable income match on the rest except the four households below where PolicyEngine doesn't model the rule (within $1 where self-employment is involved, because PolicyEngine does not round to whole dollars; within $1.33 on one student-loan household, where PolicyEngine doesn't round the phase-out ratio). Regular tax differs by $0 to $6, all from the IRS tax table's $50 bands. AMT income (before stock option and private activity bond items) matches on all 129 except the optional-method households, the investment interest and casualty households below, and the Form 6251 line 2l household.

Pub. 970's Bill and Jane examples run as six full returns and match every figure the publication prints: AGI, taxable income, tax, the American opportunity credit (refundable and nonrefundable), additional child tax credit, earned income credit and refund.

Credits: child tax credit, credit for other dependents, additional child tax credit, child care credit, both education credits and the saver's credit match PolicyEngine exactly, apart from $1 to $3 differences that come from the tax table (one CTC, one saver's credit and four education credits limited by tax). Earned income credit differs by $1.43 to $4.98 on four households: PolicyEngine uses the exact formula, the IRS requires the EIC Table, and ours reproduces the printed table.

Both Form 5695 energy credits match PolicyEngine on three households (one $3 tax-table difference). The premium tax credit allowed (Form 8962 line 24) matches on two households, with one $4.75 difference because PolicyEngine doesn't round the applicable figure to the printed table; a partial-year household and the Schedule 3 line 10/11 household are checked by hand. Form 1116 (passive and general categories) is checked by hand on two households; PolicyEngine applies no Form 1116 limit, so it can't check it.

Additional Medicare Tax (Form 8959) matches PolicyEngine on all nine households that owe it. Net investment income tax (Form 8960) matches on six; on the three itemizers ours is $5, $59 and $136 lower, which is exactly 3.8% of the state income tax allocated to investment income on line 9b (PolicyEngine doesn't deduct it).

IRA deduction (Schedule 1 line 20) matches PolicyEngine exactly on five households (partial phase-out, full at 50+, spousal with a covered spouse, a Roth conversion settled by Pub 590-B Worksheet 1-1, and a prior-year excess deducted by Worksheet 1-5, where PolicyEngine checks wiring only). Forms 8606 and 5329 have no PolicyEngine counterpart (it takes the taxable IRA amount and the additional tax as inputs), so eight households are checked by hand, and both forms also by the worked examples in Pubs 590-A and 590-B.

Schedule R matches PolicyEngine on three households (one $1 tax-table difference, because the credit is limited by tax). Form 8839 has no PolicyEngine counterpart; four households are checked by hand, and the five worked examples in its 2025 instructions all match.

Educator expenses and student loan interest (Schedule 1 lines 11 and 21) match PolicyEngine (one $1.33 rounding difference) and the Pub. 970 examples. Taxable social security matches Pub. 915's four worksheet examples; the HSA limit matches Pub. 969's. PolicyEngine takes the HSA deduction as an input, so Form 8889 and Form 5329 Part VII are checked by hand on three households.

Schedule E: PolicyEngine takes rental income as an input, so on eight households it checks the wiring (AGI, SE tax on a partner's K-1, QBI on partnership and S corporation K-1s, NIIT on rent, royalties and a passive K-1), all matching. Form 8582 limits and building depreciation are checked by hand.

Rental sales (Form 4797): tax through the Schedule D Tax Worksheet, with unrecaptured section 1250 gain taxed at no more than 25%, matches PolicyEngine within $0.08, and NIIT within $0.45, on both households.

Form 8911 (home EV charger credit) is checked by IRS scenario 13 and five unit tests.

Business use of home (Form 8829 and the simplified method), noncash gifts (Form 8283) and a home also rented out (Pub. 527 Worksheet 5-1) are checked on four households: PolicyEngine takes the business profit, rental income and the personal share of itemized deductions as inputs, so it checks the wiring (AGI, SE tax, QBI, itemized deductions and tax), and all match (cents of rounding, one $1.87 tax-table difference). The amounts themselves come from the IRS's worked examples and hand-worked tests.

Schedule H (household employment taxes) has no PolicyEngine counterpart; it's checked by hand on two households and ten unit tests, including both FUTA worksheets and the Pub. 926 Mary Brown example.

AMT runs on every return. All three IRS scenarios and 127 of 129 households owe none, matching PolicyEngine. The two stock option households owe 43,483 and 61,964; PolicyEngine does not model the stock option adjustment, so those were checked by hand line by line.

Investment interest (Form 4952): PolicyEngine deducts all investment interest federally, without the net investment income limit, so on that household its deduction is 3,000 higher and tax $720 higher than the Form 4952 result (9,000 deducted, 3,000 carried to 2026); the line 4g election is taxed at ordinary rates in both. Charity limits (Pub. 526 Worksheet 2): appreciated stock limited to 30% of AGI matches PolicyEngine (one $3 tax-table difference). Casualty losses (Form 4684): PolicyEngine has the deduction off from 2018 and doesn't add qualified disaster losses to the standard deduction, so the two households are checked by hand. Equipment depreciation (Form 4562) and S corporation basis (Form 7203): PolicyEngine takes the profit and the allowed K-1 loss as inputs, so it checks the wiring (AGI, SE tax, QBI within $1).

QBI above the threshold (Form 8995-A): the W-2 wage limit (20,000) matches PolicyEngine exactly, and a consultant in the phase-in range matches within $0.78 (PolicyEngine doesn't round to cents), which checks the specified service applicable percentage independently.

Clean vehicle credits (Form 8936): the used EV (4,000) and new EV with two children (7,500) households match PolicyEngine exactly. Underpayment penalty (Form 2210): PolicyEngine doesn't model it; the household's 279 penalty is worked by hand and the rest of that return matches (cents of rounding). Kiddie tax (Form 8615) and the parents' election (Form 8814): AGI and taxable income match; PolicyEngine doesn't add the $135 Form 8814 tax (explained difference $137.40) and the child's tax isn't compared. Installment sales (Form 6252) and Form 8949 adjustment codes match on AGI and taxable income ($6 tax-table differences).

Foreign earned income (Form 2555): PolicyEngine-US models the section 911 stacking worksheet with the Form 2555 amounts as inputs, so the two expat households check the Foreign Earned Income Tax Worksheet independently: tax matches exactly (3,900) and to $0.40 (10,574), and the joint household's child tax credit (2,200, with no additional child tax credit) matches. Farming (Schedule F): AGI, SE tax and QBI match to the cent. Section 1256 contracts (Form 6781), unreported tips (Form 4137), Form 8919 wages and a Form 8915-F disaster distribution match on AGI and taxable income ($3 to $6 tax-table differences); PolicyEngine doesn't figure the Form 4137 and 8919 taxes, which are worked by hand. Form 3800 (business-use EV credit) is worked by hand; PolicyEngine doesn't split the clean vehicle credit by business use.

Farm rental (Form 4835) matches PolicyEngine's farm rental income on AGI and taxable income for an income and a loss household. Income averaging (Schedule J) and the renewable electricity production credit (Form 8835) aren't in PolicyEngine; they're worked by hand, and those households match it on AGI, SE tax, QBI and taxable income (cents of rounding). A second expat household with qualified dividends matches PolicyEngine's section 911 worksheet exactly (tax 6,420), and a third, who sold a depreciated building, matches it exactly through the Schedule D Tax Worksheet with a capital gain excess (tax 15,720).

The Schedule SE optional methods and passive activity credits (Form 8582-CR) aren't in PolicyEngine; those households are worked by hand line by line and match it on everything the methods don't change.

Schedule AI (Form 2210), Form 7206 with an optional method, the at-risk limit on K-1 rental losses, ADS for a car used 40% for business, and the Form 6251 line 2c and 2l adjustments aren't in PolicyEngine (or it takes the amounts as inputs); those six households are worked by hand and match it on everything else (the ADS household on AGI and SE tax exactly).

## 2026-12-06 (sixteenth run): frozen outputs for every household; six more IRS PDFs; irs-forms library
- Every household's full pipeline output is frozen as `<household>.expected.json` next to its input (133: 3 ATS, 130 households), with a fingerprint list in `fixtures/expected-2025-sha256.txt`. `harness/test_snapshots.py` fails on any changed line; a checkout without the files rebuilds them and checks each against the list.
- irs-pdf-output now fills Forms 4797, 7206, 8582 (Parts I-III), 8606, 8960 and 8995. Read back across all 133 returns: 875 values, 0 mismatches. The blank PDFs and field maps moved to a new `irs-forms` library skill.
- The pipeline result now carries Form 8995 and Form 7206 lines and Form 4797 Parts I and II (additions only; no figure changed).
- Filled returns for all 133 households and the four TurboTax 2025 returns (with PDFs) are archived on the tester's computer; see results/turbotax-2025-manifest.md.
- Totals: 633 unit tests (2 new), 86 pipeline tests (1 new), 52 of 52 IRS ATS lines exact.

## 2026-12-06 (fifteenth run): self-employed-retirement (SEP and solo 401(k), Schedule 1 line 16)
- New skill self-employed-retirement: Pub. 560 (2025) Deduction Worksheet for Self-Employed steps 1-21, Rate Table and Rate Worksheet; $350,000 compensation and $70,000 limits; $23,500 deferrals shared with other plans; catch-up $7,500 ($11,250 at ages 60-63); designated Roth excluded. Feeds Form 7206 line 9, Form 8995/8995-A QBI, the IRA "covered by a plan" test and IRA compensation (less Schedule 1 lines 15 and 16). SIMPLE IRA, defined benefit, more than one SE business and the optional method refer out. Schedule 1 line 16 is no longer referred out.
- 8 unit tests, including Pub. 560's worked example (186,404 × 0.078 = 14,540).
- New household single-consultant-sep-health-insurance-ira: SEP 22,304 of 25,000, IRA nondeductible (covered), QBI 16,403.60; matches PolicyEngine-US (AGI −0.27, QBI −0.05, tax +2.79 from the tax table) and TurboTax 2025 except TurboTax's QBI (see turbotax-2025.md). All 795 PolicyEngine comparisons are exact (528), rounding (135), explained (93) or not compared (39); none unexplained.
- Totals: 631 unit tests (8 new), 85 pipeline tests (1 new), 52 of 52 IRS ATS lines exact.

## 2026-12-06 (fourteenth run): Form 2210 Schedule AI, Form 7206 with optional methods, Form 6198 for K-1 rentals, ADS on Form 4562, Form 6251 adjustments
- form-2210 Schedule AI (box C): Part I lines 1-27 and Part II lines 28-36 for individuals; the SE tax deduction for line 1 by Pub. 505 Worksheet 2-7 (line 36 ÷ 8, 4.8, 3, 2); QBI by Form 8995 on the annualized amounts; used only when it lowers the penalty. Periods with qualified dividends or capital gains refer out (the instructions don't say how line 14 annualizes them).
- form-7206: with an optional method, lines 4 and 5 use Schedule SE line 4b (2025 Form 7206 footnote); more than one SE business with an optional method refers out.
- form-6198 and the pipeline: K-1 box 1 on line 1, rental income on line 3, section 179 and rental losses (boxes 2-3) on line 4, split back by size; the allowed losses then go through Form 8582. Also fixed: a K-1's ordinary income was left off line 1 when it also had section 179, and with a net gain the losses were cut to zero.
- form-4562 line 27: 2025 vehicles used 50% or less for business, ADS straight line over 5 years (Pub. 946 Tables A-8 to A-12, Table B-1), no section 179 or special allowance, the passenger limit without the special allowance. Form 6251 line 2l: 150% declining balance for 3- to 10-year property placed in service 1999-2017 that wasn't special allowance property; the computed percentages reproduce Pub. 946 Table A-14 as printed.
- form-6251 lines 2c (AMT Form 4952), 2d (depletion capped at AMT basis), 2e (NOL added back), 2f (ATNOLD, 90% limit), 2j (estates and trusts), 2l (depreciation).
- Six new households: single-consultant-late-year-income-schedule-ai-2210 (penalty 163 with Schedule AI, 305 without), single-designer-nonfarm-optional-health-insurance-7206 (3,694 deducted), single-lp-rental-loss-at-risk-6198 (8,000 allowed at risk, 5,000 after Form 8582), single-sole-proprietor-car-ads-40-percent-4562 (2,000), single-investment-interest-private-activity-bonds-amt-4952 (line 2c -6,000), single-farm-equipment-2016-amt-depreciation-2l (line 2l -4,380). All 788 PolicyEngine comparisons are exact (527), rounding (130), explained (92) or not compared (39); none unexplained.
- Totals: 618 unit tests, 84 pipeline tests (5 new end-to-end checks), 52 of 52 IRS ATS lines exact.
- Not built, so not tested: Schedule AI with capital gains; the regular NOL deduction (Schedule 1 line 8a) itself; ATNOLs exempt from the 90% limit; depletion under the taxable-income limits; AMT depreciation for property placed in service before 1999; a prior-year vehicle whose business use fell to 50% or less.

## 2026-12-06 (thirteenth run): Schedule SE optional methods, Schedule J with capital gain, Foreign Earned Income Tax Worksheets with the Schedule D Tax Worksheet, form-8582-cr
- New skill: form-8582-cr (passive activity credit limits, Rev. December 2024): Worksheets 1-4, line 6 tax on net passive income, Part II rental real estate special allowance (from $150,000 MAGI), Part III rehabilitation and pre-1990 low-income housing (from $250,000), Part IV post-1989 low-income housing (no phase-out), Worksheets 5-9 allocation; allowed credits go to Form 3800 Part I line 3 and Part II line 33. Form 8835 facilities you don't materially participate in now go through it instead of being referred out.
- Built in existing skills:
  - schedule-se Part II: farm optional method ($10,860 gross / $7,840 net tests, two-thirds up to $7,240) and nonfarm optional method (72.189% test, $400 in 2 of 3 prior years, five-use limit, not less than actual nonfarm earnings); earned income for the EIC, child tax credit and child care credit is now Schedule SE line 3 + 4b − 13 (EIC Worksheet B).
  - schedule-j lines 2b and 2c: base years use their own Schedule D Tax Worksheets (2022-2024, the same 47 lines) with a third of the elected gain; line 4 takes the gain out of the 2025 worksheet; a base year that used the Schedule D Tax Worksheet itself now uses it too, and Form 4952 line 4g in the base-year gains worksheet.
  - tax-computation and form-6251: the Foreign Earned Income Tax Worksheet with the Schedule D Tax Worksheet (capital gain excess modifications 1-4), and the AMT version with the AMT capital gain excess.
  - form-3800 Part I lines 2-3 and Part II lines 32-33 (passive credits allowed by form-8582-cr).
- IRS text issue: the 2025 Schedule J instructions say to use the base-year Tax Rate Schedules on Schedule D Tax Worksheet "lines 34 and 36" (2022), "42 and 44" (2023) and "44 and 46" (2024); all three years' worksheets have 47 lines and figure the tax on lines 44 and 46, which the skill uses. The instructions also don't say how line 4 treats elected gain; the skill follows Reg. 1.1301-1(a)(2)(i).
- Six new households: hoh-farmer-loss-farm-optional-method (EIC 4,328 and ACTC 1,700 on 15,541 of earned income), single-consultant-nonfarm-optional-method (SE tax 612), single-farmer-schj-capital-gain (Schedule J 18,562), single-expat-building-sale-feitw-sdtw (tax 15,720, matching PolicyEngine exactly), single-lihtc-k1-8582cr (5,812 of 7,500 allowed), mfj-passive-wind-credit-rental-income-8582cr (4,400 of 30,000 allowed against net passive income). All 747 PolicyEngine comparisons are exact (517), rounding (115), explained (89) or not compared (26); none unexplained.
- Totals: 608 unit tests, 79 pipeline tests (6 new end-to-end checks), 52 of 52 IRS ATS lines exact.
- Not built, so not tested: Form 3800 elective payment and transfer elections (for individuals they apply only to the carbon capture, clean hydrogen and advanced manufacturing credits, none built); Schedule J base years with Form 2555; Form 7206 with an optional method; publicly traded partnership credits and Part VI of Form 8582-CR; Form 7211.

## 2026-12-06 (twelfth run): form-4835, form-8835, schedule-j; Form 3800 carryovers and specified credits; Form 6251 worksheet with gains
- New skills:
  - form-4835: crop-share farm rental (lines 1-34c), the 25% conservation limit and section 263A on line 30g; line 32 or 34c to Schedule E line 40 (now built in schedule-e), line 7 to line 42; losses are passive rental activities through form-8582 (Part IV with active participation).
  - form-8835: renewable electricity production credit per facility (2025 rates 0.6/0.3 cents after 2021, 3.0/1.5 cents before 2022; ×5 increased credit; 10% domestic content and energy community bonuses; tax-exempt bond reduction; wind phase-down; 10-year period), split between Form 3800 line 4e (first 4 years, a specified credit) and line 1f.
  - schedule-j: income averaging over 2022-2024 with each year's Tax Rate Schedules or Qualified Dividends and Capital Gain Tax Worksheet; used only when it lowers line 16, and Form 6251 line 10 keeps the tax without it.
- Built in existing skills: form-3800 Part IV carryforwards (earliest first, 20-year limit), Section C specified credits (line 27 ignores the tentative minimum tax), the credit ordering rule and the carryback/carryforward split; form-6251's Foreign Earned Income Tax Worksheet with Part III (AMT capital gain excess); tax-computation hands Form 6251 its worksheet lines 4 and 5; schedule-e line 40 and 42.
- IRS erratum: the 2025 Schedule J instructions print $32,528.00 for the 2023 joint rate schedule row over $190,750; Rev. Proc. 2022-38 gives $32,580, which the skill uses (a test checks every base-year schedule's continuity).
- Six new households: single-crop-share-landlord-4835 (34,000 on line 40), mfj-crop-share-loss-4835-active (7,500 allowed), single-farmer-income-averaging-schj (tax 16,678 regular, 11,688 averaged), single-small-wind-8835-3800 (45,000 credit, 26,656 allowed, 18,344 carried forward), single-ev-credit-carryforward-3800 (2,500 used), single-expat-dividends-feitw-amt (6,420). All 710 PolicyEngine comparisons are exact (498), rounding (110), explained (89) or not compared (13); none unexplained.
- Totals: 588 unit tests, 73 pipeline tests (6 new end-to-end checks), 52 of 52 IRS ATS lines exact.
- Not built, so not tested: Schedule J with capital gain in elected farm income and base years with Form 2555; Form 3800 passive credits, other credits and elective payments; the clean electricity production credit (Form 7211); Form 6251's worksheet together with the Schedule D Tax Worksheet; the farm optional method on Schedule SE.

## 2026-12-05 (eleventh run): form-2555, form-6781, form-4137, form-8919, form-8915-f, schedule-f, form-3800 (minimal)
- New skills:
  - form-2555: tax home and the bona fide residence and physical presence tests, foreign earned income (with the 30% rule for businesses using capital), the housing exclusion (line 29b limits, $56.99 a day base) and the $130,000 exclusion prorated by days, line 44, and the Part IX housing deduction with its carryover worksheet. Gives Schedule 1 lines 8d and 24j and line 2a of both Foreign Earned Income Tax Worksheets.
  - form-6781: section 1256 contracts 40/60 to Schedule D lines 4 and 11, the box D carryback, straddle losses limited by unrecognized gain.
  - form-4137 and form-8919: social security and Medicare tax on unreported tips and on misclassified wages (Form 1040 lines 1c and 1g, Schedule 2 lines 5-7, Form 8959 lines 2-3, Schedule SE lines 8b-8c).
  - form-8915-f: qualified disaster distributions for 2021 and later disasters ($22,000 per disaster, 3-year spread, Worksheets 2-5, repayments), to Form 1040 lines 4b and 5b with no 10% additional tax.
  - schedule-f: cash and accrual farm income and expenses to Schedule 1 line 6 and Schedule SE line 1a (CRP on 1b), QBI, earned income and Form 8960.
  - form-3800 (minimal): the business parts of Forms 8936 and 8911 (lines 1y and 1s) through the Part II limit to Schedule 3 line 6a.
- Built in existing skills: tax-computation's Foreign Earned Income Tax Worksheet (with the capital gain excess); form-6251's worksheet (line 7, without gains); Form 8960 line 13 MAGI with Form 2555; Schedule 1 lines 6, 8d and 24j; Schedule 2 lines 5-7; Schedule 3 line 6a; Schedule SE lines 1a, 1b, 8b, 8c; Form 8959 lines 2-3; Schedule D lines 4 and 11 from Form 6781; Forms 8936 and 8911 now hand their business parts to Form 3800.
- Official examples as unit tests: Form 2555 instructions' line 29b (276 days, $29,491) and line 31 (140 days) examples, Pub. 54's 30% rule (16,244) and half-employer housing exclusion; Form 8915-F instructions' line 1 examples and the Worksheet 2 tables. Hand-worked: Form 4137 (295), Form 8919 (2,295), Form 6781 straddles, Schedule F accrual line 49, Form 3800 limits.
- Eight new households: single-expat-wages-feie-2555 (tax 3,900), mfj-expats-housing-exclusion-child-2555 (AGI 75,560), single-farmer-schedule-f (line 34 62,000), single-server-unreported-tips-4137 (459), single-misclassified-worker-8919 (3,213), single-futures-1256-6781, mfj-disaster-ira-spread-8915f (5,000 taxable), single-business-ev-3800 (3,866 on line 6a). All 676 PolicyEngine comparisons are exact (479), rounding (99), explained (86) or not compared (12); none unexplained.
- Totals: 564 unit tests, 67 pipeline tests (7 new end-to-end checks), 52 of 52 IRS ATS lines exact.

## 2026-12-05 (tenth run): form-2210, form-8936, form-8615, form-8814, form-6252; Form 8949 adjustment codes and wash sales; Form 1040 line 38
- New skills:
  - form-2210: required annual payment (90% / 100% / 110%), the $1,000 test, Part III regular method with the weekend rule and the January 31 rule, and the penalty worksheet at 7% across four rate periods, applying payments to the oldest underpayment. Gives Form 1040 line 38; form-1040 `totals()` now takes the penalty out of an overpayment first.
  - form-8936: new and previously owned clean vehicle credits (acquired before October 1, 2025), 2025-or-2024 MAGI test, tax limits in the Schedule 3 order, dealer transfers and repayments (Schedule 2 lines 1b and 1c). Runs before the child tax credit, adoption credit, Form 5695 Part I and Form 8911.
  - form-8814: parents' election for a child's interest and dividends (Schedule 1 line 8z, qualified dividend and capital gain distribution split, tax up to $135 on line 16, Form 8960 line 7).
  - form-8615: kiddie tax with the Child's Unearned Income Worksheet and Line 5 Worksheets, using tax-computation for each tax line.
  - form-6252: installment sales, gross profit percentage, mortgage over basis, section 1245 recapture in the year of sale; to Schedule D lines 4 and 11 or Form 4797 lines 4, 10 and 13.
- Built in existing skills: schedule-d codes B, D (Market Discount Worksheet; the ordinary part goes to Schedule B), E, L, M, N, O, T and W, and Pub. 550 wash sale matching; Schedule 1 line 8z; Schedule 2 lines 1b/1c; Schedule 3 lines 6f/6m; Form 4797 lines 4, 10, 13; Form 8960 line 7; pipeline line 26 from dated estimated payments.
- Official examples as unit tests: Form 2210 instructions Examples 1, 3 and 4, Table 2 days and the calendar example; Form 8936's filing-status example; Form 8814's example (78%/22%, $135); Form 8615's Amanda, Roger, Eleanor and Persimmon examples; Form 8949's Example 4 and the E, L, N, O, T examples; Pub. 550's four wash sale examples; Pub. 537's installment examples. Hand-worked: 2210 penalties (e.g. 360.35), 8615 (1,742 and 1,095), 6252 recapture (6,000 / 333).
- Seven new households: single-sole-proprietor-underpaid-2210-penalty (279), single-used-ev-credit-8936 (4,000), mfj-new-ev-credit-and-kids-8936 (7,500), single-child-kiddie-tax-8615 (line 18 1,299), mfj-parents-elect-8814-child-dividends (AGI 124,300), single-land-installment-sale-6252 (30,000 long-term), single-broker-adjustments-8949-codes. All 630 PolicyEngine comparisons are exact, rounding, explained or not compared; none unexplained. New measure: clean vehicle credits (exact on both).
- Totals: 525 unit tests, 60 pipeline tests (5 new end-to-end checks), 52 of 52 IRS ATS lines exact.
- Not built, so not tested: Schedule AI (annualized income) and actual-date withholding for Form 2210, Form 2210-F; the business part of a new clean vehicle and commercial vehicles (Form 3800); the Schedule D Tax Worksheet and Alternate Worksheet inside Form 8615; contingent payment sales, section 1250 installment gain, related-party resales and section 453A interest on Form 6252; contingent payment debt instruments on Form 8949.

## 2026-12-05 (ninth run): form-6198, form-8995-a; Form 4562 Part V; Form 8829 Line 11 Worksheet; Form 7203 gains
- New skills:
  - form-6198: at-risk limits, simplified (Part II) and detailed (Part III), line 21 split across loss items, carryover to 2026. Schedule C line 31 now takes its loss when some investment isn't at risk (2025 Schedule C instructions, lines 31-32); before, that was referred out. K-1 ordinary losses and section 179 are limited after Form 7203.
  - form-8995-a: QBI deduction above $197,300 ($394,600 joint): W-2 wage and UBIA limit, Part III phase-in, the specified service applicable percentage, loss netting, income limit. The pipeline switches to it above the threshold; before, those returns were referred out.
- Built in existing skills:
  - form-4562: Part V vehicles over 50% business use, with the Rev. Proc. 2025-16 limits ($20,200 / $12,200, then $19,600, $11,800, $7,060) times business use, and the $31,300 SUV section 179 cap.
  - form-8829: the Line 11 Worksheet (itemizers with state and local taxes over $10,000), including 7b-7d and the overall limit from MAGI; the pipeline flags the Iteration Instructions when final MAGI is over the threshold.
  - form-7203 and the pipeline: a distribution above stock basis and a formal note repaid above its basis go to Form 8949 as capital gain (box C or F by holding period); open account repayments go to Form 4797 Part II (new `open_account_repayment` kind). Form 7203 now runs before Schedule D and Form 4797.
- Official example as a unit test: the Form 4562 instructions' 60% business-use car (limit 7,320). The rest are worked by hand from the lines: Form 6198 (5), Form 8995-A (6), Form 4562 Part V (4), Line 11 Worksheet (4), Schedule C (1), Form 4797 (1).
- Six new households: single-s-corp-distribution-over-basis-note-repayment, single-sole-proprietor-car-4562-part-v, mfj-home-office-line-11-worksheet-salt-over-cap, single-sole-proprietor-loss-at-risk-6198, single-high-income-8995-a-wage-limit, single-consultant-sstb-phase-in-8995-a. All 588 PolicyEngine comparisons are exact, rounding, explained or not compared; none unexplained.
- Totals: 480 unit tests, 55 pipeline tests, 52 of 52 IRS ATS lines exact.
- Not built, so not tested: Form 6198 recapture below zero and K-1 rental losses; Form 8995-A aggregation, cooperatives and PTPs; the Line 11 Worksheet iteration (flagged, not run); vehicles at 50% or less (ADS) and a vehicle's basis left after the recovery period.

## 2026-12-05 (eighth run): form-4952, form-4562, form-4684, form-7203; Pub. 526 Worksheet 2
- New skills:
  - form-4952: investment interest limited to net investment income (lines 1-8), carryover to 2026, and the line 4g election; lines 4g and 4e go to the Schedule D Tax Worksheet (lines 3-4) in tax-computation, and line 8 to Schedule A line 9 and Form 8960 line 9a. All three were referred out before.
  - form-4562: section 179 ($2,500,000, reduced above $4,000,000; business income limit; carryover), the special depreciation allowance (100% after January 19, 2025, 40% before; elections), and MACRS for 3- to 20-year property, half-year or mid-quarter, from Pub. 946 Tables A-1 to A-5. Line 22 fills Schedule C line 13, which was referred out.
  - form-4684: personal casualty and theft losses, Section A: federally declared disasters ($100, 10% of AGI, Schedule A line 15) and qualified disasters ($500, no 10% floor, Schedule A line 16 or added to the standard deduction).
  - form-7203: S corporation stock and debt basis (Rev. 12-2022): losses allowed against stock then debt basis pro rata, carryovers, debt basis restoration, repayment gain. It answers Schedule E's basis question for S corporation K-1s.
- Built in existing skills:
  - schedule-a: Pub. 526 Worksheet 2 (60%, 50%, 30%, 20% limits; the 50% election for capital gain property; five-year carryovers, oldest first). Charity carryovers, appreciated property and gifts over 20% of AGI were referred out before. Qualified conservation contributions still are.
  - form-8283: appreciated long-term property is now handed to Schedule A as capital gain property instead of being referred out; gifts are split by Worksheet 2 category.
- Official answer keys added as unit tests (all match): Pub. 526's charity-limit examples (17,000 allowed with 5,000 carried; 25,000 with the 50% election; Example 1 10,500; Example 2 lines 11-14 of 7,000, 5,000, 12,000 with 2,000 carried). Pub. 946's tables were checked column by column against the depreciation method; each sums to 100.
- Worked by hand from the lines (no IRS figures exist): Form 4952 (5 tests), Form 4562 (8), Form 4684 (6), Form 7203 (7).
- Six new households: single-investment-interest-4952-election, mfj-charity-appreciated-stock-30-percent, single-federal-disaster-casualty-itemizer, single-qualified-disaster-standard-deduction, single-sole-proprietor-equipment-4562, single-s-corp-loss-limited-by-basis-7203. All 546 PolicyEngine comparisons are exact, rounding, explained or not compared; none unexplained.
- Found and fixed: the pipeline dropped Form 8283's "charity_special_gifts" refer-out (it relied on Schedule A to repeat it). Appreciated property other than public stock given to a private foundation now shows as referred out.
- Totals: 459 unit tests, 55 pipeline tests, 52 of 52 IRS ATS lines exact.
- Not built, so not tested: vehicles and listed property, real property and ADS on Form 4562; a net casualty gain; the Form 7203 1.1367-1(g) election and more than one loan; qualified conservation contributions; carrying a Form 7203 distribution or loan-repayment gain to Form 8949 or 4797.

## 2026-12-05 (seventh run): form-8829, form-8283; Pub. 527 Worksheet 5-1; Pub. 936 points and mixed-use loans; Schedule 8812 examples
- New skills:
  - form-8829: business use of home for Schedule C line 30. Form 8829 lines 1-44 (business percentage, daycare hours, the line 8 income limit, interest and taxes first, then operating expenses, then depreciation at 2.564% or the 2025 month table, carryovers in and out), and the simplified method ($5 a square foot up to 300, averaged by month). An itemizer's business share of mortgage interest and real estate taxes comes off Schedule A. Schedule C line 30 is no longer referred out.
  - form-8283: values each noncash gift by Pub. 526 (good used condition, vehicles at the charity's sale price with Form 1098-C, property held a year or less at basis, appreciated long-term property flagged for the 30% limit), groups similar items, picks Section A or B, and checks the columns, appraisals and attachments. Schedule A line 12 takes its total; Schedule A no longer stops at "noncash over $500".
- Built in existing skills:
  - schedule-e: Pub. 527 Worksheet 5-1 for a home also rented out 15 days or more, with the Line 2b Worksheet. Before, these were referred out. Such a rental isn't a passive activity (IRC 469(j)(10)), so it skips Form 8582.
  - schedule-a: Pub. 936 points (deductible in the year paid, spread over the loan, refinancing, payoff, seller-paid points, × line 14 on a limited loan) and loans partly used for something else (Table 1 line 12, line 16 split to business, rental or investment, monthly mixed-use balances). Both were referred out before.
- Official answer keys added as unit tests (all match):
  - Pub. 587: Rene's daycare (17.12%; line 26 1,755), its two variations (17.86%, 20.55%), the deduction-limit example (1,400 of depreciation carried to 2026), and the simplified-method averages (125, 150, 175 square feet).
  - Pub. 526: the used car sold by the charity for 2,900, stock held 5 months (800), the thrift-store coat (50).
  - Pub. 936: points 60 then 240, refinance 67 and 550, payoff 800, funds-provided 750 and seller-paid 1,750, mixed-use averages 150,000 and 179,750, line 16 business allocation 15,000.
  - 2025 Schedule 8812 instructions: their only two examples have no dollar figures (a child who turned 17 on December 30, 2025; a nephew living in Mexico); both are tests in the dependents skill.
- Worked by hand from the lines (no IRS figures exist): Worksheet 5-1 (4 tests) and the Form 8829 lines not in Pub. 587's examples.
- Four new households: single-home-office-simplified, mfj-home-office-8829-itemizer, mfj-itemizer-noncash-car-and-clothes and mfj-vacation-home-worksheet-5-1. All match PolicyEngine on AGI, deduction, taxable income, tax, SE tax and QBI (cents of rounding; one $1.87 tax-table difference). PolicyEngine takes the profit, rental income and itemized amounts as inputs, so this checks the wiring.
- Not built, so not tested: the Form 8829 Line 11 Worksheet (itemizers with state and local taxes over $10,000) and casualty losses; Worksheet 5-1 casualty losses and days held out for rent but not rented; bargain sales, partial interests and private-foundation gifts on Form 8283; the 30% and 20% charity limits.

## 2026-12-05 (sixth run): Pubs 524, 527, 550 and 936 and the Form 8962 instructions; Pub. 936 Table 1
- Official answer keys added as unit tests (all match unless noted):
  - Schedule R (Pub. 524): the joint 66/64 return with AGI 14,630 (no credit), Jesse (900 x 15% = 135, limited to tax 46), Riley and Parker (no credit). The online Pub. 524 is the 2023 edition; the Schedule R amounts are fixed in the law, so they are the same for 2025.
  - Schedule E (Pub. 527): first-year depreciation 5,091, 1,241 and 2,005; the personal-use day tests (cottage, basement, guest bedroom, resort condo) all treated as homes and referred to Worksheet 5-1. Two differ by $1: the February 2020 house is 4,364 here and 4,363 in Pub. 527, and that example's Schedule E loss is (214) here, (213) there. Pub. 527 uses the Table 2-2d percentages (1/27.5 rounded to 3.636%); this skill figures depreciation itself, which Pub. 946 allows.
  - Form 8582 (Pub. 527): both special allowance examples (3,500 and 4,000 losses, all deducted).
  - Schedule D (Pub. 550): Bob and Shelly, a 7,000 loss: 3,000 deducted, 4,000 carried to 2026; with a 2,000 loss, 2,000 deducted.
  - Form 8962 (2025 instructions): line 4 for a family of 11 (68,860; Alaska 86,110; Hawaii 79,210), the line 5 examples (99, 185, 399, 401), Table 2 values and every Table 5 limit.
- Built: Pub. 936 Table 1 (qualified loan limit and deductible home mortgage interest) in schedule-a. Loans from before December 16, 2017 keep the $1,000,000 ($500,000) limit, later ones $750,000 ($375,000); line 14 to three places. Before, any mortgage over $750,000 was referred out; now the skill asks for each loan's date and average balance. Pub. 936's average balance example (2,500 at 9% = 27,778) is a test; it prints no filled-in Table 1, so those tests are worked by hand from its lines.
- Form 8962 line 5 is now its own function (drop digits after two decimals, cap at 401).
- Not built, so not tested: points on a loan over the limit, loans partly used for something else (both refer out), and Pub. 527 Worksheet 5-1 for homes rented out.

## 2026-12-05 (fifth run): Pubs 970, 503, 596, 915 and 969 worked examples; Schedule 1 line 8r
- Official answer keys added as unit tests (all match unless noted):
  - Form 8863 (Pub. 970): Bill, Jane's four scholarship choices, Jack and Kay, the joint phase-out at 165,000 (1,875), Judy's lifetime learning credit (900, 600, 900).
  - Form 2441 (Pub. 503): Jim and Sharon (2,750 of 3,300 counts), the remarried taxpayer (2,000), George (2,000 of 2,900), Randall (1,000 of 6,000).
  - EIC (Pub. 596): Cameron and Jordan Grey (6,614 on earned income, 6,498 on AGI: 6,498) and Jamie Smith (none).
  - Taxable social security (Pub. 915 Worksheet 1): single 2,990, Hopkins 0, Johnson 6,275, Kris Jones (separate, living together) 3,400.
  - Form 8889 (Pub. 969): Medicare from July at 65 (2,650) and the last-month rule for family coverage (8,550).
- Six new households run Pub. 970's Bill and Jane as full returns. Every printed figure matches, for example Jane with the whole scholarship excluded: tax 51, AOC 200 + 51, ACTC 1,700, EIC 4,204, refund 6,104; with 1,500 included: tax 201, AOC 800 + 201, EIC 3,964, refund 6,464.
- Found and fixed while doing this:
  - Schedule 1 line 8r (taxable scholarships not on a W-2) is now built. Before, any Schedule 1 line not handed over by another skill was referred out, and the pipeline ran Schedule 1 only when some other skill triggered it, so such a line could be dropped silently. The pipeline now runs Schedule 1 whenever a return has one.
  - Form 2441 input convention made explicit: expenses include care paid with dependent care benefits. Pub. 503's George "paid $2,900" with his employer paying the provider 1,000 more, so his total is 3,900.
  - The PolicyEngine cross-check capped PolicyEngine's nonrefundable child tax credit at tax less the child care credit only; Credit Limit Worksheet A also subtracts the education, saver's, foreign tax, elderly and home energy credits. With that fixed, Jane's 0 nonrefundable child tax credit (Pub. 970's figure) matches PolicyEngine. A tax-limited education credit now counts as an explained tax-table difference, as the saver's credit already did.
- Not built, so not tested: education credit recapture, the social security lump-sum election, and the HSA testing-period income in 2026.

## 2026-12-05 (fourth run): Pub 970, 590-A and 590-B worked examples; Pub 590-A Worksheet 1-5
- More official answer keys, encoded as unit tests (all match):
  - Pub. 970 chapter 4: joint, MAGI 185,000, 800 of student loan interest gives 400 and 2,750 gives 1,250; the "can you claim" examples.
  - Pub. 590-A: Worksheet 1-2 Example 2 (spousal IRA: spouse's line 5 compensation 38,500, deduction 5,250, 1,750 nondeductible); contribution limits (Gina, Danny, both spouses 53); the 500 excess contribution and its 30 tax; Worksheet 2-2 (MAGI 151,000: 0.067, 469, reduced Roth limit 6,540).
  - Pub. 590-B: Roth Form 8606 Part III for Ishmael's first-home distribution (lines 19-25c 85,500, 10,000, 75,500, 55,500, 20,000, 30,000, 0), Amelia's ordering, the Hibbard children's 500 taxable each; a 3,000 early distribution's 300.
- Two IRS examples disagree with their own instructions; the skills follow the instructions:
  - Pub. 590-A Worksheet 1-2 Example 1 shows 6,825 on line 4 (19,500 × 35%), but line 4 says to round up to the next $10: 6,830.
  - Pub. 590-A Worksheet 2-2's text says 6,530; its own worksheet and the round-up rule give 6,540.
- New: Pub 590-A Worksheet 1-5 in ira-deduction. An excess contribution left in the IRA from an earlier year is deductible up to this year's maximum deduction less this year's contributions (example: 1,500 maximum, 1,100 contributed, 400 carried in, 1,500 deducted). Before, it was only cleared on Form 5329 line 10 and never deducted.
- New household single-prior-excess-deducted-worksheet-1-5 (5,000 contributed, 1,000 left from 2024): deduction 6,000, Form 5329 line 14 0, no 6% tax. PolicyEngine matches AGI and the deduction (it takes the deduction as an input, so wiring only).
- Not built, so not tested: Worksheet 1-4 (earnings on a returned contribution), qualified charitable distributions with basis (Amy), and Roth conversion recapture on Form 5329 (Ishmael's line 1).

## 2026-12-05 (third run): IRS worked examples as tests; Pub 590-B Worksheet 1-1
- Forms with no PolicyEngine counterpart now also have official answer keys: the IRS's own worked examples, encoded as unit tests.
  - Form 8839: all four employer-benefit examples and the refundable/carryforward example in the 2025 instructions match (for example 20,000 of expenses: 5,000 refundable, 10,000 nonrefundable, 2,280 carried forward, 2,720 never claimable).
  - Schedule H: the Pub. 926 Mary Brown / Jane A. Oak example (3,360 of wages; 416.64 social security and 97.44 Medicare in total) matches to the dollar.
  - Form 8606: the Pub. 590-B Rose Green example (lines 13 and 17 460, line 14 340, line 18 4,540) matches.
  - Form 8911: its instructions have no worked example with figures; IRS scenario 13 remains its only outside check.
- The Rose Green example needed something that was referred out: Pub 590-B Worksheet 1-1, used when the IRA deduction is partly phased out and depends on how much of this year's distributions or conversions is taxable. Now built in ira-deduction, with its lines carried to Form 8606.
- New household single-conversion-phaseout-worksheet-1-1 (wages 80,000, covered, 7,000 contributed, basis 300, 5,000 converted, year-end 20,000): Worksheet 1-1 0.292, 1,460 nontaxable, MAGI 83,540, deduction 3,830, Form 8606 line 18 3,540. PolicyEngine matches the IRA deduction and AGI exactly (tax +3.80 from the tax table).

## 2026-12-05 (second run): form-8911; Schedule 3 line 6j; IRS ATS scenario 13
- Checked which unscored IRS scenarios could be added. Of 2, 3, 4 and 13, only 13 prints an answer key, and its one unbuilt form was 8911.
- form-8911: Schedule A per property (eligible census tract, main home, 30% up to $1,000 personal; 6% or 30% up to $100,000 business, which refers out to Form 3800); Part II limit = Form 1040 line 16 + Schedule 2 line 1z, less the foreign tax credit, the child tax credit and the other Schedule 3 credits, less the tentative minimum tax; unused personal credit is lost. Line 10 to Schedule 3 line 6j. Ends for property placed in service after June 30, 2026.
- Scenario 13 scored: 14 of 14 lines exact. Six use corrected values (standard deduction 31,500, not the draft's 30,000), with the draft's figures shown beside them. Even at 30,000, the 2025 Tax Table gives 161 on 1,620, not the draft's 162.
- PolicyEngine results unchanged (72 households, none unexplained).

## 2026-12-05: schedule-h; Schedule 2 line 9
- schedule-h:
  - Part I: social security (12.4%, $176,100 base) and Medicare (2.9%) once one employee's cash wages reach $2,800; Additional Medicare withholding (0.9% over $200,000 per employee); income tax withheld.
  - Exclusions: spouse, child under 21, parent (unless the parent exception applies), and an under-18 employee whose main occupation isn't household work.
  - Part II FUTA when any quarter of 2024 or 2025 reached $1,000 (family excluded; under-18 students included): Section A at 0.6%, or Section B with Worksheet 1 (90% credit for late state contributions) and Worksheet 2 (2025 credit reductions: California 1.2%, U.S. Virgin Islands 4.5%).
  - Line 26 to Schedule 2 line 9; reminders for Forms W-2/W-3, the EIN and estimated tax.
- PolicyEngine-US doesn't model household employment tax, so Schedule H is checked by hand. The cross-check's SE tax column now subtracts Schedule 2 line 9.

| household | result | vs PolicyEngine |
|---|---|---|
| mfj-nanny-schedule-h (wages 220,000; nanny 40,000) | 4,960 + 1,160 = 6,120; FUTA 42; Schedule 2 line 9 6,162 | AGI, taxable income, tax exact; Schedule H by hand |
| single-teen-sitter-and-cleaner-futa-only (16-year-old student 3,000 in Q3; cleaner 2,400) | no social security or Medicare; Q3 3,600 so FUTA on 5,400 = 32 | tax +6 (tax table); Schedule H by hand |

## 2026-12-03 (second run): form-4797; Schedule D lines 11 and 19, Schedule D Tax Worksheet, Form 6251 Part III lines 35-37, Schedule 1 line 4, entire dispositions on Form 8582
- form-4797:
  - The building goes in Part III (straight line, so line 26g is 0), the land in Part I, and appliances in Part III as section 1245 (ordinary recapture).
  - Property held 1 year or less goes in Part II; the 5-year lookback is on line 8.
  - Unrecaptured Section 1250 Gain Worksheet lines 1-9.
- schedule-d: line 11 from Form 4797; line 19 through worksheet lines 10-18.
- tax-computation: the 47-line Schedule D Tax Worksheet when line 19 is more than 0.
- form-6251: Part III takes its lines 13, 15, 20 and 27 from that worksheet and taxes line 19 at 25% (lines 35-37).
- schedule-e: depreciation in the year of sale is the months before the sale month plus half of it.
- form-8582: an entire, fully taxable disposition is nonpassive with an overall loss; with an overall gain, the gain is passive income that frees other losses.
- form-8960: line 5a now includes Schedule 1 line 4.

| household | result | vs PolicyEngine |
|---|---|---|
| single-rental-sale-unrecaptured-1250 (wages 120,000; rental bought 2019, sold August 2025 for 450,000 with 1,000 for appliances) | 2025 depreciation 6,250 (total 61,667); building gain 125,067 + land 34,600 = 159,667 to Schedule D, line 19 61,667; 1,000 recapture on Schedule 1 line 4; the gain frees the 4,000 suspended loss; tax 47,115 by the Schedule D Tax Worksheet; NIIT 2,987 | tax -0.08, NIIT -0.45 (rounding) |
| mfj-rental-sale-overall-loss-frees-suspended (condo sold for a 5,000 gain; 10,000 current loss and 30,000 suspended) | overall -35,000 is nonpassive: all 40,000 deducted; line 19 5,000 | exact |

## 2026-12-03: schedule-e, form-8582; Schedule 1 line 5, Form 8960 lines 4a/4b, K-1 SE and QBI
- schedule-e:
  - Part I, per property: personal-use tests (14 days / 10%; rented under 15 days as a home is left off; any personal days split expenses by days). Building depreciation uses GDS straight line, mid-month, by formula. Lines 21-26.
  - Part II: K-1 rows with passive and nonpassive columns; basis and at-risk question for losses.
  - Part III: K-1 (1041) income and estimated tax credited.
  - Line 41 to Schedule 1 line 5.
- form-8582 (the 2025 form replaced the worksheets with Parts IV-IX):
  - Parts IV and V; $25,000 special allowance, phased out 50% over $100,000 MAGI.
  - Parts VI-VIII allocate the allowance and the unallowed loss, giving the 2026 carryforward.
  - Exception test for when the form isn't needed.
- Wiring:
  - K-1 box 14 code A joins Schedule SE. K-1 and rental QBI join Form 8995, each row carrying its own share of the deductible SE tax.
  - Schedule E line 41 goes to Form 8960 line 4a; nonpassive K-1 business income is removed on line 4b.
  - Form 8582 MAGI is AGI from nonpassive items only, with the deductible SE tax added back.

| household | result | vs PolicyEngine |
|---|---|---|
| single-rental-income-depreciation (rent 24,000; building 275,000) | depreciation 10,000; line 41 300 | AGI exact |
| single-new-rental-first-year-loss (placed in service April; building 220,000) | 220,000 / 27.5 × 8.5 / 12 = 5,667; loss 5,667 allowed, no Form 8582 (exception) | AGI exact |
| mfj-rental-loss-phaseout (wages 120,000; loss 30,000) | line 8 15,000 allowed; 15,000 to 2026 | AGI exact (rental input) |
| mfj-two-rentals-no-allowance-carryforward (MAGI 200,000; A −12,000 with 3,000 prior, B +5,000) | line 11 5,000; line 26 0; 10,000 to 2026 | AGI exact |
| single-k1-partner-se-and-s-corp-qbi (partnership 60,000 with box 14 A; S corp 20,000) | SE tax 8,478; QBI deduction 12,002.20 (limited by taxable income) | SE +0.27, QBI −0.03 (PolicyEngine doesn't round) |
| mfj-passive-k1-rental-royalty-niit (wages 300,000; rent 15,000, royalty 5,000, LP K-1 25,000) | NII 45,000; NIIT 1,710 | exact |
| single-trust-k1-estimated-payment (trust K-1 4,000; 500 ES credited) | line 37 4,000; 500 on Form 1040 line 26 | AGI exact |
| single-condo-personal-use-days (63 rental, 7 personal) | expenses × 0.9; line 41 300 | AGI exact |

## 2026-12-02 (fourth run): form-8889, education-adjustments; Schedule 1 lines 8f, 11, 13, 21; Schedule 2 line 17c; Form 5329 Part VII
- form-8889: limit $4,300 / $8,550 prorated by eligible months (last-month rule = 12), +$1,000 at 55+ (line 3 if unmarried or self-only, line 7 if married with family coverage), family limit split between spouses, employer box 12 code W first, deduction = smaller of own contributions and what's left; distributions less qualified medical to line 8f with 20% (not after 65, disability or death). Excess contributions go to the new Form 5329 Part VII (6%).
- education-adjustments: educator expenses ($300 each) and the student loan interest worksheet ($2,500; $85,000-$100,000 / $170,000-$200,000; ratio to 3 places).
- Order: Form 8889 and educator expenses run before AGI, the IRA deduction and social security; student loan interest runs after both (its worksheet includes the IRA deduction; the social security worksheet leaves it out).

| household | result | vs PolicyEngine |
|---|---|---|
| single-hsa-employer-excess (self-only; 3,000 own + 1,500 employer) | deduction 2,800; 200 excess × 6% = 12 | HSA an input; by hand |
| mfj-hsa-family-55-catch-up (family; 58 and 45, both eligible) | 4,275 + 1,000 and 4,275 = 9,550 | HSA an input; AGI exact |
| single-hsa-nonqualified-distribution (3,000 out, 1,000 medical) | 2,000 to line 8f; 400 on Schedule 2 line 17c | by hand (no PolicyEngine HSA distribution input) |
| single-student-loan-phaseout (wages 92,500; interest 2,000) | ratio 0.500; 1,000 | exact |
| mfj-educators-and-student-loan (two teachers, 450 and 300; interest 2,500; wages 181,300) | educator 600; ratio 0.357; 1,607 | educator exact; SLI -1.33 |

## 2026-12-02 (third run): schedule-r, form-8839; Schedule 3 lines 6c and 6d
- schedule-r: Part I box from ages (65 = born before January 2, 1961), disability and filing status; lines 10-22; limit = Form 1040 line 18 − Schedule 3 lines 1, 2, 6l; to Schedule 3 line 6d. Runs after the foreign tax and child care credits; education, saver's, energy and child tax credit limits now subtract it.
- form-8839: Part III (employer benefits, W-2 box 12 code T) before AGI, taxable excess to Form 1040 line 1f; Part II credit up to $17,280 per child, phase-out $259,190-$299,190, new for 2025 up to $5,000 per child refundable (Form 1040 line 30), the rest nonrefundable (Schedule 3 line 6c) with carryforward. Runs after the child tax credit and before Form 5695 Part I.
- Finding: with the 2025 senior deduction, a 65+ filer under the Schedule R income limits almost never has taxable income, so the credit is $0 unless they itemize. Disabled filers under 65 can get a small credit.

| household | result | vs PolicyEngine |
|---|---|---|
| single-disabled-schedule-r (age 50, disability pay 16,000) | box 2; line 20 113, limited to tax 26 | +1 (tax table) |
| mfj-box6-schedule-r-no-tax (66 and disabled 55; AGI 20,000) | box 6; line 20 375, no tax, credit 0 | exact |
| ats8-retiree-mfs-lived-apart (72, AGI 17,800) | box 8; line 19 0 | exact |
| mfj-adoption-full-credit (wages 150,000; expenses 20,000) | 5,000 refundable + 12,280 nonrefundable | by hand |
| mfj-adoption-phaseout-special-needs (MAGI 279,190) | ratio 0.500; 8,640: 5,000 + 3,640 | by hand |
| mfj-adoption-employer-benefits (box 12 T 10,000; expenses 25,000) | 10,000 excluded; credit 15,000: 5,000 + 7,946 limited, 2,054 carried | by hand |
| mfj-adoption-tax-limited-carryforward (wages 60,000) | 5,000 refundable + 746; 11,534 carried to 2026 | by hand |

## 2026-12-02 (second run): ira-deduction, form-8606, form-5329; Schedule 1 line 20, Schedule 2 line 8
- ira-deduction: $7,000/$8,000 limit, compensation limit with the spousal IRA rule, workplace-plan phase-out (Pub 590-A Worksheets 1-1 and 1-2). Nondeductible part to Form 8606 line 1; excess to Form 5329.
- form-8606: Part I basis and pro-rata, Part II conversions, Part III Roth distributions. Line 10 to 5 places (form requires at least 3) so rounding can't hand back more than the basis.
- form-5329: Part I 10% (25% SIMPLE within 2 years) with exceptions 01-23; Parts III and IV 6% excess contributions, Roth limit by Worksheet 2-2. No form needed when the only tax is 10% on the full amount of code 1.
- retirement-distributions: no longer refers out IRA basis, code T without a pre-2021 Roth, codes 1, J and S. Runs twice around Form 8606 and splits the taxable amounts back across the 1099-Rs.

| household | result | vs PolicyEngine |
|---|---|---|
| single-backdoor-roth-clean (wages 200,000, covered; 7,000 contributed, 7,010 converted) | deduction 0; 8606 line 10 0.99857, line 18 = 10 taxable | IRA ded exact; conversion an input |
| single-backdoor-roth-pro-rata (same, 63,000 pre-tax IRA left at year end) | line 10 0.10000; 6,300 of 7,000 taxable; basis 6,300 carried | by hand |
| single-ira-deduction-partial (wages 84,000, covered) | 3,500 deductible, 3,500 basis | exact |
| single-ira-not-covered-full (age 52, not covered) | 8,000 deductible | exact |
| mfj-spousal-ira-spouse-covered (240,000 one earner, covered; spouse 7,000) | 4,200 deductible, 2,800 basis | exact |
| single-early-ira-distribution (age 40, IRA 20,000, code 1) | Schedule 2 line 8 2,000, box checked, no Form 5329 | by hand |
| single-early-exception-and-simple (15,000 code 1 with 5,000 education; 4,000 SIMPLE code S) | 1,000 + 1,000 = 2,000 | by hand |
| single-excess-roth-contribution (MAGI 158,000; Roth 7,000) | limit 3,270; excess 3,730 × 6% = 224 | by hand |
| mfj-early-roth-nonqualified (code J 40,000; 30,000 contributions) | 8606 line 25c 10,000 taxable; 10% = 1,000 | by hand |

## 2026-12-02: form-8959, form-8960; Schedule 2 lines 11 and 12
- form-8959: 0.9% on W-2 box 5 over the threshold (Part I) and on Schedule SE line 6 over what's left of it (Part II); withholding reconciliation (box 6 − 1.45% × box 5) to Form 1040 line 25c. Schedule SE no longer refers out high earners. Asks for box 5 and box 6 when they aren't given and wages could be near the threshold.
- form-8960: interest, ordinary dividends, Form 1040 line 7 gain, business income only when not materially participating; line 9b state income tax by the ratio method; 3.8% of the smaller of NII or MAGI over the threshold.
- Six existing high-income households had no W-2 box 5 or box 6; they now carry box 5 = wages and box 6 = 1.45% plus 0.9% over $200,000 per W-2, which is what an employer withholds.

| household | Form 8959 | Form 8960 | vs PolicyEngine |
|---|---|---|---|
| single-high-wages-admt-niit (wages 300,000; interest 10,000, dividends 20,000, gain 30,000) | 900 owed, 900 withheld | 2,280 (NII 60,000 < 160,000 excess) | exact |
| mfj-two-earners-admt-underwithheld (wages 180,000 + 150,000; dividends 20,000) | 720 owed, 0 withheld | 760 | exact |
| mfj-wages-and-business-admt (wages 220,000; spouse's business 90,000; interest 5,000) | Part II 478; 180 withheld on wages over 200,000 | 190 (business excluded) | AdMT -0.04 (rounding) |
| mfj-itemizer-iso-and-gains-amt | 450 owed, 900 withheld (one earner over 200,000, joint threshold 250,000) | 1,764 | NIIT -136 (line 9b) |

## 2026-12-01: form-8962; Schedule 3 lines 9, 10, 11; Schedule 2 line 1a
- form-8962: household income as a percent of the 2024 poverty line, the Table 2 applicable figure, annual or monthly columns, credit allowed vs advance payments; the net credit to Schedule 3 line 9 or the excess repayment, capped by Table 5, to Schedule 2 line 1a. Not-applicable taxpayers (dependent, MFS without the exception, under 100% without the Marketplace exception) repay up to the limit. Refers out shared policies, year-of-marriage, self-employed health insurance on a Marketplace plan, and months with other coverage eligibility.
- Schedule 3 line 10 (extension payment) and line 11 (excess social security: per person, two or more employers, each employer counted at most $10,918.20).
- Schedule 2 line 1a now feeds Form 1040 line 17, so the excess repayment raises line 18 and the credit limits that follow.

| household | Form 8962 | Schedule 3 / 2 | vs PolicyEngine |
|---|---|---|---|
| single-marketplace-net-ptc (wages 40,000; SLCSP 7,200, premium 6,000, APTC 4,800) | 265% → 0.0460; allowed 5,360 | line 9: 560 | exact |
| mfj-kid-marketplace-excess-aptc (wages 95,000, 1 child; SLCSP 18,000, premium 16,000, APTC 13,500) | 367% → 0.0768; allowed 10,704 | Schedule 2 line 1a: 2,796 (limit 3,250); CTC 2,200 still allowed | -4.75 (PolicyEngine uses 0.07675) |
| single-partial-year-marketplace (wages 70,000; 6 months) | 401% → 0.0850; 6 × 154 = 924 | line 1a: 876 (no limit) | not compared (PolicyEngine is annual); by hand |
| mfj-two-employers-excess-ss (wages 210,000 from two employers; extension payment 2,000) | none | line 11: 2,102; line 10: 2,000 | by hand |

## 2026-11-30 (fourth run): form-5695; Schedule 3 lines 5a and 5b
- form-5695 Part I (residential clean energy, 30%: solar, small wind, geothermal, batteries of 3 kWh or more, fuel cells at $1,000 per kW) with the 2024 carryforward in and the 2026 carryforward out; Part II (energy efficient home improvements: per-item caps, $1,200 total, heat pumps and biomass up to $2,000 more, QMID required). Both end after 2025.
- Order: Part II (5b) is limited before the child tax credit; Part I (5a) after it. The pipeline now runs Part II, then Schedule 8812, then Part I, then Schedule 3.

| household | 5a | 5b | vs PolicyEngine |
|---|---|---|---|
| single-solar-battery-heat-pump (wages 140,000; solar 25,000, 13.5 kWh battery 10,000; heat pump 12,000; windows 2,500; insulation 1,000) | 10,500 | 2,900 | exact |
| mfj-solar-tax-limited-carryforward (wages 60,000; solar 30,000) | 2,946 (6,054 carried to 2026) | 0 | +3 (tax table) |
| mfj-kids-heat-pump-and-ac (wages 120,000, 2 kids; heat pump 9,000, central air 5,000) | 0 | 2,600 (then CTC 4,400) | exact |

- PolicyEngine on its own adds Inflation Reduction Act home energy rebates (an $8,000 heat pump rebate) that these households didn't get. The comparison sets those rebates to 0.
- Not checked against PolicyEngine: QMID gaps, door caps, fuel cells, subsidies and the 2024 carryforward. These are covered by unit tests.

## 2026-11-30 (third run): form-1116
- form-1116: one form per category, passive (funds, foreign dividends and interest) and general (foreign wages). Lines 3a-3g apportion the standard deduction by gross income; Part III limit = regular tax x (line 17 / line 18); Part IV total to Schedule 3 line 1. Refers out other categories, itemized deductions, carryovers (Schedule B), foreign losses, Form 2555, interest allocation, high-taxed passive income, and qualified-dividend adjustments without the exception.
- foreign-tax-credit now hands off to form-1116 instead of referring out.

| household | Form 1116 lines (hand-checked) | credit |
|---|---|---|
| single-intl-fund-form-1116 (wages 90,000; fund foreign tax 800) | passive: 3f 0.0980, 3g 1,544, line 7 8,456, line 21 1,301 | 800 (tax paid is below the limit) |
| mfj-foreign-wages-and-fund-1116 (wages 150,000 incl. 30,000 UK with 6,000 tax; fund tax 250) | general: 3f 0.1948, line 7 23,864, line 21 3,214; passive: line 21 375 | 3,464 (general limited; 2,786 excess, carryover needs Schedule B) |

- PolicyEngine: AGI, deduction and taxable income match on both. Its foreign tax credit isn't compared on these two because it takes the credit as an input with no Form 1116 limit.
- Fixed: the qualified-dividend worksheet returns integer line keys; form-1116 read string keys and missed that the worksheet was used. Now accepts either; test added.
- ATS 8 and 12 still pass; all other households unchanged.

## 2026-11-30 (second run): form-8862, form-8880, foreign-tax-credit; Schedule 3 lines 1 and 4
- form-8862: decides, per credit, whether the form is needed (not after a math error, not after a later allowed claim, not for childless EIC when the only problem was a child) and applies the 2-year and 10-year bans. It fills lines 1-19b. The EIC, CTC and AOTC skills now take its result instead of referring out: banned means $0, and children or students who fail a line are dropped. Contesting a ban is referred out, because it needs a mailed return.
- form-8880 (saver's credit): checks each person's eligibility (born after January 1, 2008, dependent or student can't claim). Takes IRA, ABLE and plan deferrals less distributions since 2023, capped at $2,000 a person, with both spouses' distributions in both columns on a joint return. The 2025 rate table runs from $23,750 to $79,000. The tax limit is line 18 less Schedule 3 lines 1-3, 6d and 6l. The credit goes to Schedule 3 line 4.
- foreign-tax-credit: the election to skip Form 1116 (foreign tax of $300 or less, $600 joint; passive income only; reported on 1099-DIV or 1099-INT; 16-day holding period), limited to regular tax, to Schedule 3 line 1. Anything else was referred to Form 1116 (built in the third run). Form 2441, 8863 and 8880 tax limits now subtract it.

| household | saver's credit | foreign tax credit | vs PolicyEngine |
|---|---|---|---|
| single-savers-credit-roth-ira (AGI 22,000, Roth IRA 2,500) | 628 (rate 0.5, limited by tax) | 0 | +3: PolicyEngine's tax is $3 lower (exact formula vs IRS tax table), so its limit is lower |
| mfj-savers-credit-two-earners (AGI 49,000, Roth IRAs 2,000 + 1,000) | 600 (rate 0.2) | 0 | exact |
| single-fund-foreign-tax-election (AGI 62,000, fund foreign tax 140) | 0 | 140 | exact, but PolicyEngine takes the foreign tax as an input, so this checks wiring only |

- Form 8862 has no independent check (PolicyEngine doesn't model it). Unit tests cover each line's consequence, the bans and the exceptions. A pipeline regression test (harness/test_pipeline_8862.py) checks one household end to end:
  - a child with 150 days of residency drops the EIC from 7,152 to 4,328;
  - a reckless-disregard ban gives $0;
  - a child failing line 14 drops the ACTC from 2,925 to 1,700;
  - all-yes answers match the no-disallowance result.
- Correction: the two earlier runs reported 21 and 24 households; the true counts were 22 and 25; every household was run and compared, only the stated count was wrong.

## 2026-11-30: form-8863 (education credits) and Schedule 3 line 3
- American opportunity credit per student: 100% of the first $2,000 plus 25% of the next $2,000 of adjusted expenses (tuition, fees, course materials, less tax-free assistance and refunds). The lines 23-26 tests are checked, plus TIN and school EIN. 40% is refundable to 1040 line 29, withheld when the line 7 under-24 conditions apply. Lifetime learning credit: 20% of up to $10,000 per return. Phase-out over $80,000-$90,000 MAGI ($160,000-$180,000 joint), rounded to 3 decimals. The Credit Limit Worksheet limits the nonrefundable part to tax less Schedule 3 lines 1, 2, 6d and 6l, which then goes to Schedule 3 line 3.
- Schedule 8812 now limits the child tax credit after education credits, as Credit Limit Worksheet A does.

| household | AOTC refundable (line 29) | nonrefundable education (Sch 3 line 3) | vs PolicyEngine |
|---|---|---|---|
| mfj-college-student-aotc (AGI 120,000, one 19-year-old student, $6,000 adjusted) | 1,000 | 1,500 | exact |
| hoh-aotc-phaseout (AGI 85,000, one student, $5,000) | 500 | 750 (phase-out 0.500) | exact |
| single-grad-student-llc (AGI 40,000, graduate student, $12,000) | 0 | 2,000 (lifetime learning) | exact |

- The under-24 refundable restriction, the two-student mix, the tax limit, the 4-prior-years bar and the missing-EIN or missing-1098-T questions are covered by unit tests. PolicyEngine wasn't used to check these.

## 2026-11-29: family credits (dependents, schedule-8812, earned-income-credit, form-2441, schedule-3)
- dependents: qualifying child and qualifying relative tests (age, relationship, residency, support, gross income under $5,200, tie-breaker inputs, Form 8332 release), and which credits each person counts for.
- schedule-8812: CTC $2,200 per child, ODC $500, phase-out above $200,000 / $400,000 joint, ACTC up to $1,700 per child (15% of earned income over $2,500, or the 3+ children method).
- earned-income-credit: 2025 Rev. Proc. 2024-40 amounts; credit figured from the EIC Table ($50 bands, midpoint rule) and checked against 88 printed table values; investment income limit $11,950; childless age 25 to 64; Form 8862 cases referred out.
- form-2441: 20% to 35% of up to $3,000 / $6,000; employer benefit exclusion (Part III, W-2 box 10) to 1040 line 1e; deemed earned income for a student or disabled spouse; missing provider TIN raised as a question.
- schedule-3: lines 2, 8 and 15; other credits referred out.

| household | CTC/ODC | ACTC | EIC | care credit | vs PolicyEngine |
|---|---|---|---|---|---|
| hoh-two-kids-eic-child-care (wages 22,000, 2 kids, care 3,000) | 0 | 2,925 | 7,152 | 0 (no tax) | exact |
| hoh-wages (1 child) | 2,200 | 0 | 0 | 0 | exact |
| mfj-three-kids-and-teen-actc (wages 35,000, 3 under 17 plus a 17-year-old) | 353 | 4,875 | 7,087 | 0 | CTC +3 (tax table), EIC -4.98 |
| mfj-two-kids-ctc-phaseout-child-care (AGI 420,000, care 9,000) | 3,400 | 0 | 0 | 1,200 | exact |
| single-childless-eic (age 30, wages 12,000) | 0 | 0 | 542 | 0 | EIC -1.43 |

- PolicyEngine's non-refundable CTC is before the tax liability limit; the comparison caps it at tax minus the child care credit, as Credit Limit Worksheet A does.
- hoh households now carry a qualifying child; without one, head of household raises a question instead of being accepted.
- ATS 8 and 12 still pass; all earlier households unchanged.

## 2026-11-29: form-6251 (alternative minimum tax)
- Runs on every return after the regular tax. Adds back the standard deduction or Schedule A taxes, the senior deduction, incentive stock option spreads and private activity bond interest; 2025 exemption with 25% phase-out; 26%/28% rates; Part III capital gain rates. Result goes to Schedule 2 line 2; schedule-2 now runs on every return.
- New households single-iso-exercise-amt and mfj-itemizer-iso-and-gains-amt (the second exercises Part III and the $40,000 SALT add-back).
- Removed the "AMT not built" flag from every return.

## 2026-11-28: retirement-distributions, social-security-benefits, schedule-1a
- ATS scenario 8: Roth IRA code Q (35,800, taxable 0), code G direct rollover (20,300, taxable 10,300 as box 2a states), Social Security 1,000 (taxable 0, matching the scenario's own note), REIT capital gain distribution 7,500 on line 7a. AGI 17,800, deduction 17,350, taxable income 450 (all at the 0% capital gain rate), tax 0, refund 2,555.
- Found and fixed a gap: the 2025 enhanced senior deduction (Schedule 1-A, $6,000 per person born before Jan 2, 1961) was missing. New household mfj-retirees-ss-taxable now matches PolicyEngine on AGI, taxable Social Security, deduction and taxable income.

## 2026-11-28: self-employment skills (schedule-c, schedule-se, form-7206, form-8995, schedule-1, schedule-2)
- ATS scenario 12 runs with nothing handed over.
- 12 lines match the IRS test return exactly. 8 differ because the IRS test return uses QBI = Schedule C profit (24,328) with no reductions. The 2025 Form 8995 instructions and Reg. 1.199A-3(b)(1)(vi) reduce QBI by the deductible half of SE tax (1,719) and SE health insurance (1,000): QBI 21,609, deduction 4,321.80, taxable income 102,373, tax 17,436, amount owed 6,430 (IRS shows 6,310). PolicyEngine-US independently gives the same.
- IRS erratum: Schedule SE line 9 prints 62,722; arithmetic gives 70,222 (no effect on tax).

## 2026-11-28: schedule-b and schedule-d
- All households run interest and dividends through schedule-b; gain households run their sale through schedule-d.
- New household single-capital-loss-limit: net loss 6,500, 3,000 allowed, 3,500 short-term carried to 2026.

## 2026-11-27: first run (form-1040, filing-status-dependents, schedule-a, tax-computation)
- 11 households identical to PolicyEngine on AGI, deduction and taxable income. Tax computation reproduces 48 printed IRS tax table values.

## What this does and does not show
- It shows the built skills agree with IRS answer keys where they exist (scenarios 8, 12 and 13) and with an independent model on 129 households, plus the IRS's worked examples for the IRA deduction, taxable social security, the EIC, Forms 2441, 5329, 8283, 8582, 8606, 8829, 8839, 8863, 8889 and 8962, Schedules D, E, H and R, Pub. 936 (average balance, points and mixed-use loans), Pub. 526's charity limits, the student loan interest deduction, Forms 2210, 8615, 8814, 8936 and 8949, Pub. 550's wash sales and Pub. 537's installment sales. Forms 4952, 4562, 4684 and 7203 have no IRS worked examples with figures; they are checked by hand-worked tests and, where PolicyEngine models them, its comparison.
- It does not show correctness for anything referred out, for 2026 rules, or for scenarios whose box mapping was inferred from text extraction (a second reader is still needed for scenarios 8 and 12).
- IRS worked examples now cover the EIC, child care and education credits (Pubs. 596, 503, 970); there is none yet for the child tax credit on its own, the saver's credit or the foreign tax credit, which are checked against PolicyEngine, and Form 1116 by hand. Form 8862 has unit tests only.
