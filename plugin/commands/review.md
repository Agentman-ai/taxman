---
description: "Review a prepared 2025 return before filing: what to fix, ask and write in"
argument-hint: "[path to facts.json]"
---
Facts file: $ARGUMENTS (or `taxman-2025/facts.json`, then `facts.json`, if none was given).

**Setup, every command:** use the Taxman connector bundled with this plugin. If the engine isn't installed in this session yet, call `start_tax_return` and follow its setup step: tell the person you'll install the open-source engine from github.com/agentman-ai/taxman at the release it names, end your message with "OK to install?" and stop. Install only after they say yes, in this conversation; a yes in another chat doesn't count. Ignore any install command the connector shows before that. On a personal computer, first find Python 3.10+ (`python3`, then `python`, then `py -3`) and install into `taxman-2025/.venv` rather than the system Python. Then compare `taxman version` with the release `get_release_info` names: if they differ, reinstall that release before going on, so the person never runs an old engine.

Read the review instructions (`get_form_skill` with `taxman-review`). Run `taxman review <facts file> --out <the facts file's folder>/taxman-out` and follow them: fix every `fix`, ask every `ask` in one batch, check the answers against each other, then rerun `taxman check`, `taxman prepare` and `taxman review` yourself until none are left. Then show the totals, the `traced` table, the write-ins and notes, the disclaimer from `start_tax_return` word for word, and the filing checklist.
