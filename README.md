# Taxman by Agentman

**Free, open-source Agent Skills that prepare a 2025 U.S. federal tax return, and a draft 2026 estimate.** Taxman interviews you, computes Form 1040 with its schedules and supporting forms, and fills the official IRS PDFs, ready to print, sign and mail.

- **Tax years:** 2025, to file (benchmark results unchanged since `2025.1.9`; expat forms added in `2026.0.6`-`2026.0.15`, California in `2026.0.16`, New York in `2026.0.17`, New Jersey in `2026.0.19`, New York nonresidents and part-year residents in `2026.0.20`, Pennsylvania in `2026.0.21`, Illinois, Ohio and Georgia in `2026.0.22`, North Carolina, Virginia and the Ohio SD 100 in `2026.0.23`, Michigan in `2026.0.24`, Arizona and Indiana in `2026.0.26`, Maryland in `2026.0.27`), and 2026 as a **draft estimate** for planning (this release: `2026.0.27`, pre-release; see [evals/2026](evals/2026/README.md))
- **Benchmarked:** against IRS test returns, PolicyEngine-US and TurboTax 2025 ([results](evals/2025/results/scorecard-2025.md))
- **Private:** runs entirely inside your agent session; nothing you enter is sent to Agentman. The optional tax workbook saves your figures in your own Claude account, in a page only you can read, until you delete it
- **Status:** beta, and not tax advice ([DISCLAIMER](DISCLAIMER.md), [SCOPE](SCOPE.md))

<p align="center"><img src="docs/images/benchmark-2025.png" alt="Taxman benchmark, tax year 2025: 133 of 133 sample returns reproduce; 38 of 52 IRS e-file test lines match, the other 14 are documented IRS draft errors; AGI matches PolicyEngine-US within $1 on 126 of 127; 2 of 4 TurboTax returns match every line, the other 2 differ only on QBI; 6 of 6 Pub. 970 examples; 746 of 746 unit tests pass" width="900"></p>

## Install

### Recommended: add the Taxman connector

```
https://taxman.agentman.ai/mcp
```

- **Claude (web, desktop):** Settings → Connectors → Add custom connector, and paste the URL. Code execution must be on (Settings → Capabilities).
- **Claude Code:** `claude mcp add --transport http taxman https://taxman.agentman.ai/mcp`
- **Any MCP client:** add it as a remote (streamable HTTP) server.

The connector always serves the current release, so you get fixes without reinstalling. Your documents and answers stay in your own session (and, if you choose the tax workbook, your figures in a private page in your own Claude account); the connector serves the skills and never sees your return.

### Other ways to install

| Where | How |
|---|---|
| **Plugin** (Claude web, desktop, Claude Code) | Adds the connector plus `/taxman:start`, `check`, `prepare`, `review` and `try-irs`. From its own repository, [Agentman-ai/taxman-plugin](https://github.com/Agentman-ai/taxman-plugin). In Claude: Customize → Plugins → Add marketplace → `Agentman-ai/taxman-plugin`, then add **Taxman**. In Claude Code: `/plugin marketplace add Agentman-ai/taxman-plugin`, then `/plugin install taxman`. The plugin holds only the commands and the connector; the connector serves the current instructions, so it never goes out of date |
| **Claude, without the connector** | Download `taxman.zip` from [Releases](https://github.com/agentman-ai/taxman/releases) and upload it under Customize → Skills |
| **Agentman** | [agentman.ai/agentskills/plugin/agentman-taxman](https://agentman.ai/agentskills/plugin/agentman-taxman): attach to an agent, or use it through the Agentman skills connector |
| **Any agent that reads skills** | `npx skills add agentman-ai/taxman`, or clone this repo and copy `skills/*` into your agent's skills folder |
| **Engine only (Python)** | `pip install "git+https://github.com/agentman-ai/taxman@2026.0.27"` |

Taxman runs Python, so the agent must be able to run code: Claude with code execution on, Claude Code, or any agent with a code sandbox. A chat with no code execution (including incognito chats) can read the skills but can't prepare a return; turn on code execution, with network access to github.com, in a regular chat.

## Use it

Ask your agent: *"Help me do my 2025 taxes"* or *"Estimate my 2026 taxes."* The `taxman` skill takes it from there:

1. **Install and check the engine:** `taxman verify` reruns all 133 benchmark returns and 65 state returns and must report `0 differ` for both.
2. **Interview:** you share W-2s, 1099s and other documents; it asks only what they don't show.
3. **Compute:** every figure comes from the engine. The agent never does the tax math itself.
4. **Review:** before you get the packet, it checks the return: form boxes still unanswered, each total traced back to your documents, every Form 1040 line read back from the filled PDF, the estimated-tax penalty question and the filing deadline. It asks what's missing in one batch.
5. **Deliver:** you get a summary (AGI, tax, refund or amount owed), anything out of scope, and `return-packet.pdf`: the official IRS forms, filled, in attachment order.

```
taxman check facts.json               # flags fact keys the engine would ignore
taxman prepare facts.json --out out   # out/result.json and out/return-packet.pdf
taxman review facts.json --out out    # out/review.json: what to fix, ask and write in before filing
taxman try-irs 12                     # an IRS e-file test return, line by line against the IRS
taxman questions                      # every intake question, by form
taxman examples dividends             # how a fact is filled in
```

## What's covered

| Area | Skills |
|---|---|
| Start here | `taxman`, `taxman-intake`, `taxman-review` |
| Main return | `form-1040`, `filing-status-dependents`, `dependents`, `tax-computation`, `schedule-1`, `schedule-1a`, `schedule-2`, `schedule-3` |
| Wages and investments | `schedule-b`, `schedule-d` (with Form 8949), `form-6781`, `form-6252`, `form-4952`, `form-8814`, `form-8615` |
| Retirement and benefits | `retirement-distributions`, `ira-deduction`, `form-8606`, `form-5329`, `form-8915-f`, `social-security-benefits`, `form-8889` |
| Self-employment and business | `schedule-c`, `schedule-se`, `form-4562`, `form-8829`, `form-7206`, `self-employed-retirement`, `form-8995`, `form-8995-a`, `form-6198`, `form-4137`, `form-8919` |
| Rentals, farms, K-1s | `schedule-e`, `form-8582`, `form-8582-cr`, `form-4797`, `form-7203`, `schedule-f`, `form-4835`, `schedule-j` |
| Deductions | `schedule-a`, `form-8283`, `form-4684`, `education-adjustments` |
| Credits | `schedule-8812`, `earned-income-credit`, `form-8862`, `form-2441`, `form-8863`, `form-8880`, `form-5695`, `form-8936`, `form-8911`, `form-8835`, `form-3800`, `form-8839`, `schedule-r`, `foreign-tax-credit`, `form-1116`, `form-8962` |
| Other taxes | `form-6251` (AMT), `form-8959`, `form-8960`, `schedule-h`, `form-2210`, `form-2555` |
| Output | `irs-forms` (60 official IRS PDFs and field maps), `irs-pdf-output` |

Each form skill says what it does, cites its IRS sources in `provenance.md`, holds its 2025 amounts in `rules/2025/`, and ships hand-worked tests.

**State:** California Form 540, New York Form IT-201 (with New York City and Yonkers), New Jersey Form NJ-1040, Pennsylvania Form PA-40, Illinois Form IL-1040, Ohio Form IT 1040 (with the school district SD 100), Georgia Form 500, North Carolina Form D-400, Virginia Form 760, Michigan Form MI-1040 (with the homestead property tax credit), Arizona Form 140, Indiana Form IT-40 and Maryland Form 502 (both with the county tax) for full-year residents, and New York Form IT-203 for nonresidents and part-year residents (2025). **Not covered:** other state returns, part-year and nonresident returns for these states other than New York's, e-file, amended returns, other tax years, business entity returns. See [SCOPE.md](SCOPE.md).

## Accuracy

| Check | Result |
|---|---|
| IRS Assurance Testing System scenarios 8, 12, 13 | 38 of 52 lines equal the IRS test returns. The other 14 differ on purpose, each documented: a draft using pre-2025 law, and skipped QBI reductions that the 2025 instructions require |
| Benchmark returns | 133 made-up households, frozen by hash; `taxman verify` reruns them |
| State returns | 84 returns for made-up households across the 13 states, frozen by hash; `taxman verify` reruns them too |
| PolicyEngine-US | Compared on 130 of the 133 benchmark returns; differences and their reasons are in the scorecard |
| TurboTax 2025 Desktop | Four households compared line by line |
| Unit tests | 746, every one hand-worked from the rule it tests |

Everything is in [`evals/2025`](evals/2025): fixtures, expected results, the harness and the scorecard.

## Repository

```
skills/            93 skills: taxman (self-contained, with the engine; per-year pages in years/), taxman-intake, taxman-review, taxman-cross-check, 72 form and helper skills, state-returns (the state registry and shared code), ca-540 (California Form 540, with the FTB PDFs), ny-it201 (New York Form IT-201, with the DTF PDFs), nj-1040 (New Jersey Form NJ-1040, with the Division PDFs), ny-it203 (New York Form IT-203, with the DTF PDFs), pa-40 (Pennsylvania Form PA-40, with the Department of Revenue PDFs), il-1040 (Illinois Form IL-1040, with the Department of Revenue PDFs), oh-it1040 (Ohio Form IT 1040, with the Department of Taxation PDFs), ga-500 (Georgia Form 500, written into the Department of Revenue's printed form), nc-d400 (North Carolina Form D-400, with the Department of Revenue PDFs), va-760 (Virginia Form 760, with Virginia Tax's PDFs), mi-1040 (Michigan Form MI-1040, with the Department of Treasury PDFs), az-140 (Arizona Form 140, with the Department of Revenue PDFs), in-it40 (Indiana Form IT-40, with the Department of Revenue PDFs), md-502 (Maryland Form 502, with the Comptroller PDFs), irs-forms, irs-pdf-output
evals/2025/        benchmark: fixtures, frozen results and hashes, harness, scorecard
evals/2026/        2026 draft checks: IRS ATS 2026 scenarios, reference returns, law-change tests
scripts/           build_engine.py (copies the form skills into the taxman engine), validate-skills.sh
docs/              install and contributor guides
```

One release line serves every year: each `2026.0.y` release carries the final 2025 rules and the draft 2026 rules, and the `taxman` skill routes by year (`years/`). Published tags never move. Tax year 2026 becomes final in `2026.1.0`, once the IRS finalizes its forms.

## Contributing

Corrections must cite an official source: the Code, regulations, the IRS forms, instructions or publications. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache-2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). IRS forms are U.S. government works. AGENTMAN® is a registered trademark of Chain of Agents, Inc.; see [TRADEMARKS.md](TRADEMARKS.md).
