---
description: Compute the 2025 return from facts.json, fill the official IRS PDFs and review it
argument-hint: "[path to facts.json]"
---
Use the `taxman` skill. Facts file: $ARGUMENTS (or `taxman-2025/facts.json`, then `facts.json`, if none was given).

Find Python 3.10+ first (`python3`, then `python`, then `py -3` on Windows) and use it below as `python`; if none, say Taxman needs Python 3.10 or later (python.org/downloads). Run the engine as `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python -m agentman_taxman <command>`, installing `pypdf pikepdf` with `python -m pip` if needed.

1. Run `check <facts file>` and fix every warning first.
2. Run `prepare <facts file> --out <the facts file's folder>/taxman-out`.
3. Every figure comes from the engine; never compute or adjust one yourself.
4. Then run the review from the `taxman-review` skill before giving the person the packet.
