---
description: "Review a prepared 2025 return before filing: what to fix, ask and write in"
argument-hint: "[path to facts.json]"
---
Use the `taxman-review` skill. Facts file: $ARGUMENTS (or `taxman-2025/facts.json`, then `facts.json`, if none was given).

Find Python 3.10+ first (`python3`, then `python`, then `py -3` on Windows) and use it below as `python`; if none, say Taxman needs Python 3.10 or later (python.org/downloads). Run the engine as `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python -m agentman_taxman <command>`, installing `pypdf pikepdf` with `python -m pip` if needed.

Run `review <facts file> --out <the facts file's folder>/taxman-out` and follow the skill: fix every `fix`, ask every `ask` in one batch, check the answers against each other, then rerun `check`, `prepare` and `review` yourself until none are left. Then show the totals, the `traced` table, the write-ins and notes, `${CLAUDE_PLUGIN_ROOT}/skills/taxman/DISCLAIMER.md` word for word, and the filing checklist.
