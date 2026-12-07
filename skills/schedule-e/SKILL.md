---
name: schedule-e
description: Schedule E (Form 1040, 2025) - rental real estate and royalties (Part I, per property, with the personal-use day tests and building depreciation by GDS straight line, mid-month), partnership and S corporation K-1s (Part II, passive and nonpassive columns), estate and trust K-1s (Part III), farm rental from Form 4835 (line 40), and the line 41 total to Schedule 1 line 5. Passive losses go through form-8582. Hands K-1 self-employment earnings to schedule-se, rental and K-1 income to form-8960 and QBI items to form-8995. Use whenever someone rents out property, receives royalties, or gets a Schedule K-1 (1065, 1120-S or 1041).
license: Apache-2.0
metadata:
  display_name: "Schedule E"
---
# Schedule E: supplemental income and loss

Beta. Not tax advice. All arithmetic in `calc/schedule_e.py`; amounts in `rules/2025/constants.json`.

## Order
1. `activities(facts)` lists the passive activities: each rental property and each passive K-1 item, with its current net and any prior-year unallowed loss.
2. form-8582 limits the passive losses.
3. `run(facts + passive_allowed)` fills line 22 and Part II column (g).

## Part I: rentals and royalties (one column per property)
- **Line 2, personal use.** The unit is used as a home if personal-use days exceed the greater of 14 days or 10% of fair rental days.
  - Used as a home and rented fewer than 15 days: leave it off Schedule E (no income, no rental expenses).
  - Used as a home and rented 15 days or more: Pub. 527 Worksheet 5-1. Line F = rental days ÷ (rental + personal days). Interest and taxes (itemizers' deductible share, lines 2a-2b; the Line 2b Worksheet when state and local taxes are over $40,000, $20,000 married filing separately) and direct rental costs (advertising, commissions, management fees, other rental-loan interest, line 2d) are deductible in full; operating costs (line 4a), excess interest and taxes (4b, 4c) and last year's carryover only up to the rent left; then depreciation (6b) and its carryover. Unused amounts carry to 2026 (7a, 7b). Not a passive activity (IRC 469(j)(10)), so no Form 8582. An itemizer's rental share of interest and taxes comes off Schedule A. Needs whether the household itemizes.
  - Otherwise, any personal-use days cut every expense by rental days ÷ total days. The personal share of mortgage interest and taxes is flagged as a possible Schedule A deduction.
- **Lines 3-20:** rents, royalties and expenses.
- **Line 18, depreciation:** if it isn't given, figured for the building (no land).
  - GDS straight line, mid-month convention: basis ÷ 27.5 years (residential) or 39 years (nonresidential).
  - The first year counts the month placed in service as half a month. The total is capped at the basis.
  - This is Pub. 946's formula method; the Table A-6/A-7a percentages are rounded and can differ by a few dollars. If you've been using the table, give last year's line 18 amount instead.
  - Property placed in service in 2025 is flagged for Form 4562 line 19h or 19i, with the values to enter.
  - In the year of sale: the months before the month of sale plus half that month (Pub. 946). The sale itself is form-4797.
- **Line 21** = line 3 + line 4 − line 20.
- **Line 22** (rental losses only, not royalties) = the loss allowed by form-8582. With no passive limit, it's line 21.
- **Lines 23a-26:** totals. Line 24 adds positive line 21 amounts. Line 25 adds royalty losses from line 21 and rental losses from line 22.
- **Passive rules for rentals:**
  - Rental real estate is passive.
  - It goes in Form 8582 Part IV (eligible for the $25,000 allowance) if you or your spouse actively participated and owned at least 10%.
  - Otherwise it goes in Part V. Married filing separately and living together all year also means Part V.

## Part II: partnerships and S corporations (line 28)
- Each K-1 item is its own row: box 1 ordinary business income, box 2 net rental real estate, box 3 other net rental.
- **Box 1:** nonpassive (column (i) loss or (k) income) if you materially participated. Otherwise passive: column (h) income or (g) allowed loss.
- **Box 2 and box 3:** always passive. Box 2 qualifies for Part IV only with active participation and not as a limited partner.
- **Section 179 (column (j)):** taken as given for nonpassive entities; refers out for passive ones.
- **Losses, S corporation distributions and loan repayments:** asks whether basis and the amount at risk cover them. If not, refers out (Form 7203 or the partnership basis worksheet, and Form 6198).
- **Totals:** line 30 = columns (h) + (k); line 31 = columns (g) + (i) + (j); line 32 = line 30 + line 31.

## Part III: estates and trusts
- K-1 (1041) business and rental income goes in column (d) if passive, column (f) if not; line 37 is the total.
- Box 13 code A (estimated tax credited) goes to Form 1040 line 26, not into line 37.

## Hands over
| Line or item | Goes to |
|---|---|
| Line 41 (= 26 + 32 + 37 + 39 + 40) | Schedule 1 line 5 |
| K-1 (1065) box 14 code A | schedule-se, per person |
| Line 41 | Form 8960 line 4a |
| Nonpassive K-1 business income or loss, negated | Form 8960 line 4b (not net investment income) |
| QBI items (K-1 box 20 code Z / 1120-S box 17 code V, and rentals you treat as a trade or business) | form-8995 |

## Asks the person
Each property:
- Type, rental and personal-use days, rents and expenses.
- Depreciation, or the building's cost without land and the date first rented.
- Whether you make the management decisions, and your ownership share.
- Any prior-year unallowed loss (2024 Form 8582).
- For short-term rentals, the average stay.

Each K-1:
- Material participation (box 1), and active participation or limited partner status (box 2).
- Whether basis and amount at risk cover any loss.
- Prior-year unallowed losses.

## Farm rentals (Form 4835)
Pass form-4835 results as `farm_rentals`. Net income goes on line 40; a loss or prior-year unallowed loss is a passive rental activity for form-8582 (Part IV with active participation), and the allowed loss goes on line 40. Line 42 gets Form 4835 line 7.

## Refers out
- **Pub. 527 cases:** casualty losses and days held out for rent but not rented on Worksheet 5-1; short-term rentals with an average stay of 7 days or less; substantial services (that's Schedule C).
- **Special passive situations:** self-rental (property type 7); real estate professionals (line 43); partial, related-party and installment dispositions (an entire, fully taxable sale is built, with form-4797 and form-8582); passive QBI with a suspended loss.
- **Other forms:** at-risk limits (Form 6198); basis limits (Form 7203); Form 4562 for property other than buildings; REMICs (Part IV).
- **K-1 items:** publicly traded partnerships; foreign partnerships; unreimbursed partnership expenses; prior-year basis losses; estate or trust losses.
