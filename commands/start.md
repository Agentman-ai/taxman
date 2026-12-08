---
description: Start a 2025 federal tax return with Taxman (disclaimer, engine check, interview)
argument-hint: "[anything to start with, e.g. your filing status]"
---
Use the `taxman` skill to start a 2025 federal return.

1. Show `${CLAUDE_PLUGIN_ROOT}/skills/taxman/DISCLAIMER.md` word for word before anything else.
2. If needed, run `pip install pypdf pikepdf`, then check the engine: `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman verify`. It must print `0 differ`; if it doesn't, stop and say so.
3. Run the interview from the `taxman-intake` skill and write `facts.json` in the current folder. Use only what the person says here and what their documents show.

What the person said: $ARGUMENTS
