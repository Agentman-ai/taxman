---
name: schedule-3
description: Additional credits and payments (Schedule 3, 2025). Adds the foreign tax credit, child and dependent care credit, education credits, saver's credit, the two Form 5695 energy credits, the adoption credit, the credit for the elderly or disabled, the home EV charger credit (Form 8911), the clean vehicle credits (Form 8936), the general business credit (Form 3800, line 6a), the net premium tax credit, extension payments and excess social security withheld, and refers out the credits and payments not built yet. Use whenever foreign tax, Form 2441, Form 8863, Form 8880, Form 5695, Form 8839, Schedule R, Form 8911, Form 8936, Form 8962, an extension payment, two or more employers' W-2s, or any other Schedule 3 item applies.
license: Apache-2.0
metadata:
  display_name: "Schedule 3"
---
# Schedule 3: additional credits and payments

Beta. Not tax advice. Adds only. `calc/schedule_3.py`.

Built: line 1 (foreign tax credit, from foreign-tax-credit or form-1116), line 2 (child and dependent care credit, from form-2441), line 3 (nonrefundable education credits, from form-8863 line 19), line 4 (saver's credit, from form-8880 line 12), line 5a (residential clean energy credit, form-5695 line 15) and line 5b (energy efficient home improvement credit, form-5695 line 32). Line 6c (adoption credit, form-8839 line 18), line 6d (credit for the elderly or disabled, schedule-r line 22), line 6f (new clean vehicle credit, personal use, form-8936 line 13), line 6j (alternative fuel vehicle refueling property credit, personal use, form-8911 line 10) and line 6m (previously owned clean vehicle credit, form-8936 line 18); line 7 = lines 6a-6z (only 6a, 6c, 6d, 6f, 6j and 6m built). Line 8 = lines 1-4 + 5a + 5b + 7 and goes to Form 1040 line 20.

Part II: line 9 (net premium tax credit, form-8962 line 26), line 10 (amount paid with Form 4868 or 2350; not the card fee), line 11 (excess social security and tier 1 RRTA withheld). Line 15 = lines 9 + 10 + 11 (12 and 14 not built) and goes to Form 1040 line 31.

Line 11, per person (figured separately for each spouse): only with two or more employers; each employer counts at most $10,918.20 (6.2% of the 2025 wage base of $176,100); the credit is the total above $10,918.20. If one employer withheld more than $10,918.20, that excess isn't claimed here: the employer adjusts it, or the person files Form 843. Tier 2 RRTA goes on Form 843. Someone with both social security and tier 1 RRTA withheld is referred out.

Line 6a: general business credit (form-3800 line 38; for now only the business part of Form 8936 Part II and Form 8911 Part I), included in line 7.

Not built (refers out): prior year minimum tax credit, other nonrefundable credits, fuel tax credit (line 12) and line 13 payments. Line list in `rules/2025/lines.json`.
