---
name: state-returns
description: Shared machinery for Taxman's state income tax returns - the registry of states Taxman prepares (states.json - California Form 540, New York Form IT-201, New Jersey Form NJ-1040), how a state return is chosen from the facts (a state block or the home address), W-2 state and local boxes 15-20, the federal Schedule A a state starts from, the state PDF writer, and what every state skill provides. Read when adding a state or when taxman prepare or review produces a state return.
license: Apache-2.0
metadata:
  display_name: "State returns"
---
# State returns

Taxman prepares a state return next to the federal one for a full-year resident of a state in `states.json`. `taxman prepare` runs each state whose facts block (`california`, `new_york`) is present or whose postal code is the address's state, writes `result-<stem>.json` and `return-<stem>-packet.pdf`, and `taxman review` adds a section per state with what to ask, what isn't covered and a checklist. `taxman check` accepts the facts paths each state lists in its fact_paths.json file.

## A state skill provides
- `calc/<module>.py` with `run(facts, fed, tax_year)` returning `lines`, `summary`, `open_items` (each `gap_id` and `question`), `out_of_scope`, `notes`; and `review_checklist(result, facts)`.
- `calc/<filler>.py` with `fill(result, facts, tax_year, out_dir)` filling the state's own PDFs.
- `rules/<year>/` with every amount and its source; `forms/<year>/` with the state's PDFs, their field maps and SHA-256; fact_paths.json, questions.json and triggers.json files; tests worked by hand.

## Shared here (`calc/state_common.py`)
Money rounding (whole dollars, half up), rules loading, W-2 boxes 15-17 for a state and 19-20 for a locality, other states on W-2s, the federal Schedule A (from the federal return, or figured when only the state itemizes), the PDF writer and packet (flattened, with checkbox states kept as set). Nothing here computes a state's tax.

## Not covered
Part-year and nonresident returns, credits for tax paid to another state, and states not in `states.json`: each state skill says what it refers out.
