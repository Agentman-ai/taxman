---
name: state-returns
description: Shared machinery for Taxman's state income tax returns - the registry of states Taxman prepares (states.json - California Form 540, New York Forms IT-201 and IT-203, New Jersey Form NJ-1040, Pennsylvania Form PA-40, Illinois Form IL-1040, Ohio Form IT 1040, Georgia Form 500, North Carolina Form D-400, Virginia Form 760, Michigan Form MI-1040, Arizona Form 140, Indiana Form IT-40, Maryland Form 502), how a state return is chosen from the facts (a state block or the home address, and residency where a state has more than one form), W-2 state and local boxes 15-20, the federal Schedule A a state starts from, the state PDF writer, and what every state skill provides. Read when adding a state or when taxman prepare or review produces a state return.
license: Apache-2.0
metadata:
  display_name: "State returns"
---
# State returns

Taxman prepares a state return next to the federal one for each state in `states.json` that applies. `taxman prepare` runs each state whose facts block (`california`, `new_york`, `new_jersey`, `pennsylvania`) is present or whose postal code is the address's state; where a state has more than one form, an entry's `residency` list picks it (the block's `residency`, else `full_year` when the address is in that state and `nonresident` when it isn't: New York IT-201 or IT-203). It runs the states in registry order, writes `result-<stem>.json` and `return-<stem>-packet.pdf`, and `taxman review` adds a section per state with what to ask, what isn't covered and a checklist. `taxman check` accepts the facts paths each state lists in its fact_paths.json file (`paths` under the state's block; `federal_paths` for fields on federal facts that only that state reads).

## A state skill provides
- `calc/<module>.py` with `run(facts, fed, tax_year)` (or `run(facts, fed, tax_year, others)`, to read the returns already prepared, by state: the New Jersey, Pennsylvania, Illinois, Ohio, Georgia, North Carolina, Virginia, Michigan, Arizona, Indiana and Maryland credits read New York's IT-203) returning `lines`, `summary`, `open_items` (each `gap_id` and `question`), `out_of_scope`, `notes`; and `review_checklist(result, facts)`.
- `calc/<filler>.py` with `fill(result, facts, tax_year, out_dir)` filling the state's own PDFs.
- `rules/<year>/` with every amount and its source; `forms/<year>/` with the state's PDFs, their field maps and SHA-256; fact_paths.json, questions.json and triggers.json files; tests worked by hand.

## Shared here (`calc/state_common.py`)
Money rounding (whole dollars, half up), rules loading, W-2 boxes 15-17 for a state and 19-20 for a locality, other states on W-2s, the federal Schedule A (from the federal return, or figured when only the state itemizes), the PDF writer and packet (flattened, with checkbox states kept as set). Nothing here computes a state's tax.

## Not covered
Part-year and nonresident returns other than New York's IT-203, resident credits for tax paid to another state other than those of New Jersey, Pennsylvania, Illinois, Ohio, Georgia, North Carolina, Virginia, Michigan, Arizona, Indiana and Maryland, and states not in `states.json`: each state skill says what it refers out.
