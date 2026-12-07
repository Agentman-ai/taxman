---
name: schedule-1a
description: Additional deductions on Schedule 1-A (2025, Form 1040 line 13b) - no tax on tips, no tax on overtime, car loan interest, and the enhanced $6,000 deduction for seniors born before January 2, 1961 - with each phase-out. Run on every return; the senior deduction applies automatically by date of birth.
license: Apache-2.0
metadata:
  display_name: "Schedule 1-A"
---
# Schedule 1-A: additional deductions

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/schedule_1a.py`. Modified AGI is AGI plus excluded foreign and Puerto Rico income.

- Tips: qualified tips up to $25,000, less $100 per $1,000 of income over $150,000 ($300,000 joint). Occupation must be on the IRS list.
- Overtime: the premium part, up to $12,500 ($25,000 joint), less $100 per $1,000 over $150,000 ($300,000 joint).
- Car loan interest: up to $10,000, less $200 per $1,000 (rounded up) over $100,000 ($200,000 joint).
- Seniors: $6,000 per person born before January 2, 1961 with a valid SSN, less 6% of income over $75,000 ($150,000 joint).
- Tips, overtime and seniors are not allowed when married filing separately.

Total goes to Form 1040 line 13b. It does not change AGI.

## Asks the person
Whether the tipped job is on the IRS occupation list. The amounts of qualified tips, qualified overtime and qualified car loan interest come from the person's statements.
