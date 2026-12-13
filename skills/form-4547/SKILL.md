---
name: form-4547
description: Trump account election (Form 4547, Rev. December 2025) for 2025 and 2026 - decides for each child whether a Trump account can be opened (under 18) and whether the child gets the $1,000 pilot program contribution (born 2025-2028, U.S. citizen, valid SSN, your qualifying child), and how many forms are needed. Changes no tax line. Use when the household has a child born in 2025-2028 or asks about Trump accounts.
license: Apache-2.0
metadata:
  display_name: "Form 4547"
---
# Form 4547: Trump account election

Beta. Not tax advice. Logic in `calc/form_4547.py`; rules in `rules/<year>/constants.json`.

Form 4547 is an **election**, not a tax computation: it asks Treasury to open a Trump account for a child and, for a child born in 2025-2028, to deposit the $1,000 pilot program contribution. Nothing on Form 1040 changes. It can be filed with the return or on its own.

## Per child
- **Account (Parts I, II, IV):** the child hasn't reached 18 by the end of the year, and you're authorized to open it (Part II line 6). The person in Part I becomes the responsible party.
- **Pilot contribution (Part III line 7):** born in 2025-2028, a U.S. citizen, a valid social security number, and your qualifying child (the instructions allow the election when you expect the child to be your qualifying child).
- Two children per form; more children need another form.
- Treasury sends account activation information starting in May 2026.

## 2026
From July 4, 2026 an employer may contribute up to $2,500 a year (W-2 box 12 code TA), excluded from the employee's income; the yearly limit for all contributions is $5,000. Code TA needs no entry on the return.

## Facts
`trump_accounts [{name, date_of_birth, us_citizen, has_valid_ssn, qualifying_child, authorized}]`. Without it, the pipeline checks dependents born 2025-2028 and adds a note.

## Gives
No lines. `children` (eligibility per child), `forms_needed`, `notes`.
