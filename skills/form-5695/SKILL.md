---
name: form-5695
description: Residential energy credits (Form 5695, 2025) - Part I residential clean energy credit (30% of solar, small wind, geothermal heat pump, battery storage of 3 kWh or more, fuel cell) to Schedule 3 line 5a with carryforward, and Part II energy efficient home improvement credit (insulation, doors, windows, central air, water heaters, furnaces, panelboards, energy audits; heat pumps and biomass up to $2,000) to Schedule 3 line 5b. Use when anyone paid for home solar, batteries or energy efficiency improvements in 2025, or has a 2024 Form 5695 carryforward.
license: Apache-2.0
metadata:
  display_name: "Form 5695"
---
# Form 5695: residential energy credits

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman). All arithmetic is in `calc/form_5695.py`; amounts in `rules/2025/constants.json`.

Both credits end after 2025: no credit for expenditures (Part I) or for expenditures or property placed in service (Part II) after December 31, 2025.

## Part I: residential clean energy credit (Schedule 3 line 5a)
1. Lines 1-4: solar electric, solar water heating, small wind and geothermal heat pump costs, including labor to prepare the site, assemble, install and wire. The home must be yours and used as a residence; it doesn't have to be your main home.
2. Lines 5a-5b: battery storage counts only if it holds at least 3 kWh.
3. Line 6b = 30% of lines 1-5b.
4. Lines 7a-11 (fuel cell): only at your main home. Line 11 = smaller of 30% of the cost or $1,000 per kW of capacity (at least 0.5 kW, in half-kW steps).
5. Line 12: carryforward from line 16 of the 2024 Form 5695.
6. Line 14 (tax limit): Form 1040 line 18 less Schedule 3 lines 1-4, 6c, 6d, 6f, 6g, 6h, 6l, 6m, Form 5695 line 32 and the child tax credit (Form 1040 line 19). So this credit comes after every other nonrefundable credit, including the child tax credit.
7. Line 15 = smaller of 13 or 14 → Schedule 3 line 5a. Line 16 = unused credit; the 2025 instructions say it carries to 2026, and the form must be filed even if none is used this year.

## Part II: energy efficient home improvement credit (Schedule 3 line 5b)
Main home in the U.S., an existing home (not new construction), and you placed the items in service first. 30% of cost, with these caps:

| item | line | cap |
|---|---|---|
| insulation and air sealing | 18b | $1,200 |
| exterior doors | 19c / 19h | $250 each, $500 total |
| windows and skylights | 20d | $600 |
| central air conditioners | 22d | $600 |
| gas, propane or oil water heaters | 23d | $600 |
| gas, propane or oil furnaces and hot water boilers | 24d | $600 |
| panelboards and circuits that enable another 2025 item | 25e | $600 |
| home energy audit by a certified auditor with a written report | 26c | $150 |
| all of the above together | 28 | $1,200 |
| heat pumps, heat pump water heaters, biomass stoves and boilers | 29h | $2,000, on top of line 28 |

- **QMID required.** Every item except insulation and the audit needs its 4-character Qualified Manufacturer Identification Number. An item without one gets no credit, and the skill asks for it.
- **Subsidies.** Utility subsidies not included in income reduce the cost.
- **Tax limit (line 31).** Form 1040 line 18 less Schedule 3 lines 1-4, 6d and 6l. Line 32 is the smaller of line 30 or line 31, and goes to Schedule 3 line 5b. This credit comes before the child tax credit.

## Order with other credits
Part II (5b) is figured before the child tax credit. Part I (5a) is figured after it. The pipeline therefore runs Part II, then Schedule 8812, then Part I.

## Refers out
- Joint occupants or a condo / co-op share (lines 7c, 32a, 32b).
- More than 20% business use of the home.
- Part I with children or other dependents, because Schedule 8812 Credit Limit Worksheet B isn't built.

## Asks the person
See `questions.json`.
