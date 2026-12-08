---
description: Run one of the IRS's own e-file test returns (scenario 8, 12 or 13) and compare every line
argument-hint: "[8|12|13]"
---
Find Python 3.10+ first (`python3`, then `python`, then `py -3` on Windows) and use it below as `python`; if none, say Taxman needs Python 3.10 or later (python.org/downloads). Run the engine as `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python -m agentman_taxman <command>`, installing `pypdf pikepdf` with `python -m pip` if needed.

Run `try-irs $ARGUMENTS --out taxman-irs-test/scenario-NN` (scenario 12 if none was given; NN is the two-digit scenario number, so each run gets its own folder).

These are fictitious taxpayers from the IRS Assurance Testing System. Show a table of every Form 1040 line with its `name`: Taxman's value, the IRS test return's value and the status. For lines marked "documented IRS draft error", give the reason from `why_they_differ` in plain words. Then show `taxman_totals` (AGI, taxable income, total tax, payments, and the refund or amount owed), even for lines the IRS answer key doesn't print. Say how many lines match and how many differ on purpose, and point to the filled packet. If anything is "UNEXPLAINED", say so plainly: that is a bug to report on GitHub.
