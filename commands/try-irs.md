---
description: Run one of the IRS's own e-file test returns (scenario 8, 12 or 13) and compare every line
argument-hint: "[8|12|13]"
---
Run `PYTHONPATH="${CLAUDE_PLUGIN_ROOT}/skills/taxman/engine" python3 -m agentman_taxman try-irs $ARGUMENTS --out taxman-irs-test` (scenario 12 if none was given; install `pypdf pikepdf` first if needed).

These are fictitious taxpayers from the IRS Assurance Testing System. Show a table of each Form 1040 line: Taxman's value, the IRS test return's value and the status. For lines marked "documented IRS draft error", give the reason from `why_they_differ` in plain words. Say how many lines match and how many differ on purpose, and point to the filled packet. If anything is "UNEXPLAINED", say so plainly: that is a bug to report on GitHub.
