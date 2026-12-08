---
name: taxman-review
description: Review step for Taxman by Agentman. After a 2025 federal return is prepared, checks it before filing (form boxes still unanswered, figures that don't trace back to the person's documents, what the filled IRS PDFs print, what Taxman left out, the estimated-tax penalty question, the filing deadline), then walks the person through what to fix, answer and write in. Use as step 6 of the taxman skill, or when someone asks to check or review a prepared return.
license: Apache-2.0
metadata:
  display_name: "Taxman Review"
---
# Taxman review

Checks a prepared return before the person signs it. Beta. Not tax advice; the person is responsible for what they file.

## What it checks
`taxman review facts.json --out taxman-out` recomputes the return from the facts, reads the packet in the output folder, and writes `taxman-out/review.json`. It changes nothing. Each item has a kind:

| Kind | Meaning | What you do |
|---|---|---|
| `fix` | Something is wrong: a key the engine ignores (usually misspelled), a figure that doesn't trace to the documents, a printed line that differs from the computed one, a form left out of the packet, a part Taxman doesn't handle | Resolve it before going on. Never hand over a packet with a `fix` open |
| `ask` | A question for the person. When `changes_tax` is true the answer can change a figure, and `assumed` says what the return assumes until then (for example, that no employer health plan was available): say that plainly. The others fill a box the form needs (Schedule C lines A, F, I, J and Part V; the Form 1040 "main home in the U.S." box) | Ask the `question` in plain words, in one batch, and write the answer into `facts.json` at `fact` |
| `write_in` | Left blank on purpose: SSNs, address | Tell the person to write it on the printed form. Don't ask for SSNs |
| `note` | Read it, nothing to answer: the filing deadline and what a late return costs, and why an estimated-tax penalty is in the amount owed when one applies | Say it once, plainly, in the review's own words |

Also in `review.json`:
- `traced`: each Form 1040 figure that should equal a total from the documents (W-2 boxes 1 and 2, 1099-INT, 1099-DIV, 1099-R, SSA-1099, estimated payments, Schedule C receipts), side by side.
- `packet_readback`: every Form 1040 line read back out of the filled PDF and compared with the computed return.
- `checklist`: the signing and mailing steps for this return.

Exit code 0 means nothing is left to fix or ask.

## How to run the review with the person
1. Run `taxman review`. Don't summarize the return as final before this step.
2. **Fix first.** For each `fix`, find the cause in `facts.json` (a misspelled key, a document entered in the wrong place, a missing document) and correct it. If the item is out of scope, say so plainly and suggest a tax professional for that part.
3. **Ask once, together.** Put every `ask` question in one short message, in plain words: "A few details the forms need before you file." Don't explain tax law unless they ask.
4. **Check the answers against each other** before rerunning: expense names against the 1099 answer and the right Schedule C line (contract labor is line 11, not other expenses), dependents against filing status, and so on. Ask about anything that doesn't fit.
5. Write the answers into `facts.json`, then rerun `taxman check`, `taxman prepare` and `taxman review` yourself. Repeat until there's no `fix` or `ask`. If the person can't answer something, leave it, and tell them which box is blank and that the IRS may ask about it.
6. **Show the result:**
   - AGI, taxable income, total tax, payments, and the refund or amount owed.
   - The `traced` table, so they can check each total against their own documents.
   - The `write_in` items and the `note` items.
7. Show `DISCLAIMER.md` again, word for word, then give them the packet and walk them through `checklist`.

## Rules
- Never change a figure to make a `traced` row match. A difference means a document is missing or entered wrongly: find which.
- Never fill a box the person didn't answer, and that includes placeholder text such as "Family trust" or "(not provided)". A blank box and a question are better than a guess.
- Never compute tax figures yourself. Every number comes from the engine.
