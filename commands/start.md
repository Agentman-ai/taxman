---
description: Start a 2025 federal tax return with Taxman (disclaimer, engine check, interview, then prepare and review)
argument-hint: "[anything to start with, e.g. your filing status]"
---
Use the `taxman` skill to do a 2025 federal return from start to finish.

1. Show `${CLAUDE_PLUGIN_ROOT}/skills/taxman/DISCLAIMER.md` word for word before anything else.
2. Find Python 3.10+ first (`python3`, then `python`, then `py -3` on Windows) and use it below as `python`; if none, say Taxman needs Python 3.10 or later (python.org/downloads). Run the engine as `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python -m agentman_taxman <command>`, installing `pypdf pikepdf` with `python -m pip` if needed. Run `verify`: it must print `0 differ`; if it doesn't, stop and say so.
3. Work in a folder of its own: create `taxman-2025/` in the current folder (or use the one already there) and keep `facts.json`, `taxman-out/` and every other file inside it.
4. Run the interview from the `taxman-intake` skill. Use only what the person says here and what their documents show. If they mention a document that isn't attached, ask them to send it.
5. Read the summary back. When they confirm it, carry straight on in the same turn: `check`, `prepare` and the review from the `taxman-review` skill. Don't hand them commands to run.

What the person said: $ARGUMENTS
