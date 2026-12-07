---
name: form-8835
description: Renewable electricity production credit (Form 8835, 2025) for an individual who owns a qualified wind, biomass, geothermal, solar, landfill gas, trash, hydropower or marine facility whose construction began before 2025 - kWh sold times the 2025 rate (0.6 or 0.3 cents after 2021, 3.0 or 1.5 cents before 2022), the 5x increased credit, domestic content and energy community bonuses, the tax-exempt bond reduction and the wind phase-down, within the 10-year credit period; production in the first 4 years goes to Form 3800 line 4e (a specified credit), the rest to line 1f. Use when someone sells electricity from a facility they own.
license: Apache-2.0
metadata:
  display_name: "Form 8835"
---
# Form 8835: renewable electricity production credit

Beta. Not tax advice. All arithmetic in `calc/form_8835.py`; rates in `rules/2025/constants.json`.

## What it does (per facility)
1. Qualifies the facility: construction began before 2025 (later ones use the clean electricity production credit, Form 7211, not built), within the 10-year credit period from the placed-in-service date.
2. Line 1: kWh produced and sold to an unrelated person × the 2025 rate. Placed in service after 2021: $0.006 (wind, closed-loop biomass, geothermal, solar, offshore wind; hydropower and marine after 2022) or $0.003. Before 2022: $0.030 or $0.015.
3. Line 3 phaseout is 0 for calendar 2025. Lines 5a-5d: tax-exempt bond reduction (capped at 15%). Lines 7a-7g: wind facilities placed in service before 2022 lose 20%, 40% or 60% by the year construction began.
4. Line 9: × 5 for facilities placed in service after 2021 that are under 1 MW (ac), began construction before January 29, 2023, or meet prevailing wage and apprenticeship. Lines 10-11: 10% domestic content and energy community bonuses (placed in service after 2022).
5. Line 15 split for Form 3800: electricity produced in the 4-year period beginning on the placed-in-service date → Part III line 4e (specified credit, allowed against tentative minimum tax); the rest → line 1f.

## Asks the person
Dates (construction began, placed in service), kWh sold, Part I line 8 (size, construction date, or prevailing wage), material participation, and the kWh split when the 4-year or 10-year period ends during 2025.

## Refers out
Elective payment and transfer elections, Form 7220 for the prevailing wage route, construction after 2024 (Form 7211), solar facilities placed in service before 2022.

## Passive facilities
A facility you don't materially participate in gives a passive activity credit: it goes to form-8582-cr (Worksheet 4) instead of straight to Form 3800, which then takes the allowed part on Part I line 3 or Part II line 33.
