---
name: form-8283
description: Noncash charitable contributions (Form 8283, Rev. December 2025) for a 2025 return - values each gift by the Pub. 526 rules (used clothing and household items in good condition, vehicles at the charity's sale price from Form 1098-C, property held a year or less limited to basis, appreciated long-term property at value as capital gain property for the 30% limit), groups similar items, decides Section A or B, checks the required columns, appraisals and attachments, and gives Schedule A line 12. Use whenever someone gives goods, a car, stock or other property to charity.
license: Apache-2.0
metadata:
  display_name: "Form 8283"
---
# Form 8283: noncash charitable contributions

Beta. Not tax advice. All arithmetic in `calc/form_8283.py`; thresholds in `rules/2025/constants.json`.

## How much each gift counts (Pub. 526, 2025)
- **Clothing and household items:** fair market value (thrift-shop value), only if in good used condition or better. An item not in that condition counts only if it's a single item over $500 with a qualified appraisal (Section B).
- **Vehicles:** if the charity sells it, the smaller of the gross proceeds and the value; proceeds of $500 or less allow the smaller of $500 or the value; if the charity uses it significantly, improves it or gives it to a needy person, the value. Over $500 needs Form 1098-C (or another acknowledgment) attached.
- **Property held 1 year or less, and inventory:** value less the gain that would be short-term or ordinary, which generally limits it to basis.
- **Property held more than 1 year that went up in value:** value, as capital gain property: `schedule-a` applies the 30% limit (20% for private nonoperating foundations, where only publicly traded stock keeps its value) through Pub. 526 Worksheet 2. Tangible property the charity puts to an unrelated use is reduced to basis.

## Form 8283
- Needed when a gift, or a group of similar items, is over $500. Similar items are added together even across charities.
- **Section A:** $5,000 or less, and publicly traded securities, vehicles with an acknowledgment, and inventory at any amount. Columns (d)-(i): date given, date acquired, how acquired, cost or basis (not needed for public securities held over 12 months), value, and how value was found.
- **Section B:** over $5,000, or clothing or household items not in good condition over $500. Needs a qualified appraisal (signed no earlier than 60 days before the gift, received by the return's due date), the appraiser's and the charity's signatures. Attach the appraisal for art of $20,000 or more, deductions over $500,000, and the not-good-condition items.

## How it runs
`run({"noncash_gifts": [...]}, 2025)`; each gift's facts are listed in the docstring. Gives Schedule A's Worksheet 2 categories (`schedule_a.charitable_noncash`, `charitable_capital_gain_50`, `charitable_noncash_other_orgs`, `charitable_capital_gain_other_orgs`), the total (`schedule_a.noncash_total`), `schedule_a.form_8283_completed` and `schedule_a.charity_special_gifts`.

## Refers out
Bargain sales, partial interests, restricted use, real estate and conservation gifts, and appreciated property other than publicly traded stock given to a private nonoperating foundation.

## Files
`calc/form_8283.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
