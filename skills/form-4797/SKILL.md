---
name: form-4797
description: Sales of business and rental property (Form 4797, 2025) - a sold rental's building in Part III (section 1250, straight line so no ordinary recapture), its land in Part I, appliances and furnishings in Part III (section 1245, depreciation recaptured as ordinary income), property held a year or less in Part II, the 5-year lookback of section 1231 losses (line 8), and lines 1-9 of the Unrecaptured Section 1250 Gain Worksheet. Gives the gain to Schedule D line 11, the ordinary amount to Schedule 1 line 4, the unrecaptured section 1250 gain to schedule-d, and each property's gain to schedule-e and form-8582. Takes Form 6252 installment gains on lines 4 and 10 and year-of-sale recapture on line 13. Also takes an S corporation open account loan repaid above its basis (Form 7203 line 34) as an ordinary gain on Part II line 10. Use whenever someone sold a rental property or property used in a business.
license: Apache-2.0
metadata:
  display_name: "Form 4797"
---
# Form 4797: sales of business property

Beta. Not tax advice. All arithmetic in `calc/form_4797.py`; amounts in `rules/2025/constants.json`.

## Where each sale goes
- **Held 1 year or less** (sold on or before the anniversary of the purchase date): Part II line 10. The whole gain or loss is ordinary.
- **Held more than 1 year:**
  - Land, and other business property that isn't depreciated: Part I line 2.
  - A depreciated building or equipment sold at a gain: Part III.
  - A depreciated building or equipment sold at a loss: Part I line 2.
- **Land and building are separate.** Per the Form 4797 instructions, a building goes in Part III and its land in Part I, so the sale price, cost and selling expenses are split between them.

## Part III
- **Lines 20-24:** line 23 adjusted basis = cost plus improvements plus selling expenses (line 21) − depreciation allowed or allowable (line 22). Line 24 gain = sale price − line 23.
- **Section 1245 (appliances, furniture, equipment):** line 25b = the smaller of the gain and the depreciation. It's ordinary income.
- **Section 1250 (buildings):** with straight-line depreciation, line 26g = 0 (the form's own instruction), so no ordinary recapture.
- **Lines 30-32:** line 31 (ordinary) goes to line 13; line 32 (the rest) goes to Part I line 6.

## Part I and Part II
- **Form 6252 installment sales:** the installment gain on section 1231 property held more than a year goes on line 4 (line 7 = lines 2 + 4 + 6); held a year or less on line 10; year-of-sale recapture (Form 6252 line 12) on line 13.
- **Line 7** = lines 2, 4 and 6.
  - A loss goes to line 11 (ordinary).
  - A gain goes to Schedule D line 11, less any nonrecaptured section 1231 losses from the 5 prior years (line 8). That part is ordinary, on line 12.
- **Line 17** = lines 10-16. Line 18b → Schedule 1 line 4.

## Unrecaptured section 1250 gain (Schedule D instructions worksheet, lines 1-9)
Line 1 = the smaller of each building's depreciation and its gain (lines 22 and 24). Line 2 subtracts line 26g. Line 7 = the smaller of that and the line 7 gain. Line 9 = line 7 − line 8. schedule-d finishes lines 10-18 to give Schedule D line 19, which is taxed at no more than 25% in the Schedule D Tax Worksheet (tax-computation).

## Year-of-sale depreciation
schedule-e figures the sale year's depreciation: the months before the month of sale plus half that month (Pub. 946). The pipeline adds it to the earlier years' depreciation for line 22 unless line 22 is given.

## Passive losses
Each property's gain goes to form-8582 (by property). In an entire, fully taxable sale to an unrelated person:
- With an overall loss (including suspended losses), every loss is deductible in full.
- With an overall gain, the gain is passive income and can free other passive losses.

## Asks the person
For each item sold:
- What it is: building, land, or furnishings/equipment.
- Dates bought and sold.
- Sale price, cost plus improvements, and selling expenses, split between land and building.
- Depreciation through the sale, if schedule-e doesn't have it.
- Whether it was reported on Form 1099-S.
- Any net section 1231 losses in the last 5 years not yet recaptured.

## Refers out
- A home that was ever the main home (section 121 exclusion).
- A disposition marked installment: run it through form-6252 instead, which feeds lines 4, 10 and 13.
- Like-kind exchanges (Form 8824).
- Casualties and thefts (Form 4684).
- Related-party sales.
- Faster-than-straight-line depreciation on buildings (line 26a).
- Section 1231 amounts from K-1s.
- Partial dispositions.
