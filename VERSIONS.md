# Versions

One release line per tax year. `YYYY.minor.patch`, where `YYYY` is the tax year the release prepares.

| Release | Tax year | Date | Notes |
|---|---|---|---|
| 2025.1.2 | 2025 | December 2026 | The disclaimer ships inside the `taxman` skill (`skills/taxman/DISCLAIMER.md`, kept identical to the root file by CI), so connectors that serve only the skills can show it. Release CI checks the tag matches the package version. |
| 2025.1.1 | 2025 | December 2026 | Import and packet fixes: each skill imported once; tax manifests renamed contract.json; display names for all 71 skills; Schedule B only when required; Schedule 8812 stops at line 16a; `taxman check` asks for the digital asset answer and dependent names. |
| 2025.1.0 | 2025 | December 2026 | First public release. 71 skills, 59 IRS PDFs, 133 benchmark returns. |

## Rules
- A release covers one tax year. The 2025 line lives on the `2025` branch and takes only fixes after release.
- Every release must pass, before tagging: `scripts/validate-skills.sh`, all unit tests, and `taxman verify` (0 differ).
- Agentman imports tagged releases only, never `main`.
