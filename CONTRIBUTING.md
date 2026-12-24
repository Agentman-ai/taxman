# Contributing

People will file real returns with this, with no preparer in between. Every change has to be traceable and checkable.

## Sources
Every rule and amount must cite an official source, in this order of authority:
1. The Internal Revenue Code and Treasury regulations.
2. The enacting law (P.L. 119-21 for the 2025 changes).
3. Revenue Procedures, Notices and final guidance.
4. The form, its instructions and worksheets for the tax year (drafts marked as drafts).
5. IRS publications.

Blogs, news, vendor help pages, forums and a model's memory are not sources. When no official source settles a rule, refer the case out; don't guess.

## Skill layout
```
skills/<form>/
  SKILL.md            plain-language guide: what the form is for, how each part works, what it doesn't do
  calc/<form>.py      the arithmetic; run(facts, tax_year); standard library only, no network
  rules/2025/         amounts, rates and line maps, each with its source
  questions.json      intake questions with the reason for each
  triggers.json       when the form applies
  tests/              hand-worked cases with the arithmetic in comments
  provenance.md       where each rule came from; open points
```
- **No amounts in code:** every dollar amount lives in `rules/<year>/`.
- **Whole dollars:** round half up wherever a figure is carried to the return, unless the rule says otherwise.
- **Refer out, never guess:** anything not handled goes in `out_of_scope` with a sentence a person can read.

## Before a pull request
```
python scripts/build_engine.py         # refresh the taxman engine copy
./scripts/validate-skills.sh
python -m pytest skills/*/tests evals/2025/harness evals/2025/integration
python evals/2025/harness/snapshot.py  # must print "0 changed", or explain each change
python evals/2025/harness/states.py    # the same for state returns
```
A change to any computed result needs the expected values updated (`snapshot.py --update`, `states.py --update`) and the reason in the PR, with its source.

## Privacy
No real taxpayer data, ever. Fixtures use the IRS's fictitious taxpayers or made-up households.
