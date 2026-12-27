---
name: taxman-intake
description: Interview and document checklist for Taxman by Agentman. Gathers what a 2025 federal return needs (W-2s, 1099s, dependents, deductions, payments) and writes facts.json for the taxman engine. Use as step 2 of the taxman skill, or when someone asks what documents they need for their 2025 taxes.
license: Apache-2.0
metadata:
  display_name: "Taxman Intake"
---
# Taxman intake

Builds `facts.json` from the person's documents and answers. Beta. Not tax advice.

## How to interview
- **Workbook or chat.** If the person chose the tax workbook (the taxman skill's workbook guide), they add documents and answers there; use this checklist for what the page doesn't ask. Otherwise do it all in the chat.
- **Documents first, questions second.** Ask for their documents (photos, PDFs or typed values) and read the figures off them. Ask only what the documents can't show.
- **Plain words, one short batch.** After reading their documents, ask everything still missing in one short numbered list, grouped by topic. Don't ask about forms they plainly don't need. If they have no business, skip business questions.
- **Never guess a figure.** If something is missing, ask. If they don't know, mark it in your notes and tell them it affects the result.
- **Only this conversation.** Use only what the person tells you here and what their documents show. Never fill in a fact (a spouse, state, employer or dependent) from memory or earlier chats; ask instead.
- **SSNs are optional for the computation.** Without them the engine leaves those boxes blank for the person to write in. Store SSNs only in `facts.json`, never in file names.

## First: scope screen (before any documents)
Ask these five questions in one short list before asking for documents. For each yes, say plainly what Taxman doesn't cover, so the person can decide whether to go on before they gather anything.
1. **Did you live or work outside the U.S. during the year?** Taxman handles the foreign earned income exclusion (Form 2555) and the foreign tax credit (Form 1116), including both on the same return (the credit is reduced for tax on the excluded income).
2. **Did you pay foreign income tax, or do you have unused foreign tax from earlier years?** Covered: carryovers (from last year's Schedule B (Form 1116) line 8, by year and category), passive, general, foreign branch and treaty re-sourced income, and the extra credit for U.S. citizens living in a treaty country such as the U.K. (Pub. 514 worksheet). Not covered: section 951A, section 901(j) and lump-sum categories, that extra credit under the Australia and New Zealand treaties, and the foreign tax credit with itemized deductions.
3. **Are you taking a position under a tax treaty** (for example, how a foreign pension is treated)? Treaty positions and Form 8833 aren't covered, except income re-sourced by a treaty on Form 1116 (Taxman notes that Form 8833 is usually needed for it).
4. **Do you have bank, brokerage or pension accounts outside the U.S., or hold foreign shares directly?** Taxman works out whether Form 8938 and the FBAR are required, puts Form 8938 in the packet, and lists the accounts for the FBAR. The FBAR itself is filed online with FinCEN, not with the return. Interests in foreign trusts or estates aren't covered.
5. **Was either of you a nonresident or dual-status alien for the year?** Form 1040-NR and dual-status returns aren't covered.
6. **Which state did you live in, and did you move during the year?** Taxman also prepares the state return for someone who lived all of 2025 in California (Form 540), New York (Form IT-201, with New York City and Yonkers taxes) New Jersey (Form NJ-1040, with the credit for tax paid to New York or another state) Pennsylvania (Form PA-40, with Tax Forgiveness and the credit for tax paid to another state), Illinois (Form IL-1040), Ohio (Form IT 1040, with the school district SD 100), Georgia (Form 500), North Carolina (Form D-400), Virginia (Form 760) or Michigan (Form MI-1040), and the New York return for nonresidents with New York income (a commuter, a New York rental) and for part-year residents (Form IT-203). Other states, part-year residents and nonresidents of these states other than New York, and California or New York residents' income taxed by another state aren't covered.

If the return needs something Taxman doesn't cover, say so now and suggest a tax professional for that part. Go on only if the person still wants Taxman for the parts it covers, and remind them that Taxman stops when it reaches a case it refers out.

## Checklist, in this order
1. **Who:** filing status (`single`, `mfj`, `mfs`, `hoh`, `qss`), names, dates of birth, blindness, address. Ask whether anyone else can claim them as a dependent, the digital-asset question on page 1 of Form 1040 (`digital_assets`: true or false), and whether their main home was in the U.S. for more than half of 2025 (`main_home_in_us`).
2. **Dependents:** name, date of birth, relationship, months lived with them during the year, and whether a full-time student. For a child born in 2025-2028, also whether a U.S. citizen (`us_citizen`) with a valid SSN (`has_valid_ssn`): the child can get the $1,000 Trump account deposit (Form 4547, `form-4547`; no tax effect).
3. **Wages:** every W-2, entered box by box (see below). Pay from a foreign employer, or on a foreign tax year (the U.K.'s April to April), or anything in a foreign currency: put it together with `foreign-currency` (`taxman convert`) first, then enter the dollar amounts. From 2026 W-2s, keep box 12 codes TP (cash tips), TT (qualified overtime) and TA (employer Trump account contributions) and box 14b (tipped occupation code): TP and TT become the Schedule 1-A tips and overtime facts. Foreign wages and the foreign tax on them go in `foreign_wages` (country, `person`, gross_income, foreign_tax); unused foreign tax from earlier years in `foreign_tax_carryovers` (from last year's Schedule B (Form 1116) line 8, by category and year; see `form-1116`).
4. **Investments:**
   - 1099-INT and 1099-DIV.
   - 1099-B and other sales, one row per sale, or summary rows when the broker reported basis.
   - 1099-DA (digital assets), one sales row each with `reported_on: "1099-DA"` and `digital_asset: true`: box 1b name, 1d date acquired, 1e date sold, 1f proceeds, 1g basis, 1i wash sale; box 2 checked means `basis_reported: true`; box 9 (noncovered) without a box 1g basis needs the person's own basis records.
   - Foreign accounts and assets (`foreign_accounts`, one row each; see `form-8938`): kind (`deposit`, `custodial` or `other`), owner (`taxpayer`, `spouse`, `joint` with spouse, `joint_other`), institution, country, account number, currency, highest and year-end values in that currency, opened or closed in the year, and any income. Mark accounts located in the U.S. (`in_us`), accounts at a foreign branch of a U.S. bank or broker (`us_payer`), and signature-only accounts (`signature_only`, with `signer`). For a pension, insurance policy or other foreign asset, whether it's an account at a foreign institution (`financial_account`). Also whether they lived abroad (`lives_abroad`).
5. **Retirement and benefits:** 1099-R, SSA-1099 (tax withheld in box 6 goes in `social_security_withheld`), 1099-G unemployment (`unemployment`: `[{"payer", "owner", "box1_compensation", "box4_withheld"}]`), IRA contributions and IRA basis.
6. **Self-employment, rentals, farms, K-1s:** only if they have them. Use `taxman examples businesses` (and `properties`, `farms`, `partnerships`) to see the shape. For each business, Schedule C also needs: what it does (`principal_business`), the accounting method (`accounting_method`: `cash` or `accrual`), whether they worked in it regularly (`materially_participates`), whether it paid anyone $600 or more that needs a Form 1099 (`made_1099_payments`, then `filed_required_1099s`), and a list of any other expenses by type (`other_expenses_detail`: `[{"description", "amount"}]`).
7. **Deductions and credits:**
   - Mortgage interest (1098), property and state taxes, gifts to charity, medical costs.
   - Student loan interest, education costs (1098-T), child or dependent care, HSA. For 2026: whether you (or, filing jointly, your spouse) and each dependent student have a valid SSN (`taxpayer_has_valid_ssn`, `students[].has_valid_ssn`), and educator expenses that only qualify as an itemized deduction (`educators.<person>.itemized_only_expenses`).
   - Marketplace health coverage (1095-A), energy improvements, clean vehicles.
8. **Payments:** estimated payments made for the year (date and amount), any extension payment, and last year's refund applied to it.
9. **California (full-year residents, tax year 2025):** W-2 boxes 15-17 on every W-2 (`box15_state`, `box16_state_wages`, `box17_state_tax`), and a `california` block: county, California tax withheld from 1099s (`withholding_1099`), California estimated payments, how much tax-exempt interest came from California bonds or funds (`tax_exempt_interest_from_california`), whether they rented their main home in California for half the year (`renter`), out-of-state purchases without sales tax (`use_tax`, 0 if none), and full-year health coverage (`full_year_health_coverage`). `taxman questions` lists them under ca-540.
10. **New York (full-year residents, tax year 2025):** W-2 boxes 15-20 on every W-2 (also `box18_local_wages`, `box19_local_tax`, `box20_locality` for New York City or Yonkers tax), and a `new_york` block: county, school district name and code, `nyc_resident` or `yonkers_resident`, New York tax withheld from 1099s, estimated payments, how much tax-exempt interest came from New York bonds (`tax_exempt_interest_from_new_york`), government pensions, New York 529 contributions, child care by child and for children under 4, undergraduate tuition (`college_tuition`), and use tax (`use_tax`: an amount, `chart`, or 0). `taxman questions` lists them under ny-it201.
11. **New Jersey (full-year residents, tax year 2025):** W-2 boxes 15-17 (and the New Jersey wages for a W-2 that shows only another state), and a `new_jersey` block: the four-digit `county_municipality_code`, `property` (`property_taxes_paid` or `rent_paid` for the main home), `other_jurisdictions` (the state, the income it taxed and the tax after its credits, from that state's return), New Jersey bond interest, whether New Jersey taxed their pension or IRA contributions, veteran, disabled, college students, 1099 withholding, estimated payments, full-year health coverage, and use tax (`use_tax`: an amount, `chart`, or 0). `taxman questions` lists them under nj-1040.
12. **New York nonresidents and part-year residents (tax year 2025):** a `new_york` block with `residency` (`nonresident` or `part_year`, with `move_date` and `on_december_31`), `living_quarters_in_ny` (and `days_in_ny` and the addresses if yes), for each job with a New York employer either `all_work_in_ny: true` or a `wage_allocation` entry (wages, nonworking days, days worked outside New York, days of those at home), other New York-source income by IT-203 line in `ny_source_income`, and for part-year residents the resident-period income and adjustments by line in `resident_period_income`. A New Jersey resident's New Jersey credit then uses the New York figures. `taxman questions` lists them under ny-it203.
13. **Pennsylvania (full-year residents, tax year 2025):** W-2 boxes 15-17, and a `pennsylvania` block: `school_district` and the five-digit `school_code`, for each 1099-R whether they had retired (`retired`) and, for an early payout, the contributions behind it (`retirement_contributions` by payer), Pennsylvania bond interest (`tax_exempt_interest_from_pennsylvania`), 529 and ABLE contributions by beneficiary and contributor, tax paid to another state (`other_states`; a New York IT-203 prepared here is used), gambling wager costs, Tax Forgiveness eligibility income (`eligibility_income`), and `use_tax` (an amount, `chart` with `locality` philadelphia, allegheny or other, or 0). `taxman questions` lists them under pa-40.
14. **Illinois, Ohio and Georgia (full-year residents, tax year 2025):** W-2 boxes 15-17 for every state. Illinois (`illinois` block): property tax paid on the main home and the county and PIN, K-12 tuition and fees by student, Bright Start/Bright Directions and ABLE contributions, tax paid to another state, and `use_tax` (an amount, `table`, or 0). Ohio (`ohio` block): the four-digit `school_district_number` (or `school_districts` with dates, if they moved), W-2 boxes 18-20 when school district tax was withheld, Ohio bond interest within tax-exempt interest, 529 and STABLE contributions, unreimbursed medical and health insurance costs (`medical`), tax paid to another state, and `use_tax`. Georgia (`georgia` block): Georgia bond interest, Path2College contributions by beneficiary, other states' income tax on Schedule A, and tax paid to another state. A New York IT-203 prepared here feeds each state's credit. `taxman questions` lists them under il-1040, oh-it1040 and ga-500.
15. **North Carolina and Virginia (full-year residents, tax year 2025):** W-2 boxes 15-17 for every state. North Carolina (`north_carolina` block): county, North Carolina bond interest within tax-exempt interest, Bailey or uniformed services retirement, veteran status, tax paid to another state, and `use_tax` (an amount, `table`, or 0). Virginia (`virginia` block): the city or county lived in (`locality`), Virginia bond interest, military benefits and basic military pay by spouse, Commonwealth Savers contributions by account, tax paid to another state, and use tax (`use_tax`, or `untaxed_purchases`, or 0). A New York IT-203 prepared here feeds each state's credit. `taxman questions` lists them under nc-d400 and va-760.
16. **Michigan (full-year residents, tax year 2025, `michigan` block):** W-2 boxes 15-17; the public school district lived in on December 31 (`school_district`, or its five-digit `school_district_code`); the kind of each pension (`pension_types`, by payer name: public, police_fire, private, military, railroad or not_qualified) and whether it is from a job outside Social Security; the home (`homestead`: an owner's `taxable_value` and `property_taxes`, or a renter's `rentals`) and untaxed household income (`household`) for the property tax credit; Michigan bond interest; MESP contributions; tax paid to another state; and use tax (`use_tax`, or `untaxed_purchases`, or 0). `taxman questions` lists them under mi-1040.

For anything beyond this list:
- `taxman questions` prints every question the form skills ask (259 questions across 57 skills), grouped by skill.
- `taxman examples KEY` shows exactly how benchmarked returns fill in a fact.

## facts.json essentials
```json
{
 "filing_status": "mfj",
 "names": {"taxpayer_first": "Alex", "taxpayer_last": "Doe", "spouse_first": "Sam"},
 "ssns": {"taxpayer": "", "spouse": ""},
 "address": {"street": "1 Main St", "city": "Oakland", "state": "CA", "zip": "94601"},
 "digital_assets": false, "main_home_in_us": true,
 "taxpayer_date_of_birth": "1985-04-02", "taxpayer_blind": false,
 "spouse_date_of_birth": "1987-09-10", "spouse_blind": false,
 "w2s": [{"person": "taxpayer", "employer": "Acme", "box1": 98000, "box2": 9100, "box3": 105000,
          "box4": 6510, "box5": 105000, "box6": 1522.5, "box12": [{"code": "D", "amount": 7000}]}],
 "interest": [{"payer": "Bank", "box1_interest": 420}],
 "dividends": [{"payer": "Broker", "box1a_ordinary": 1200, "box1b_qualified": 900, "box2a_cap_gain_dist": 0}],
 "dependents": [{"first_name": "Riley", "last_name": "Doe", "date_of_birth": "2016-05-01",
                 "relationship": "daughter", "months_lived_with_you": 12}],
 "itemized_facts": {"mortgage_interest_1098": 14000, "real_estate_tax": 6000,
                    "state_income_or_sales_tax": 9000, "charitable_cash": 2500, "medical_expense": 0},
 "estimated_tax_payments": [{"date": "2025-04-15", "amount": 1000}]
}
```
- **Money:** plain numbers, with no `$` or commas.
- **Dates:** `YYYY-MM-DD`.
- **W-2s:** enter each one as printed. The engine adds them up, splits them by spouse, and works out excess Social Security. Box 12 is kept for reference only: an HSA contribution (code W) or a retirement deferral that matters goes in its own fact (`taxman examples hsa`).
- **Keys:** use only the keys `taxman examples` lists.

## Before handing off
Run `taxman check facts.json`, and again before every rerun of `prepare`. Every warning is a key the engine would ignore; fix it or ask about it. Then read back a short summary to the person (who, income sources, deductions, payments), **with every figure you read off their documents**, and wait for them to confirm it, even if they gave everything in one message: a misread photo is caught here or not at all. Fix anything they correct before running `taxman prepare`. When they confirm, carry straight on: `check`, `prepare` and the review (`taxman-review`), in the same turn. Don't ask the person to run commands.
