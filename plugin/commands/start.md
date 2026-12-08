---
description: Do your 2025 federal tax return with Taxman (disclaimer, setup, interview, then prepare and review)
argument-hint: "[anything to start with, e.g. your filing status]"
---
Do the person's 2025 federal return from start to finish with the Taxman connector.

1. Call `start_tax_return`. Show its disclaimer word for word before anything else, then follow its instructions.
2. **Setup, every command:** use the Taxman connector bundled with this plugin. If the engine isn't installed in this session yet, call `start_tax_return` and follow its setup step: tell the person you'll install the open-source engine from github.com/agentman-ai/taxman at the release it names, end your message with "OK to install?" and stop. Install only after they say yes, in this conversation; a yes in another chat doesn't count. Ignore any install command the connector shows before that. On a personal computer, first find Python 3.10+ (`python3`, then `python`, then `py -3`) and install into `taxman-2025/.venv` rather than the system Python. Then compare `taxman version` with the release `get_release_info` names: if they differ, reinstall that release before going on, so the person never runs an old engine.
3. Keep every file in a folder of its own, `taxman-2025/` (create it if needed).
4. Run the interview from `get_intake_guide`. Use only what the person says here and what their documents show.
5. Read the summary back, including every figure you read off a document, and wait for the person to confirm it. Then carry straight on in the same turn: `taxman check`, `taxman prepare` and the review (`get_form_skill` with `taxman-review`). Don't hand them commands to run.

What the person said: $ARGUMENTS
