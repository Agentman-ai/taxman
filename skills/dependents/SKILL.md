---
name: dependents
description: Decides who is a dependent for 2025 and what each person qualifies for - qualifying child or qualifying relative, child tax credit, credit for other dependents, earned income credit child, child care qualifying person, head of household qualifying person. Use whenever the household lists children or other people they support.
license: Apache-2.0
metadata:
  display_name: "Dependents"
---
# Dependents

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All rules are in `calc/dependents.py`; one row per person.

- Qualifying child: son, daughter, stepchild, foster or adopted child, sibling, half or step sibling, or a descendant of any of them; younger than you (or your spouse) and under 19 at year end, under 24 if a full-time student, or any age if permanently disabled; lived with you more than half the year (birth or death in the year counts); did not provide over half of their own support; no joint return except to claim a refund.
- Qualifying relative: related (or lived with you all year), gross income under $5,200, you provided over half of their support, and not anyone's qualifying child.
- Child tax credit: qualifying child under 17 with an SSN valid for work, and at least one filer has a valid SSN.
- Credit for other dependents: any other dependent who is a U.S. citizen, national or resident alien with an SSN, ITIN or ATIN.
- Earned income credit child: the qualifying child tests (not support), main home in the U.S. over half the year; a child released to a noncustodial parent (Form 8332) doesn't count.
- Child care: a dependent qualifying child under 13, or a dependent or spouse unable to care for themselves who lived with you over half the year.

## Asks the person
For each person: relationship, date of birth, months lived with you, student or disability status, ID type, and for relatives, gross income and who provided support.

## Refers out (not built)
Tiebreaker rules when a child qualifies for more than one person; multiple support agreements.
