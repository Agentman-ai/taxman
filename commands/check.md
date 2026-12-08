---
description: Check facts.json for keys the Taxman engine would ignore and answers it still needs
argument-hint: "[path to facts.json]"
---
Facts file: $ARGUMENTS (or `facts.json` if none was given; if it doesn't exist, ask for it).

Run `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman check <facts file>`. Explain each warning in plain words and fix it in the facts file (a misspelled key, or a question to ask the person). Rerun until there are no warnings.
