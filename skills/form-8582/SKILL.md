---
name: form-8582
description: Passive activity loss limits (Form 8582, 2025) - Part I nets rental real estate with active participation (Part IV) and other passive activities (Part V), Part II gives the $25,000 special allowance ($12,500 married filing separately, lived apart) phased out by 50% of modified AGI over $100,000 ($50,000), Parts VI-VIII allocate the special allowance and the unallowed loss to each activity and give the 2026 carryforward. Also decides whether the form is required (the rental-only exception). Use after schedule-e lists its passive activities.
license: Apache-2.0
metadata:
  display_name: "Form 8582"
---
# Form 8582: passive activity loss limitations

Beta. Not tax advice. All arithmetic in `calc/form_8582.py`; amounts in `rules/2025/constants.json`.

## Lines
- **Parts IV and V:** for each activity, column (a) is current net income, (b) current net loss and (c) the prior-year unallowed loss (2024 Part VII column (c)). Columns (d) and (e) are the overall gain or loss.
  - Part IV is rental real estate with active participation.
  - Part V is everything else, including Part IV activities when married filing separately and living together.
- **Lines 1a-1d and 2a-2d** total Parts IV and V. **Line 3** = 1d + 2d. If line 3 is zero or more, every loss is allowed.
- **Part II** runs only if line 1d is a loss and you're not MFS living together:
  - Line 4 = the smaller of the line 1d and line 3 losses.
  - Line 5 = $150,000 ($75,000 MFS).
  - Line 6 = modified AGI.
  - Line 8 = 50% of (5 − 6), at most $25,000 ($12,500).
  - Line 9 = the smaller of lines 4 and 8.
- **Line 10** = income on lines 1a + 2a. **Line 11** = 9 + 10.
- **Allocation:**
  - Part VI spreads line 9 over the Part IV overall losses by ratio.
  - Part VII spreads the unallowed loss (line 3 loss − line 9) over what's left, plus the Part V overall losses.
  - Part VIII: allowed = (net loss + prior loss) − unallowed. Rounding goes to the largest loss so totals match.

## Modified AGI (line 6)
AGI without any passive activity loss, and without:
- taxable social security,
- the IRA deduction,
- the deductible part of SE tax,
- the student loan interest deduction,
- the savings bond and adoption benefit exclusions.

`modified_agi()` takes AGI figured without passive items plus whichever of those were used in it.

## Not required (the exception)
The form isn't needed when all of these hold:
- the only passive activities are rentals with active participation;
- there are no prior-year unallowed losses and no passive credits;
- the net loss is $25,000 or less ($12,500 MFS, lived apart);
- MAGI is $100,000 or less ($50,000);
- you're not a limited partner or beneficiary in a rental.

## Selling an activity
An entire disposition in a fully taxable sale to an unrelated person (with its Form 4797 gain or loss from form-4797):
- **Overall loss** (current result + sale gain − suspended losses): not passive. All its losses are allowed and it stays out of Parts IV-V.
- **Overall gain:** the sale gain goes in column (a) as passive income, which can free other activities' losses, and its own losses are allowed.

## Passive credits
Credits from passive activities are limited by form-8582-cr, which takes this form's line 3 (net passive income) and line 9 (special allowance used by losses).

## Refers out
- Commercial revitalization deductions.
- Publicly traded partnerships.
- Partial dispositions.
- Part IX (one activity reported on two or more forms) isn't built; activities from schedule-e report on Schedule E only.
