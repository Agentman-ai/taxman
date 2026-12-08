# Installing Taxman

The agent must be able to run Python 3.10+ (Claude, Claude Code, or any agent with a code sandbox).

## Claude Code
```
/plugin marketplace add agentman-ai/taxman
/plugin install taxman
```
Then ask: "Help me do my 2025 taxes."

## Claude (web or desktop)
- **Connector:** Settings → Connectors → Add custom connector → `https://taxman.agentman.ai/mcp`.
- **Or upload:** download `taxman.zip` from the latest release and upload it under Customize → Skills. `taxman.zip` is self-contained; the other zips are the individual form skills, useful for reading and explaining.

## Agentman
Open [the Taxman plugin](https://agentman.ai/agentskills/plugin/agentman-taxman) to attach it to an agent or use it through the Agentman skills connector.

## Other agents
`npx skills add agentman-ai/taxman`, or clone the repo and copy `skills/*` into the agent's skills folder.

## Engine only
```
pip install "git+https://github.com/agentman-ai/taxman@2025.1.4"
taxman verify
taxman prepare facts.json --out out
taxman review facts.json --out out
```
