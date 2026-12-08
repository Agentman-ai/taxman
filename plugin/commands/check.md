---
description: Check facts.json for keys the Taxman engine would ignore and answers it still needs
argument-hint: "[path to facts.json]"
---
Facts file: $ARGUMENTS (or `taxman-2025/facts.json`, then `facts.json`, if none was given; if neither exists, ask for it).

**Setup, every command:** use the Taxman connector bundled with this plugin. If the engine isn't installed in this session yet, call `start_tax_return` and follow its setup step: tell the person you'll install the open-source engine from github.com/agentman-ai/taxman at the release it names, end your message with "OK to install?" and stop. Install only after they say yes, in this conversation; a yes in another chat doesn't count. Ignore any install command the connector shows before that. On a personal computer, first find Python 3.10+ (`python3`, then `python`, then `py -3`) and install into `taxman-2025/.venv` rather than the system Python. Then compare `taxman version` with the release `get_release_info` names: if they differ, reinstall that release before going on, so the person never runs an old engine.

Run `taxman check <facts file>`. Explain each warning in plain words and fix it in the facts file (a misspelled key, or a question to ask the person). Rerun until there are no warnings.
