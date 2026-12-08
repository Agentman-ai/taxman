---
description: Compute the 2025 return from facts.json and fill the official IRS PDFs
argument-hint: "[path to facts.json]"
---
Use the `taxman` skill. Facts file: $ARGUMENTS (or `facts.json` if none was given).

1. Run `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman check <facts file>` and fix every warning first.
2. Run `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman prepare <facts file> --out taxman-out`.
3. Every figure comes from the engine; never compute or adjust one yourself.
4. Then run the review (`/taxman:review`) before giving the person the packet.
