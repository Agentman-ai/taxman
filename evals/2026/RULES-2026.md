# Tax year 2026 rules review (draft)

Every 2026 rules file is marked `"status": "draft"`. Changed values cite their 2026 source; unchanged values say why they don't change.
Sources are the IRS 2026 drafts at irs.gov/pub/irs-dft as of December 11, 2026, Rev. Proc. 2025-32, Rev. Proc. 2025-25, Rev. Proc. 2025-19, Notice 2025-67, Notice 2026-10, Announcement 2026-11, Rev. Proc. 2026-15 and the SSA 2026 determinations.

## Added after the first 2026 draft (2026.0.11)

| Skill | 2026 rule | Source |
|---|---|---|
| form-4684 | A state-declared disaster qualifies like a federally declared one (`kind: "state_disaster"`); $100 / $500, 10% of AGI unchanged; the net qualified disaster loss is a deduction beside the standard deduction (same total on line 12e). The qualified disaster window is still the 2025 one. | Form 4684 (2026 draft) Section A heading, lines 11, 15, 17, 18; 2026 Instructions for Form 1040 (draft), What's New and line 12e; 2025 Instructions for Form 4684 for the window (2026 not posted) |
| form-5695 | Both credits ended after 2025. Only lines 1-4: the 2025 carryforward (2025 Form 5695 line 16, fact `residential_clean_energy_carryforward_2025`), limited by the same credits as 2025 less line 5b; the rest carries to 2027. New 2026 expenditures are referred out. | Form 5695 (2026 draft); Instructions for Form 5695 (2026 draft), Termination of credits, Limit Worksheet |
| form-8835 | Pre-2022 wind, closed-loop biomass and geothermal: 3.1 cents per kWh (was 3.0); other rates, the 5x multiplier, bonuses, bond reduction and construction-before-2025 rule unchanged. | Instructions for Form 8835 (2026 draft), What's New, Credit rates; Form 8835 (2026 draft) |
| schedule-j | Base years 2023, 2024 and 2025, each at its own Tax Rate Schedules, Qualified Dividends and Capital Gain limits and Schedule D Tax Worksheet line 19; divisor 3.0. | Schedule J (2026 draft) lines 5-16; 2026 Instructions for Schedule J (draft); Rev. Proc. 2024-40 for 2025 |

## Added in 2026.0.13

| Skill | 2026 rule | Source |
|---|---|---|
| form-1062 | Section 1062 election: tax on qualified farmland gain paid in 4 equal installments; line 14 to Schedule 3 line 13e, 25% of it (line 15) to Form 1040 line 24b. Tax years beginning after July 4, 2025, so no 2025 rules. | Form 1062 (Rev. December 2026) and its instructions (drafts); Schedule 3 (2026 draft) line 13e; Form 1040 (2026 draft) lines 24b-24c |
| form-1040 (Schedule 3-A) | Federal public benefit = Form 1040 lines 27a-30 less (line 24a less Schedule 2 line 20); allowed (line 32b = 0) for a U.S. citizen, U.S. national or qualified alien who wants it. | Schedule 3-A (Form 1040) 2026 draft, lines 1a-8 (instructions not yet posted) |
| form-4562 | Qualified production property: elective 100% special allowance for the production part of a nonresidential building placed in service after July 4, 2025 and before 2031, construction begun after January 19, 2025. | Instructions for Form 4562 (draft), What's New and Qualified production property; IRC 168(n) |
| schedule-1 | Line 8b gambling winnings (W-2G box 1); box 4 withholding to Form 1040 line 25c. | Schedule 1 (2026 draft) line 8b; Form 1040 (2026 draft) line 25c |

## Values

| Skill | Key | Change | 2026 value | Source or reason |
|---|---|---|---|---|
| tax-computation | rate_schedule | changed | 2026 Tables 1-4 | Rev. Proc. 2025-32 sec. 4.01, Tables 1 to 4. Each row: income over, base tax, rate on the excess |
| tax-computation | table_limit.value | changed | 100000 | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), line 16: Tax Table under $100,000 |
| tax-computation | table_bands.value | changed | [[0, 5, 5], [5, 25, 10], [25, 3000, 25], [3000, 100000, 50]] | 2026 Tax Table (2026 draft, irs.gov/pub/irs-dft): same bands as 2025 (checked row by row against the draft table) |
| tax-computation | zero_rate_max.by_filing_status | changed | {"single": 49450, "mfs": 49450, "mfj": 98900, "qss": 98900, "hoh": 66200} | Rev. Proc. 2025-32 sec. 4.03 |
| tax-computation | fifteen_rate_max.by_filing_status | changed | {"single": 545500, "mfs": 306850, "mfj": 613700, "qss": 613700, "hoh": 579600} | Rev. Proc. 2025-32 sec. 4.03 |
| tax-computation | sdtw_line_19.by_filing_status | changed | {"single": 201775, "mfs": 201775, "mfj": 403550, "qss": 403550, "hoh": 201750} | Rev. Proc. 2025-32 sec. 4.01: top of the 24% bracket (Schedule D Tax Worksheet line 19) |
| tax-computation | gain_rates | unchanged |  | Statutory rates (IRC 1(h)), not indexed |
| tax-computation | unrecaptured_1250_rate | unchanged |  | Statutory rates (IRC 1(h)), not indexed |
| tax-computation | collectibles_rate | unchanged |  | Statutory rates (IRC 1(h)), not indexed |
| filing-status-dependents | basic_standard_deduction.by_filing_status | changed | {"single": 16100, "mfs": 16100, "mfj": 32200, "qss": 32200, "hoh": 24150} | Rev. Proc. 2025-32 sec. 4.14(1) |
| filing-status-dependents | additional_amount.by_filing_status | changed | {"single": 2050, "hoh": 2050, "mfj": 1650, "mfs": 1650, "qss": 1650} | Rev. Proc. 2025-32 sec. 4.14(3) |
| filing-status-dependents | dependent_minimum.value | changed | 1350 | Rev. Proc. 2025-32 sec. 4.14(2) |
| filing-status-dependents | dependent_earned_income_add_on.value | changed | 450 | Rev. Proc. 2025-32 sec. 4.14(2) |
| filing-status-dependents | dependent_earned_income_test.value | changed | 900 | Rev. Proc. 2025-32 sec. 4.14(2): $1,350 minus $450 |
| filing-status-dependents | age_65_born_before.value | changed | "1962-01-02" | 2026 Form 1040 (2026 draft, irs.gov/pub/irs-dft), line 12d |
| filing-status-dependents | chart_check | changed | 2026 chart | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), Standard Deduction Chart for People Who Were Born Before January 2, 1962, or Were Blind |
| filing-status-dependents | charitable_nonitemizer | new | $1,000 / $2,000 | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), line 12f: cash gifts to qualifying organizations, up to $1,000 ($2,000 married filing jointly); not to 509(a)(3) organizations or donor-advised funds; IRC 170(p) (OBBBA sec. 70424) |
| dependents | qr_gross_income_limit.value | changed | 5300 | Rev. Proc. 2025-32 sec. 4.23 |
| dependents | qc_age_limit | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | ctc_age_limit | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | eic_qc_age_limit | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | care_age_limit | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | qc_relationships | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | qr_relatives_not_living_with | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| dependents | residency_countries_ok | unchanged |  | Statutory (IRC 152, 24, 32, 21), not indexed |
| earned-income-credit | table | changed | 2026 EIC amounts | Rev. Proc. 2025-32 sec. 4.06(1) |
| earned-income-credit | investment_income_limit.value | changed | 12200 | Rev. Proc. 2025-32 sec. 4.06(2) |
| earned-income-credit | table_band | unchanged |  | 2026 EIC Table keeps $50 ranges |
| education-adjustments | educator_limit_per_person.value | changed | 350 | Rev. Proc. 2025-32 sec. 4.12 |
| education-adjustments | student_loan_phaseout_start.value | changed | {"single": 85000, "hoh": 85000, "qss": 85000, "mfj": 175000} | Rev. Proc. 2025-32 sec. 4.29: phase-out from $85,000 ($175,000 joint) |
| education-adjustments | student_loan_divisor.value | changed | {"single": 15000, "hoh": 15000, "qss": 15000, "mfj": 30000} | Rev. Proc. 2025-32 sec. 4.29: gone at $100,000 ($205,000 joint) |
| education-adjustments | student_loan_max | unchanged |  | Statutory $2,500 (IRC 221(b)(1)); worksheet layout |
| education-adjustments | ratio_places | unchanged |  | Statutory $2,500 (IRC 221(b)(1)); worksheet layout |
| education-adjustments | magi_subtract_schedule_1_lines | unchanged |  | Statutory $2,500 (IRC 221(b)(1)); worksheet layout |
| form-2210 | due_dates.value | changed | ["2026-04-15", "2026-06-15", "2026-09-15", "2027-01-15"] | 2026 Form 2210 (2026 draft, irs.gov/pub/irs-dft), Part III columns (a)-(d) |
| form-2210 | column_windows.value | changed | [["0001-01-01", "2026-04-15"], ["2026-04-16", "2026-06-15"], ["2026-06-16", "2026-09-15"], ["2026-09-16", "2027-01-15"]] | 2026 Instructions for Form 2210 (2026 draft, irs.gov/pub/irs-dft), line 11 |
| form-2210 | rate_periods.value | changed | [{"start": "2026-04-15", "end": "2026-06-30", "rate": "0.06"}, {"start": "2026-06-30", "end": "2026-09-30", "rate": "0.0 | IRS underpayment rates for individuals: 6% April-June 2026 (Rev. Rul. 2026-5), 7% July-September 2026 (IRB 2026-22), 7% October-December 2026 (Rev. Rul. 2026-15), 8% January-March 2027 (Rev. Rul. 2026-25, IR-2026-144) |
| form-2210 | return_payment_by_january_31.value | changed | "2027-01-31" | 2026 Instructions for Form 2210 (2026 draft, irs.gov/pub/irs-dft), line 11 |
| form-2210 | schedule_ai.ss_limit | changed | 46,125 / 76,875 / 123,000 / 184,500 | 2026 Form 2210 (2026 draft, irs.gov/pub/irs-dft), Schedule AI line 29 |
| form-2210 | minimum_owed | unchanged |  | Statutory (IRC 6654(d), (e)), not indexed |
| form-2210 | current_year_share | unchanged |  | Statutory (IRC 6654(d), (e)), not indexed |
| form-2210 | prior_year_share | unchanged |  | Statutory (IRC 6654(d), (e)), not indexed |
| form-2441 | decimal_table | changed | 2026 two-table phaseout | 2026 Instructions for Form 2441 (2026 draft, irs.gov/pub/irs-dft), line 8, 2026 Phaseout Schedule (OBBBA sec. 70405): 50% to $15,000, down 1 point per $2,000 to 35%; above $150,000 joint ($75,000 other) down 1 point per $4,000 ($2,000) to 20% |
| form-2441 | benefit_exclusion.value | changed | 7500 | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New: dependent care benefits exclusion $7,500 ($3,750 married filing separately) |
| form-2441 | expense_limit | unchanged |  | Statutory $3,000/$6,000 and $250/$500 (IRC 21(c), 21(d)(2)); 2026 Form 1040 instructions: credit amount remains $3,000 ($6,000) |
| form-2441 | deemed_earned_income_student_or_disabled_spouse | unchanged |  | Statutory $3,000/$6,000 and $250/$500 (IRC 21(c), 21(d)(2)); 2026 Form 1040 instructions: credit amount remains $3,000 ($6,000) |
| form-2555 | max_exclusion.value | changed | 132900 | Rev. Proc. 2025-32 sec. 4.39; 2026 Form 2555 (2026 draft, irs.gov/pub/irs-dft) |
| form-2555 | housing_base | changed | {"full_year": 21264, "per_day": "58.26", "source": "2026 Form 2555 (2026 draft, irs.gov/pub/irs-dft), line 32: $58.26 pe | 2026 Form 2555 (2026 draft, irs.gov/pub/irs-dft), line 32: $58.26 per day ($21,264 for 365 days), 16% of $132,900 |
| form-2555 | housing_limit | changed | {"full_year": 39870, "per_day": "109.23", "source": "2026 Instructions for Form 2555 (2026 draft, irs.gov/pub/irs-dft),  | 2026 Instructions for Form 2555 (2026 draft, irs.gov/pub/irs-dft), line 29b: $39,870 (30% of $132,900), $109.23 per day |
| form-2555 | days_in_year | unchanged |  | 2026 has 365 days; statutory tests |
| form-2555 | physical_presence_days | unchanged |  | 2026 has 365 days; statutory tests |
| form-2555 | capital_business_share | unchanged |  | 2026 has 365 days; statutory tests |
| form-4137 | social_security_wage_base.value | changed | 184500 | SSA 2026 contribution and benefit base (ssa.gov/oact/cola/cbb.html): $184,500 |
| form-4137 | rates and other amounts | unchanged |  | Statutory rates (IRC 1401, 3101), not indexed |
| form-8919 | social_security_wage_base.value | changed | 184500 | SSA 2026 contribution and benefit base (ssa.gov/oact/cola/cbb.html): $184,500 |
| form-8919 | rates and other amounts | unchanged |  | Statutory rates (IRC 1401, 3101), not indexed |
| schedule-se | social_security_wage_base.value | changed | 184500 | SSA 2026 contribution and benefit base (ssa.gov/oact/cola/cbb.html): $184,500 |
| schedule-se | optional_methods | changed | 7,560 / 11,340 / 8,186 | 2026 Schedule SE (2026 draft, irs.gov/pub/irs-dft), Part II, line 14 ($7,560) and the farm and nonfarm optional method tests ($11,340; $8,186; 72.189%) |
| schedule-se | rates and other amounts | unchanged |  | Statutory rates (IRC 1401, 3101), not indexed |
| schedule-h | social_security_wage_base.value | changed | 184500 | SSA 2026 contribution and benefit base (ssa.gov/oact/cola/cbb.html): $184,500 |
| schedule-h | cash_wage_threshold.value | changed | 3000 | SSA 2026 determinations (Federal Register 2025-19763): coverage threshold for domestic workers $3,000 |
| schedule-h | state_contribution_due.value | changed | "2027-04-15" | 2026 Schedule H (2026 draft, irs.gov/pub/irs-dft), line 11 |
| schedule-h | credit_reduction.value | changed | {"CA": "0.015"} | U.S. Department of Labor, Final 2026 FUTA credit reductions (rev. 11-10-26): California 1.5%; the Virgin Islands repaid its loans (0%) |
| schedule-h | additional_medicare_wage_threshold | unchanged |  | Statutory, not indexed |
| schedule-h | futa_quarter_threshold | unchanged |  | Statutory, not indexed |
| schedule-h | futa_wage_base | unchanged |  | Statutory, not indexed |
| form-4562 | section_179 | changed | 2,560,000 / 4,090,000 | Rev. Proc. 2025-32 sec. 4.24 |
| form-4562 | special_allowance | changed | 1.0 / 0.2 | 2026 Instructions for Form 4562 (2026 draft, irs.gov/pub/irs-dft), line 14: 100% for property acquired after January 19, 2025; 20% for property acquired before January 20, 2025 and placed in service in 2026 (IRC 168(k)(6) phase-down). The 40% election applied only to the first tax year ending after January 19, 2025. |
| form-4562 | passenger_auto_limits | changed | 20,300/19,800/11,900/7,160 | Rev. Proc. 2026-15, Tables 1 and 2: passenger automobiles placed in service in 2026 |
| form-4562 | suv_section_179_limit.value | changed | 32000 | Rev. Proc. 2025-32 sec. 4.24 |
| form-4562 | macrs_percent_tables | unchanged |  | Pub. 946 tables and statutory tests, unchanged |
| form-4562 | ads_straight_line | unchanged |  | Pub. 946 tables and statutory tests, unchanged |
| form-4562 | methods | unchanged |  | Pub. 946 tables and statutory tests, unchanged |
| form-4562 | mid_quarter_test_share | unchanged |  | Pub. 946 tables and statutory tests, unchanged |
| form-4562 | passenger_auto_max_gvw | unchanged |  | Pub. 946 tables and statutory tests, unchanged |
| form-5329 | roth_phaseout.value | changed | {"mfj": [242000, 252000], "qss": [242000, 252000], "mfs_lived_with_spouse": [0, 10000], "other": [153000, 168000]} | Notice 2025-67: Roth IRA phase-out $242,000-$252,000 joint, $153,000-$168,000 single and head of household |
| form-5329 | early_rate | unchanged |  | Statutory, not indexed |
| form-5329 | simple_two_year_rate | unchanged |  | Statutory, not indexed |
| form-5329 | excess_rate | unchanged |  | Statutory, not indexed |
| form-5329 | early_age | unchanged |  | Statutory, not indexed |
| form-5329 | exception_codes | unchanged |  | Statutory, not indexed |
| form-5329 | plans_only_codes | unchanged |  | Statutory, not indexed |
| form-5329 | ira_only_codes | unchanged |  | Statutory, not indexed |
| form-5329 | roth_rounding | unchanged |  | Statutory, not indexed |
| form-6251 | exemption.by_filing_status | changed | {"single": 90100, "hoh": 90100, "mfj": 140200, "qss": 140200, "mfs": 70100} | Rev. Proc. 2025-32 sec. 4.10 |
| form-6251 | phaseout_start.by_filing_status | changed | {"single": 500000, "hoh": 500000, "mfj": 1000000, "qss": 1000000, "mfs": 500000} | Rev. Proc. 2025-32 sec. 4.10; IRC 55(d)(4) as amended by OBBBA sec. 70107 |
| form-6251 | phaseout_rate.value | changed | "0.50" | 2026 Instructions for Form 6251 (2026 draft, irs.gov/pub/irs-dft), Exemption Worksheet (exemption gone at $680,200 single, $1,280,400 joint, $640,200 separate: 50%) |
| form-6251 | mfs_addback | changed | 640,200 / 780,400 / 70,100 / 50% | 2026 Instructions for Form 6251 (2026 draft, irs.gov/pub/irs-dft), line 4: married filing separately over $640,200 adds 50% of the excess, $70,100 at $780,400 or more |
| form-6251 | rate_breakpoint.by_filing_status | changed | {"single": 244500, "hoh": 244500, "mfj": 244500, "qss": 244500, "mfs": 122250} | Rev. Proc. 2025-32 sec. 4.10 |
| form-6251 | rate_breakpoint_subtract.by_filing_status | changed | {"single": 4890, "hoh": 4890, "mfj": 4890, "qss": 4890, "mfs": 2445} | 2% of the 28% breakpoint ($244,500; $122,250 separate) |
| form-6251 | zero_rate_max.by_filing_status | changed | {"single": 49450, "mfs": 49450, "mfj": 98900, "qss": 98900, "hoh": 66200} | Rev. Proc. 2025-32 sec. 4.03 |
| form-6251 | fifteen_rate_max.by_filing_status | changed | {"single": 545500, "mfs": 306850, "mfj": 613700, "qss": 613700, "hoh": 579600} | Rev. Proc. 2025-32 sec. 4.03 |
| form-6251 | rates | unchanged |  | Statutory, not indexed |
| form-6251 | atnold_limit | unchanged |  | Statutory, not indexed |
| form-7206 | long_term_care_limit_by_age | changed | 500/930/1,860/4,960/6,200 | Rev. Proc. 2025-32 sec. 4.27; 2026 Form 7206 (2026 draft, irs.gov/pub/irs-dft), line 2 |
| form-7206 | ratio_places | unchanged |  | Form layout |
| form-8839 | max_per_child.value | changed | 17670 | Rev. Proc. 2025-32 sec. 4.04; 2026 Form 8839 (2026 draft, irs.gov/pub/irs-dft) |
| form-8839 | phaseout_start.value | changed | 265080 | Rev. Proc. 2025-32 sec. 4.04 |
| form-8839 | refundable_per_child.value | changed | 5120 | Rev. Proc. 2025-32 sec. 4.04(3) |
| form-8839 | phaseout_divisor | unchanged |  | Statutory $40,000 range (IRC 23(b)(2)); 2026 Form 8839 draft keeps the layout |
| form-8839 | ratio_places | unchanged |  | Statutory $40,000 range (IRC 23(b)(2)); 2026 Form 8839 draft keeps the layout |
| form-8839 | carryforward_years | unchanged |  | Statutory $40,000 range (IRC 23(b)(2)); 2026 Form 8839 draft keeps the layout |
| form-8839 | credit_limit_subtract | unchanged |  | Statutory $40,000 range (IRC 23(b)(2)); 2026 Form 8839 draft keeps the layout |
| form-8839 | to_lines | unchanged |  | Statutory $40,000 range (IRC 23(b)(2)); 2026 Form 8839 draft keeps the layout |
| form-8880 | rate_table | changed | 2026 table to $80,500 | Notice 2025-67 (IRC 25B(b)); 2026 Form 8880 (2026 draft, irs.gov/pub/irs-dft), line 10 table |
| form-8880 | per_person_cap | unchanged |  | Statutory $2,000 (IRC 25B(a)) |
| form-8880 | student_months | unchanged |  | Statutory $2,000 (IRC 25B(a)) |
| form-8889 | limit.value | changed | {"self": 4400, "family": 8750} | Rev. Proc. 2025-19; 2026 Instructions for Form 8889 (2026 draft, irs.gov/pub/irs-dft) |
| form-8889 | age_55_born_on_or_before.value | changed | "1971-12-31" | 55 or older at the end of 2026 |
| form-8889 | age_65_all_year_born_on_or_before.value | changed | "1961-01-01" | 65 on January 1, 2026 covers all of 2026 |
| form-8889 | catch_up | unchanged |  | Statutory $1,000 (IRC 223(b)(3)), not indexed |
| form-8889 | additional_tax_rate | unchanged |  | Statutory $1,000 (IRC 223(b)(3)), not indexed |
| form-8889 | testing_period_rate | unchanged |  | Statutory $1,000 (IRC 223(b)(3)), not indexed |
| form-8889 | to_lines | unchanged |  | Statutory $1,000 (IRC 223(b)(3)), not indexed |
| form-8959 | box5_screen_deferral_allowance | changed | 35750 | Notice 2025-67: 2026 elective deferral $24,500 plus the age 60-63 catch-up $11,250 |
| form-8959 | threshold | unchanged |  | Statutory (IRC 3101(b)(2)), not indexed |
| form-8959 | rate | unchanged |  | Statutory (IRC 3101(b)(2)), not indexed |
| form-8959 | regular_medicare_rate | unchanged |  | Statutory (IRC 3101(b)(2)), not indexed |
| form-8962 | poverty_line | changed | 15,650+5,500; AK 19,550+6,880; HI 17,990+6,330 | 2026 Instructions for Form 8962 (2026 draft, irs.gov/pub/irs-dft), Tables 1-1 to 1-3 (2025 poverty guidelines) |
| form-8962 | applicable_figure | changed | 2.10% to 9.96%; no credit above 400% | Rev. Proc. 2025-25 sec. 3.01; 2026 Instructions for Form 8962 (2026 draft, irs.gov/pub/irs-dft), Table 2 (less than 133: 0.0210; 300 to 400: 0.0996); household income above 400% gets no premium tax credit |
| form-8962 | repayment_limit | changed | none | Rev. Proc. 2025-32 sec. 2.04 (OBBBA sec. 71305): no limit on repaying excess advance credit for 2026; 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New |
| form-8995 | threshold.by_filing_status | changed | {"single": 201750, "hoh": 201750, "qss": 201750, "mfs": 201775, "mfj": 403500} | Rev. Proc. 2025-32 sec. 4.26 |
| form-8995 | minimum_deduction | new | $400 / $1,000 | 2026 Instructions for Form 8995 (2026 draft, irs.gov/pub/irs-dft), line 16 (OBBBA sec. 70105): $400 if aggregate QBI from active trades or businesses (material participation, IRC 469(h)) is at least $1,000 |
| form-8995 | rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995 | wage_rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995 | wage_rate_alt | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995 | ubia_rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995-a | threshold.by_filing_status | changed | {"single": 201750, "hoh": 201750, "qss": 201750, "mfs": 201775, "mfj": 403500} | Rev. Proc. 2025-32 sec. 4.26 |
| form-8995-a | minimum_deduction | new | $400 / $1,000 | 2026 Instructions for Form 8995 (2026 draft, irs.gov/pub/irs-dft), line 16 (OBBBA sec. 70105): $400 if aggregate QBI from active trades or businesses (material participation, IRC 469(h)) is at least $1,000 |
| form-8995-a | phase_in_range.by_filing_status | changed | {"single": 75000, "hoh": 75000, "qss": 75000, "mfs": 75000, "mfj": 150000} | Rev. Proc. 2025-32 sec. 4.26 (phase-in ends $276,750; $276,775 separate; $553,500 joint) |
| form-8995-a | rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995-a | wage_rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995-a | wage_rate_alt | unchanged |  | Statutory (IRC 199A), not indexed |
| form-8995-a | ubia_rate | unchanged |  | Statutory (IRC 199A), not indexed |
| form-1116 | adjustment_exception.qdcgtw_line5_max | changed | 403,550 / 201,775 / 201,750 | 2026 Instructions for Form 1116 (2026 draft, irs.gov/pub/irs-dft), Adjustment exception |
| form-1116 | other values | unchanged |  | Form layout and statutory amounts |
| ira-deduction | contribution_limit.value | changed | 7500 | Notice 2025-67: IRC 219(b)(5)(A) $7,500 |
| ira-deduction | contribution_limit_50_plus.value | changed | 8600 | Notice 2025-67: $7,500 plus the $1,100 catch-up |
| ira-deduction | age_50_born_on_or_before.value | changed | "1976-12-31" | Age 50 by December 31, 2026 |
| ira-deduction | phaseout_covered.value | changed | {"single": [81000, 91000], "hoh": [81000, 91000], "mfj": [129000, 149000], "qss": [129000, 149000], "mfs": [0, 10000]} | Notice 2025-67 |
| ira-deduction | phaseout_spouse_covered.value | changed | {"mfj": [242000, 252000], "mfs": [0, 10000]} | Notice 2025-67 |
| ira-deduction | worksheet_1_2_rate.value | changed | {"joint_covered": "0.375", "joint_covered_50": "0.43", "other": "0.75", "other_50": "0.86"} | Pub. 590-A Worksheet 1-2 line 4 rate = contribution limit / phase-out range: $7,500 or $8,600 over $20,000 (joint, covered) or $10,000 (other). DERIVED: the 2026 Pub. 590-A is not out yet |
| ira-deduction | rounding | unchanged |  | Worksheet layout, unchanged |
| ira-deduction | magi_addbacks | unchanged |  | Worksheet layout, unchanged |
| ira-deduction | worksheet_1_1_places | unchanged |  | Worksheet layout, unchanged |
| retirement-distributions | qcd_annual_limit.value | changed | 111000 | Notice 2025-67: IRC 408(d)(8)(A) limit $111,000 |
| retirement-distributions | qcd_minimum_age | unchanged |  | Statutory |
| retirement-distributions | early_distribution_age | unchanged |  | Statutory |
| retirement-distributions | codes_supported | unchanged |  | Statutory |
| retirement-distributions | codes_refer_out | unchanged |  | Statutory |
| self-employed-retirement | compensation_limit.value | changed | 360000 | Notice 2025-67: IRC 401(a)(17) |
| self-employed-retirement | contribution_dollar_limit.value | changed | 72000 | Notice 2025-67: IRC 415(c)(1)(A) |
| self-employed-retirement | elective_deferral_limit.value | changed | 24500 | Notice 2025-67: IRC 402(g)(1) |
| self-employed-retirement | catch_up_limit.value | changed | 8000 | Notice 2025-67: IRC 414(v)(2)(B)(i) |
| self-employed-retirement | catch_up_limit_age_60_63.value | changed | 11250 | Notice 2025-67: remains $11,250 |
| self-employed-retirement | rate_table | unchanged |  | Pub. 560 rate table, unchanged |
| self-employed-retirement | max_plan_rate | unchanged |  | Pub. 560 rate table, unchanged |
| self-employed-retirement | rate_worksheet_places | unchanged |  | Pub. 560 rate table, unchanged |
| schedule-1a | seniors.born_before | changed | 1962-01-02 | 65 or older at the end of 2026 |
| schedule-1a | tips | unchanged |  | Statutory for 2025-2028 (OBBBA secs. 70201-70203, 70103), not indexed; 2026 Instructions for Schedule 1-A |
| schedule-1a | overtime | unchanged |  | Statutory for 2025-2028 (OBBBA secs. 70201-70203, 70103), not indexed; 2026 Instructions for Schedule 1-A |
| schedule-1a | car_loan_interest | unchanged |  | Statutory for 2025-2028 (OBBBA secs. 70201-70203, 70103), not indexed; 2026 Instructions for Schedule 1-A |
| schedule-1a | seniors amounts | unchanged |  | Statutory for 2025-2028 (OBBBA secs. 70201-70203, 70103), not indexed; 2026 Instructions for Schedule 1-A |
| schedule-1a | mfs_not_allowed | unchanged |  | Statutory for 2025-2028 (OBBBA secs. 70201-70203, 70103), not indexed; 2026 Instructions for Schedule 1-A |
| schedule-r | age_65_born_before.value | changed | "1962-01-02" | Born before January 2, 1962: 65 at the end of 2026 |
| schedule-r | line_10 | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | line_15 | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | box_6_line_11_add | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | rate | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | table_1 | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | credit_limit_subtract | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-r | to_schedule_3 | unchanged |  | Statutory (IRC 22), not indexed |
| schedule-a | features | changed | all 2026 features on | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft): mortgage insurance premiums restored (line 8d), 0.5% charity floor (line 15), itemized deduction limit (line 18), gambling losses 90% (line 17a). Charitable Contribution Limitation Worksheet (line 15): Pub. 526 percentage limits first, then the 0.5% floor |
| schedule-a | salt_cap.value | changed | 40400 | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New: $40,400 ($20,200 married filing separately) |
| schedule-a | salt_magi_threshold.by_filing_status | changed | {"single": 505000, "mfj": 505000, "qss": 505000, "hoh": 505000, "mfs": 252500} | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New |
| schedule-a | medical_mileage_rate.value | changed | "0.205" | Notice 2026-10: 20.5 cents a mile January 1 to June 30, 2026 |
| schedule-a | mip_agi_threshold | new | {"by_filing_status": {"single": 100000, "mfj": 100000, "qss": 100000, "hoh": 100000, "mfs": 50000}} | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft), Mortgage Insurance Premiums Deduction Worksheet line 3 |
| schedule-a | mip_step | new | {"by_filing_status": {"single": 1000, "mfj": 1000, "qss": 1000, "hoh": 1000, "mfs": 500}} | same worksheet, line 4 |
| schedule-a | mip_step_rate | new | {"value": "0.10"} | same worksheet, line 5: each $1,000 ($500) step is $1,000/$10,000 ($500/$5,000) = 10% |
| schedule-a | charity_floor_rate | new | {"value": "0.005"} | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft), Charitable Contribution Limitation Worksheet line 6 |
| schedule-a | overall_limit_fraction | new | {"value": "54/1000"} | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft), Itemized Deduction Worksheet line 8: 5.4% (0.054). The statute says 2/37; the worksheet rounds it, and the estimate follows the worksheet |
| schedule-a | overall_limit_screen | new | {"value": 384350} | 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New: itemized deductions may be limited if line 11b minus lines 13a and 13b is more than $384,350 |
| schedule-a | top_bracket_start | new | {"by_filing_status": {"single": 640600, "hoh": 640600, "mfj": 768700, "qss": 768700, "mfs": 384350}} | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft), Itemized Deduction Worksheet line 5 |
| schedule-a | gambling_loss_share | new | {"value": "0.90"} | 2026 Instructions for Schedule A (2026 draft, irs.gov/pub/irs-dft), line 17a: the lesser of 90% of losses or winnings |
| schedule-a | medical_floor_rate | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | salt_phase_down_rate | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | salt_floor | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | salt_small_amount | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | mortgage_debt_limit_before_2017_12_16 | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | mortgage_debt_limit_after_2017 | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-a | charity_mileage_rate | unchanged |  | Statutory (IRC 213(a), 164(b)(7), 163(h)(3), 170(i)); 2026 Schedule A instructions keep the $10,000 floor, 30% phase-down and $750,000 limit |
| schedule-c | business_mileage_rate | changed | 0.725 / 0.76 from July 1 | Notice 2026-10 (72.5 cents through June 30, 2026) and Announcement 2026-11 (76 cents from July 1, 2026) |
| schedule-c | expense_lines | unchanged |  | Form layout; statutory 50% |
| schedule-c | not_built_lines | unchanged |  | Form layout; statutory 50% |
| schedule-c | meals_deductible_share | unchanged |  | Form layout; statutory 50% |
| schedule-e | standard_mileage_rate | changed | 0.725 / 0.76 from July 1 | Notice 2026-10 and Announcement 2026-11 |
| schedule-e | worksheet_5_1_salt.by_filing_status | changed | {"single": 40400, "mfj": 40400, "qss": 40400, "hoh": 40400, "mfs": 20200} | 2026 SALT limit, 2026 Instructions for Form 1040 (2026 draft, irs.gov/pub/irs-dft), What's New |
| schedule-e | other values | unchanged |  | Statutory and form layout |
| schedule-3 | excess_social_security | changed | 184,500 / 11,439.00 | SSA 2026 contribution and benefit base (ssa.gov/oact/cola/cbb.html): $184,500 |
| schedule-1 | (all other values) | unchanged |  | Totals still go to the same Form 1040 lines on the 2026 draft (Schedule 1 lines 10 and 26; Schedule 2 lines 3 and 21). The 2026 drafts reorganize inner lines; no PDF is filled for 2026. |
| schedule-2 | (all other values) | unchanged |  | Totals still go to the same Form 1040 lines on the 2026 draft (Schedule 1 lines 10 and 26; Schedule 2 lines 3 and 21). The 2026 drafts reorganize inner lines; no PDF is filled for 2026. |
| schedule-d | (all other values) | unchanged |  | Statutory amounts and form layout; unchanged for 2026 |
| schedule-d | (all other values) | unchanged |  | Statutory amounts and form layout; unchanged for 2026 |
| form-1040 | lines | changed | 2026 layout | 2026 Form 1040 (2026 draft, irs.gov/pub/irs-dft). Draft. |
| form-3800 | (all other values) | unchanged |  | General business credit rules; statutory |
| form-4797 | (all other values) | unchanged |  | Statutory |
| form-4835 | (all other values) | unchanged |  | Statutory and form layout |
| form-4952 | (all other values) | unchanged |  | Statutory |
| form-6198 | (all other values) | unchanged |  | Statutory and form layout |
| form-6252 | (all other values) | unchanged |  | Statutory |
| form-6781 | (all other values) | unchanged |  | Statutory 60/40 and $3,000 loss |
| form-7203 | (all other values) | unchanged |  | Form layout |
| form-8283 | (all other values) | unchanged |  | Statutory thresholds ($500, $5,000, $500,000, $20,000) |
| form-8582 | (all other values) | unchanged |  | Statutory $25,000 / $100,000-$150,000 (IRC 469(i)), not indexed |
| form-8582-cr | (all other values) | unchanged |  | Statutory (IRC 469(i)), not indexed |
| form-8606 | (all other values) | unchanged |  | Statutory |
| form-8615 | (all other values) | unchanged |  | Rev. Proc. 2025-32 sec. 4.02 keeps $1,350 and $2,700 |
| form-8814 | (all other values) | unchanged |  | Rev. Proc. 2025-32 sec. 4.02 keeps $1,350, $2,700, $13,500 |
| form-8829 | (all other values) | unchanged |  | Statutory simplified method $5 x 300 sq ft; 2026 Instructions for Form 8829 (2026 draft, irs.gov/pub/irs-dft) keep the $10,000 ($5,000) line 11 rule |
| form-8862 | (all other values) | unchanged |  | Statutory |
| form-8863 | (all other values) | unchanged |  | Statutory phase-outs $80,000-$90,000 ($160,000-$180,000 joint), not indexed. New for 2026: a valid SSN issued by the return due date is required (not checked by the estimate) |
| form-8911 | (all other values) | unchanged |  | Credit ends for property placed in service after June 30, 2026 (already in the 2025 rules) |
| form-8915-f | (all other values) | unchanged |  | Statutory |
| form-8936 | (all other values) | unchanged |  | Only a vehicle under a binding contract by September 30, 2025 and delivered after December 31, 2025 qualifies (2026 Instructions for Form 1040, What's New); the acquired_before date already enforces this |
| form-8960 | (all other values) | unchanged |  | Statutory thresholds (IRC 1411), not indexed |
| foreign-tax-credit | (all other values) | unchanged |  | Statutory $300/$600 |
| schedule-8812 | (all other values) | unchanged |  | Rev. Proc. 2025-32 sec. 4.05: $2,200 and $1,700 refundable, unchanged |
| schedule-b | (all other values) | unchanged |  | Statutory $1,500 |
| schedule-f | (all other values) | unchanged |  | Form layout |
| social-security-benefits | (all other values) | unchanged |  | Statutory base amounts (IRC 86), not indexed |

## Form-by-form check against the IRS 2026 drafts

All 59 IRS PDFs Taxman fills were compared with their 2026 drafts (irs.gov/pub/irs-dft, December 11, 2026): every
changed passage was read, and every 2025 rules value still in the 2026 rules was searched for on both years' forms.

- **Amounts confirmed on the drafts:** Schedule H ($3,000), Schedule SE (optional methods $7,560 / $11,340 / $8,186),
  Form 2210 (Schedule AI $46,125 / $76,875 / $123,000 / $184,500), 2441, 2555 ($58.26 / $21,264), 4137 and 8919 ($184,500),
  6251, 8839, 8880, 8889, 8962, 8995, 8995-A, Schedule 1-A (born before January 2, 1962).
- **Renumbered or reorganized only (totals go to the same Form 1040 lines):** Schedules 1, 1-A (per-employer tips and
  overtime), 2 (new sections), 3 (5b reserved), 8812 line 21 references, A (5e, 8d, 13 reserved, 15, 18), C and E
  (vehicle loan interest on its own line: C 16b, E 13a), 4797, 5329, 8959, 8962 (repayment limit lines reserved).
- **New 2026 rules the estimate doesn't check:** valid SSN for education credits (Form 8863); qualified production
  property (Form 4562 line 14, Form 4797). The estimate says so when the facts touch them.
- **No change found:** Schedules B, D, EIC, F, R; Forms 1116, 3800, 4835, 4952, 6198, 6252, 6781, 7203, 7206, 8283, 8582,
  8582-CR, 8606, 8615, 8814, 8829, 8862, 8911, 8915-F, 8936, 8949, 8960.
