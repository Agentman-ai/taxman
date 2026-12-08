# Versions

One release line per tax year. `YYYY.minor.patch`, where `YYYY` is the tax year the release prepares.

| Release | Tax year | Date | Notes |
|---|---|---|---|
| 2025.1.6 | 2025 | December 2026 | From the second round of live tests (claude.ai plugin, Claude Code). After the interview is confirmed, Claude carries on to check, prepare and review. Form 2210 goes in the packet only when it must be filed; otherwise a filled copy is saved for the person's records. Review: questions are `ask` (marked `changes_tax`, with what the return `assumed`) and `fix` is only for errors; the same question from several forms is asked once; answers are checked against each other; placeholder text counts as a guess; no internal labels in the checklist. Other tax years: no hand-prepared returns. "Why" answers cite the IRS source. `try-irs` names every line, shows Taxman's totals and writes each scenario to its own folder. Python is found as `python3`, `python` or `py -3`; tax files go in their own folder. No figure changed: `taxman verify` 0 differ. |
| 2025.1.5 | 2025 | December 2026 | Claude Code plugin slash commands (`/taxman:start`, `check`, `prepare`, `review`, `try-irs`) and `taxman try-irs`, which runs IRS e-file test scenario 8, 12 or 13 line by line. From the first live tests: the disclaimer comes first even when code can't run, and its links are absolute; Claude asks before installing the engine; facts come only from the conversation, never from memory; a chat that can't run code gets setup guidance instead of a referral elsewhere; `check` runs before every `prepare`; the review explains an estimated-tax penalty that applies. No figure changed: `taxman verify` 0 differ. |
| 2025.1.4 | 2025 | December 2026 | New `taxman-review` skill and `taxman review` command: checks a prepared return before filing (form boxes still unanswered, figures traced back to the documents, the filled Form 1040 read back from the PDF, estimated-tax penalty question, filing deadline). `prepare` lists `form_gaps`. Schedule C no longer assumes the cash method or prints placeholder text in Part V; lines A, F, I, J and Part V and the Form 1040 "main home in the U.S." box fill from the person's answers. No figure changed: `taxman verify` still 0 differ. 72 skills. |
| 2025.1.3 | 2025 | December 2026 | Not a release. The tag was pushed by mistake on the 2025.1.2 commit; release CI rejected it (tag and package version differ), so no build exists. Use 2025.1.4. Tags are never moved. |
| 2025.1.2 | 2025 | December 2026 | The disclaimer ships inside the `taxman` skill (`skills/taxman/DISCLAIMER.md`, kept identical to the root file by CI), so connectors that serve only the skills can show it. Release CI checks the tag matches the package version. |
| 2025.1.1 | 2025 | December 2026 | Import and packet fixes: each skill imported once; tax manifests renamed contract.json; display names for all 71 skills; Schedule B only when required; Schedule 8812 stops at line 16a; `taxman check` asks for the digital asset answer and dependent names. |
| 2025.1.0 | 2025 | December 2026 | First public release. 71 skills, 59 IRS PDFs, 133 benchmark returns. |

## Rules
- A release covers one tax year. The 2025 line lives on the `2025` branch and takes only fixes after release.
- Every release must pass, before tagging: `scripts/validate-skills.sh`, all unit tests, and `taxman verify` (0 differ).
- Agentman imports tagged releases only, never `main`.
