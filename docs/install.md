# Installing Taxman

The agent must be able to run Python 3.10+ (Claude, Claude Code, or any agent with a code sandbox).

## Claude Code
```
/plugin marketplace add agentman-ai/taxman
/plugin install taxman
```
The plugin adds slash commands:

| Command | What it does |
|---|---|
| `/taxman:start` | Disclaimer, engine check, then the interview that writes `facts.json` |
| `/taxman:check` | Flags fact keys the engine would ignore and answers it still needs |
| `/taxman:prepare` | Computes the return and fills the IRS PDFs |
| `/taxman:review` | Checks the prepared return before filing: what to fix, ask and write in |
| `/taxman:try-irs` | Runs IRS e-file test scenario 8, 12 or 13 and compares every Form 1040 line |
Then ask: "Help me do my 2025 taxes."

## Claude (web or desktop)
- **Plugin (recommended):** open **Customize** in the left sidebar (or claude.ai/customize) → **Plugins** → **Add** → **Add marketplace** → **Add from a repository** → `Agentman-ai/taxman`. Then on **Discover**, select **Taxman** and click **Add**. Type `/` in a chat to start. The engine comes with the plugin, so nothing is installed from GitHub during your return.
- **Connector:** Settings → Connectors → Add custom connector → `https://taxman.agentman.ai/mcp`.
- **Or upload:** download `taxman.zip` from the latest release and upload it under Customize → Skills. `taxman.zip` is self-contained; the other zips are the individual form skills, useful for reading and explaining.

## Agentman
Open [the Taxman plugin](https://agentman.ai/agentskills/plugin/agentman-taxman) to attach it to an agent or use it through the Agentman skills connector.

## Other agents
`npx skills add agentman-ai/taxman`, or clone the repo and copy `skills/*` into the agent's skills folder.

## Engine only
```
pip install "git+https://github.com/agentman-ai/taxman@2025.1.6"
taxman verify
taxman prepare facts.json --out out
taxman review facts.json --out out
```
