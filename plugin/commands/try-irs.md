---
description: Run one of the IRS's own e-file test returns (scenario 8, 12 or 13) and compare every line
argument-hint: "[8|12|13]"
---
**Setup, every command:** use the Taxman connector bundled with this plugin. If the engine isn't installed in this session yet, call `start_tax_return` and follow its setup step: tell the person you'll install the open-source engine from the release it names and ask them to approve, then install it. On a personal computer, first find Python 3.10+ (`python3`, then `python`, then `py -3`) and install into `taxman-2025/.venv` rather than the system Python. Then compare `taxman version` with the release `get_release_info` names: if they differ, reinstall that release before going on, so the person never runs an old engine.

Run `taxman try-irs $ARGUMENTS --out taxman-irs-test/scenario-NN` (scenario 12 if none was given; NN is the two-digit scenario number, so each run gets its own folder).

These are fictitious taxpayers from the IRS Assurance Testing System. Show a table of every Form 1040 line with its `name`: Taxman's value, the IRS test return's value and the status. For lines marked "documented IRS draft error", give the reason from `why_they_differ` in plain words. Then show `taxman_totals` (AGI, taxable income, total tax, payments, and the refund or amount owed), even for lines the IRS answer key doesn't print. Say how many lines match and how many differ on purpose, and point to the filled packet. If anything is "UNEXPLAINED", say so plainly: that is a bug to report on GitHub.
