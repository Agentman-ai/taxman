# Benchmark: tax year 2025

Checks that the tax skills produce the right numbers, and publishes how far that check goes. A release ships only when every in-scope line passes and every cross-check difference is explained.

## Layout

```
evals/2025/
  harness/pipeline.py                    Runs every form skill in order: the same pipeline the taxman engine uses
  harness/snapshot.py                    Reruns all 133 returns against the frozen results (*.expected.json, expected-2025-sha256.txt)
  harness/score.py                       Line-by-line scoring
  harness/run_ats.py                     Scores every IRS test return fixture
  harness/cross_check_policyengine.py    Same households through PolicyEngine-US
  fixtures/ats-2025/                     IRS test returns transcribed: facts, handed-over lines, expected lines
  fixtures/households-2025/              Made-up households
  integration/                           A hand-worked household through four skills
  results/                               Latest scores, the scorecard and the TurboTax comparison
```

The harness finds the form skills in `skills/` at the top of the repo. Inside the `taxman` engine the same harness runs from `skills/tax-benchmark/`, with the form skills as siblings.

## Running it

```bash
python3 harness/snapshot.py                      # all 133 returns against the frozen results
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
