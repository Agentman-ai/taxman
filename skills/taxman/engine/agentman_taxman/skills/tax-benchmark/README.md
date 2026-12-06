---
name: "tax-benchmark"
description: "Benchmark harness for the Agentman free tax skills: runs the built schedule skills in pipeline order on IRS MeF ATS test returns and made-up households, scores the main return line by line (exact, off by rounding, wrong, missing, extra), and cross-checks adjusted gross income, deductions, taxable income and tax against PolicyEngine-US. Holds the fixtures, the scorer and the published scorecard. Use before every release of any tax skill, after any rule or constant change, when adding a schedule skill, and when someone asks how accurate the tax skills are. Beta."
version: "0.1.0"
category: "tax-knowledge"
tags: ["tax", "benchmark", "regression", "irs-ats", "policyengine", "tax-year-2025", "beta"]
author_name: "Agentman"
author_url: "https://agentman.ai"
license: "Apache-2.0"
related-skills: ["taxman", "form-1040", "filing-status-dependents", "schedule-a", "tax-computation"]
---

# Tax benchmark

Checks that the tax skills produce the right numbers, and publishes how far that check goes. A release ships only when every in-scope line passes and every cross-check difference is explained.

## Layout

```
tax-benchmark/
  harness/pipeline.py                    Runs the built skills in the order the core skill will use
  harness/score.py                       Line-by-line scoring
  harness/run_ats.py                     Scores every IRS test return fixture
  harness/cross_check_policyengine.py    Same households through PolicyEngine-US
  fixtures/ats-2025/                     IRS test returns transcribed: facts, handed-over lines, expected lines
  fixtures/households-2025/              Made-up households
  results/                               Latest scores and the scorecard
```

The harness expects the schedule skills as sibling folders (`form-1040/`, `filing-status-dependents/`, `schedule-a/`, `tax-computation/`), as in the repository.

## Running it

```bash
python3 harness/run_ats.py                       # IRS test returns
pip install policyengine-us                      # once
python3 harness/cross_check_policyengine.py      # independent model
```

## Fixtures

Each fixture holds:
- `facts`: what the taxpayer's documents and answers say.
- `handed_over`: lines that would come from schedule skills not built yet, copied from the scenario's own forms. Each one is listed in the run output, so a pass never hides what was not computed. Remove an entry when its skill exists.
- `expected_form_1040` and `in_scope_lines`: the answer key and the lines being scored.
- `source`: document, URL, posting date, how it was read, and the second reader (still empty: every fixture needs one before release).

## Scoring

`exact`; `off_by_rounding` (no more than $1 and the expected value carries cents); `wrong`; `missing`; `extra`. A fixture passes only when every scored line is exact or off by rounding.

PolicyEngine differences must each be explained. The known explanation so far: the IRS requires the banded tax table under $100,000 and PolicyEngine uses exact rates, so tax differs by up to a few dollars.

## Limits of the IRS test returns

Most IRS test scenarios supply the source documents but leave the main return blank. The IRS checks a developer's answer only when the return is submitted through its test system, which requires being an authorized e-file provider. So for most scenarios, an answer key has to come from elsewhere: a second preparation (for example the same fictitious inputs entered in commercial software), PolicyEngine for the totals it models, or worked examples from the instructions.

## Current results

See `results/scorecard-2025.md`.
