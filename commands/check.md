---
description: Check facts.json for keys the Taxman engine would ignore and answers it still needs
argument-hint: "[path to facts.json]"
---
Facts file: $ARGUMENTS (or `taxman-2025/facts.json`, then `facts.json`, if none was given; if neither exists, ask for it).

Find Python 3.10+ first (`python3`, then `python`, then `py -3` on Windows) and use it below as `python`; if none, say Taxman needs Python 3.10 or later (python.org/downloads). Run the engine as `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python -m agentman_taxman <command>`, installing `pypdf pikepdf` with `python -m pip` if needed.

Run `check <facts file>`. Explain each warning in plain words and fix it in the facts file (a misspelled key, or a question to ask the person). Rerun until there are no warnings.
