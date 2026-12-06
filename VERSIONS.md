# Versions

One release line per tax year. `YYYY.minor.patch`, where `YYYY` is the tax year the release prepares.

| Release | Tax year | Date | Notes |
|---|---|---|---|
| 2025.1.0 | 2025 | December 2026 | First public release. 71 skills, 59 IRS PDFs, 133 benchmark returns. |

## Rules
- A release covers one tax year. The 2025 line lives on the `2025` branch and takes only fixes after release.
- Every release must pass, before tagging: `scripts/validate-skills.sh`, all unit tests, and `taxman verify` (0 differ).
- Agentman imports tagged releases only, never `main`.
