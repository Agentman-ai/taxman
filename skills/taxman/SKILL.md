---
name: taxman
description: Taxman by Agentman. Prepares a complete 2025 U.S. federal individual income tax return (Form 1040 with its schedules and about 45 supporting forms) and fills the official IRS PDFs, ready to print, sign and mail. Use whenever someone wants to do, check, estimate or understand their 2025 federal taxes. Start here; it runs the intake and every form.
license: Apache-2.0
metadata:
  display_name: "Taxman"
  version: "2025.1.5"
  tax_year: 2025
  source: https://github.com/agentman-ai/taxman
---
# Taxman by Agentman

Free, open-source federal return preparation for **tax year 2025**, from Agentman®. Beta. Not tax advice; the person is responsible for what they file.

**First, before anything else, show the person `DISCLAIMER.md` (next to this file) word for word**, even if the engine can't run here, and again before they file. Don't shorten or reword it.

## Scope
- **Does:** federal Form 1040 for 2025, with Schedules 1, 1-A, 2, 3, A, B, C, D, E, EIC, F, H, J, R, SE, 8812 and about 45 supporting forms. Output is the official IRS PDFs, filled and flattened, for print-and-mail filing.
- **Does not:** state returns, e-file, amended returns, other tax years, or business entity returns (1065, 1120, 1120-S, 1041). When the engine flags something as out of scope, say so plainly and suggest a tax professional for that part.
- **Wrong year:** if the person is filing for a year other than 2025, stop and say this release covers 2025 only. Point them to the release for their year in the repo's tags.
- **Privacy:** everything runs in this session. Nothing the person shares is sent to Agentman. Keep SSNs only in `facts.json`, never in file names or messages.
- **Only this conversation's facts.** Use only what the person tells you here and what their documents show. Never fill in a fact (spouse, state, employer, dependents) from memory, earlier chats or other context; ask instead.

## Running the engine
All arithmetic comes from the engine. **Never compute tax figures yourself**, not even to check them. You need Python 3.10+ and the ability to run code.

**If you can't run code here** (code execution is off, or an incognito or private chat that doesn't run code), say so in one sentence: "Taxman runs its engine in Claude's code sandbox. Turn on code execution, with network access to github.com, in a regular chat, then ask again." Don't send the person to other tax software, and don't estimate. You can still do the intake now and keep the answers for when code runs.

1. **Set up**, using whichever case applies:
   - **This skill's files are on disk** (Claude Code plugin, an uploaded skill, a clone):
     run `pip install pypdf pikepdf`, then run every command below as
     `PYTHONPATH="<this skill's folder>/engine" python -m agentman_taxman <command>` in a single shell call.
   - **You only see this text** (through a connector): first tell the person you're about to install the open-source Taxman engine from GitHub (github.com/agentman-ai/taxman, the release tag below) into your code sandbox, and ask them to approve. Install only after they agree:
     `pip install "git+https://github.com/agentman-ai/taxman@2025.1.5"`
   Add `--break-system-packages` if pip asks.
2. **Verify:** `taxman verify` reruns the 133 benchmark returns and must print `0 differ`. If it doesn't, stop and tell the person this copy isn't the benchmarked one.
3. **Intake:** follow `taxman-intake` (or `intake.md` next to this file) to build `facts.json`.
4. **Check, every time:** run `taxman check facts.json` before every `prepare`, including reruns after the person changes an answer. Fix every warning (usually a misspelled key) before going on.
5. **Compute and fill:** `taxman prepare facts.json --out taxman-out`. This writes:
   - `taxman-out/result.json`: every line of every form.
   - `taxman-out/return-packet.pdf`: the forms in IRS attachment order.
   - Separate PDFs for each form.
6. **Review before handing over:** `taxman review facts.json --out taxman-out`. Follow `taxman-review` (or `review.md` next to this file): fix every `fix`, ask every `ask` in one batch, rerun `prepare` and `review` until none are left. Never hand over a packet with a `fix` open.
7. **Report to the person:**
   - AGI, taxable income, total tax, payments, and the refund or amount owed.
   - The `traced` totals from `review.json`, so they can check them against their documents, plus the `write_in` and `note` items.
   - Show `DISCLAIMER.md` again, word for word, then give them the packet PDF.
8. **Before they file:** walk them through the review's `checklist`: check the packet against their documents, write in any SSNs and address left blank, sign and date, attach W-2s and any 1099s showing withholding, and mail it to the address in the Form 1040 instructions for their state.

## Explaining results
- **"Why is line X this number?"** Read `result.json`, then the form's own skill (`schedule-d`, `form-8863` and so on): its SKILL.md explains the steps and `provenance.md` cites the IRS source.
- **"What if…"** questions: change `facts.json` and rerun `prepare`. Compare the results; don't estimate.

## Verified (release 2025.1.5)
- **IRS Assurance Testing System (ATS) scenarios 8, 12 and 13:** 38 of 52 lines equal the IRS test returns. The other 14 differ on purpose, and each difference is documented with its reason:
  - The scenario 13 draft uses the pre-2025 joint standard deduction.
  - Scenario 12 skips the QBI reductions that the 2025 Form 8995 instructions require.
- **133 frozen test returns**, rechecked by `taxman verify`.
- **Cross-checked** against PolicyEngine-US, and against TurboTax 2025 on four households.

Source and benchmark: github.com/agentman-ai/taxman. AGENTMAN is a registered trademark of Chain of Agents, Inc.
