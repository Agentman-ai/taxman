---
name: form-3800
description: General business credit (Form 3800, 2025) for individuals - takes the renewable electricity production credit (Form 8835, lines 1f and 4e), the business-use parts of the clean vehicle and refueling property credits (lines 1y and 1s), non-passive carryforwards from earlier years (Part IV) and passive activity credits allowed by form-8582-cr (Part I lines 2-3, Part II lines 32-33), applies Part II Sections A and C (specified credits are allowed against tentative minimum tax), uses carryforwards first, and gives line 38 for Schedule 3 line 6a with the carryback to 2024 and carryforward to 2026. Use when a household has a general business credit or a carryforward of one.
license: Apache-2.0
metadata:
  display_name: "Form 3800"
---
# Form 3800: general business credit

Beta. Not tax advice. All arithmetic in `calc/form_3800.py`; amounts in `rules/2025/constants.json`.

## What's built
- Part III column (e): lines 1f (Form 8835, outside its first 4 years), 1s (Form 8911 Part I), 1y (Form 8936 Part II); line 2. Specified credits: line 4e (Form 8835 production in the 4-year period beginning on the placed-in-service date); line 5.
- Part IV column (f) carryforwards by line and originating year (20-year limit; expired ones are dropped with a note).
- Part I: line 1 (current), lines 2-3 (passive credits before and after form-8582-cr), line 4 (carryforwards), line 6 = 1 + 3 + 4.
- Part II Section A: lines 7-17 (line 13 = 25% of net regular tax over $25,000; line 14 tentative minimum tax; line 17 = smaller of 6 and 16).
- Section C: line 27 = 11 − 13 (no tentative minimum tax limit); 29 = 27 − 28; 30 current specified credits; 32-33 passive specified credits before and after form-8582-cr; 34 specified carryforwards; 36 = 30 + 33 + 34; 37 = smaller of 29 and 36. Line 38 = 28 + 37 → Schedule 3 line 6a.
- Credit ordering: carryforwards (earliest year first) before current-year credits; non-specified credits before specified ones. Part IV column (g) and the carryforward to 2026 by line and originating year.
- Unused 2025 credit is first carried back to 2024 (Form 1040-X) as far as the 2024 limit allows (give `carryback_room_2024` if known); the rest carries forward.
- With a general business credit, attach Form 6251 even with no AMT.

## Refers out
Other credits (research, work opportunity, investment and others), elective payment and transfer elections, the empowerment zone credit (Section B), a carryback from 2026 (amended 2025 return).

## Files
`calc/form_3800.py`, `rules/2025/constants.json`, `tests/`, `questions.json`, `triggers.json`, `provenance.md`.
