# Notes for coding agents working in this repo

- The form skills in `skills/<form>/` are the source of truth. `skills/taxman/engine/agentman_taxman/skills/` is a generated copy: never edit it; run `python scripts/build_engine.py`.
- `skills/taxman/intake.md` must match `skills/taxman-intake/SKILL.md`, and `skills/taxman/review.md` must match `skills/taxman-review/SKILL.md` (validate-skills.sh checks).
- Never type a tax amount into code; it goes in `rules/2025/` with its source.
- Run the checks in CONTRIBUTING.md before proposing a change. A snapshot change without a cited reason isn't acceptable.
- Don't add real taxpayer data anywhere.
