---
description: Review a prepared 2025 return before filing: what to fix, ask and write in
argument-hint: "[path to facts.json]"
---
Use the `taxman-review` skill. Facts file: $ARGUMENTS (or `facts.json` if none was given).

Run `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman review <facts file> --out taxman-out` and follow the skill: fix every `fix`, ask every `ask` in one batch, rerun `check`, `prepare` and `review` until none are left. Then show the totals, the `traced` table, the write-ins and notes, `${CLAUDE_PLUGIN_ROOT}/skills/taxman/DISCLAIMER.md` word for word, and the filing checklist.
