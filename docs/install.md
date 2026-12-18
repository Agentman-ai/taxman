# Installing Taxman

The agent must be able to run Python 3.10+ (Claude, Claude Code, or any agent with a code sandbox).

## Claude Code
```
/plugin marketplace add Agentman-ai/taxman-plugin
/plugin install taxman
```
The plugin lives in its own repository, [Agentman-ai/taxman-plugin](https://github.com/Agentman-ai/taxman-plugin), and holds only the Taxman connector and these slash commands: the connector serves the current instructions and names the engine release to install, so the plugin never goes out of date.

| Command | What it does |
|---|---|
| `/taxman:start` | Disclaimer, engine check, then the interview that writes `facts.json` |
| `/taxman:check` | Flags fact keys the engine would ignore and answers it still needs |
| `/taxman:prepare` | Computes the return and fills the IRS PDFs |
| `/taxman:review` | Checks the prepared return before filing: what to fix, ask and write in |
| `/taxman:try-irs` | Runs IRS e-file test scenario 8, 12 or 13 and compares every Form 1040 line |
Then ask: "Help me do my 2025 taxes" or "Estimate my 2026 taxes."

## Claude (web or desktop)
- **Plugin:** open **Customize** in the left sidebar (or claude.ai/customize) → **Plugins** → **Add** → **Add marketplace** → **Add from a repository** → `Agentman-ai/taxman-plugin`. Then on **Discover**, select **Taxman** and click **Add**. Type `/` in a chat to start. The plugin brings the connector with it; Claude asks you before installing the engine.
- **Connector:** Settings → Connectors → Add custom connector → `https://taxman.agentman.ai/mcp`.
- **Or upload:** download `taxman.zip` from the latest release and upload it under Customize → Skills. `taxman.zip` is self-contained; the other zips are the individual form skills, useful for reading and explaining.

## Agentman
Open [the Taxman plugin](https://agentman.ai/agentskills/plugin/agentman-taxman) to attach it to an agent or use it through the Agentman skills connector.

## Other agents
`npx skills add agentman-ai/taxman`, or clone the repo and copy `skills/*` into the agent's skills folder.

## Engine only
```
pip install "git+https://github.com/agentman-ai/taxman@2026.0.20"
taxman verify
taxman prepare facts.json --out out
taxman review facts.json --out out
```
Each GitHub release also carries the engine as a wheel (`agentman_taxman-<release>-py3-none-any.whl`), with its SHA-256 in the release's `SHA256SUMS`. To install exactly the file that was released, pin it: `pip install "https://github.com/agentman-ai/taxman/releases/download/<release>/agentman_taxman-<release>-py3-none-any.whl#sha256=<hash>"`. This is the command the Taxman connector gives.
