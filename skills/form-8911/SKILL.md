---
name: form-8911
description: Alternative fuel vehicle refueling property credit (Form 8911, Rev. December 2025, for 2025) - mainly a home EV charger - 30% of the cost of personal-use property at your main home, up to $1,000 per item, only in an eligible census tract and only for property placed in service by June 30, 2026, limited by tax after other credits and the tentative minimum tax, to Schedule 3 line 6j. Business-use part goes to Form 3800 line 1s (form-3800). Use whenever someone installed an EV charger or other alternative fuel refueling equipment in 2025.
license: Apache-2.0
metadata:
  display_name: "Form 8911"
---
# Form 8911: alternative fuel vehicle refueling property credit

Beta. Not tax advice. All arithmetic in `calc/form_8911.py`; amounts in `rules/2025/constants.json`.

## What qualifies
- Equipment that recharges an electric vehicle (bidirectional chargers too) or dispenses another alternative fuel, other than a building or its structural parts.
- Placed in service in 2025 (installed and working), original use beginning with you, used mainly in the U.S.
- Personal use: installed at your **main home**. Two- and three-wheel vehicle chargers qualify only as business property.
- In an **eligible census tract**: look up the address's 11-digit census tract GEOID with the Census Bureau's tool and find it in Appendix B of the instructions. Not listed means no credit.
- Ends for property placed in service after **June 30, 2026** (P.L. 119-21).

## Schedule A (one per property)
- Line 8 cost; line 9 business-use percentage; lines 10-16 the business part (6% of the cost less any section 179, or 30% with prevailing wage and apprenticeship, up to $100,000).
- Lines 17-21 the personal part: main home (line 17), personal share of the cost (line 18), 30% (line 19), $1,000 (line 20), the smaller (line 21).

## Form 8911
- **Part I** (lines 1-3) business credit: line 3 → Form 3800 Part III line 1s (form-3800), which applies the general business credit limit.
- **Part II** personal credit:
  - Line 4 = total of Schedule A line 21.
  - Line 5 = Form 1040 line 16 + Schedule 2 line 1z.
  - Line 6a = foreign tax credit; line 6b = Form 1040 line 19 and Schedule 3 lines 2-5 and 7 (other than 6a, 6b, 6k and this credit); line 7 = 5 − 6c.
  - Line 8 = tentative minimum tax (Form 6251 line 9), figured even when no AMT is owed; line 9 = 7 − 8.
  - **Line 10** = smaller of lines 4 and 9 → Schedule 3 line 6j. Any unused personal credit is lost; it doesn't carry forward.
- Reduce the charger's basis by the credit.

## Asks the person
For each charger: what it is, the date it was installed and working, the address's census tract GEOID and whether it's in Appendix B, the cost, any business use, and whether it's at the main home.

## Refers out
The 30% business rate with prevailing wage and apprenticeship (Form 7220), credits passed through from partnerships and S corporations, elective payment and transfer elections, and recapture.
