# Provenance: form-8960, tax year 2025 (final)
Line structure (1-17), thresholds ($250,000 / $125,000 / $200,000), 3.8% rate, line 1 = Form 1040 line 2b, line 2 = line 3b, line 3 excluded plans, line 4a = Schedule 1 lines 3, 5 and 6, line 5a = Form 1040 line 7a + Schedule 1 line 4, tax-exempt interest and qualified plan distributions excluded, line 9b "any reasonable method", line 13 MAGI = AGI unless Reg. 1.1411-10(e)(1) applies, line 17 to Schedule 2 line 12: 2025 Form 8960 (irs.gov/pub/irs-pdf/f8960.pdf) and 2025 Instructions for Form 8960 (irs.gov/instructions/i8960).
Line 4b for a business you materially participate in (not trading): IRC §1411(c)(2) (passive activities and trading are the trade-or-business income that counts as NII).
Modeling choice: line 9b = income-tax share of the Schedule A SALT deduction actually taken × (line 8 ÷ AGI); 0 with the standard deduction or the sales tax election.
Checked: unit tests; nine benchmark households (evals/2025) match PolicyEngine-US on NIIT except itemizers, where the difference equals 3.8% × line 9b (PolicyEngine doesn't deduct it).

Updated 2026-12-05: line 9a takes the investment interest deducted on Schedule A (form-4952 line 8), per the 2025 Form 8960 line 9a. Test: 40,000 of investment income with 10,000 of interest deducted gives net investment income 30,000 and NIIT 1,140.

Updated 2026-12-05: line 7 takes the Form 8814 amount included in income (2025 Instructions for Form 8814, Net investment income tax; 2025 Instructions for Form 8960, line 7).
- **Line 13 with Form 2555 (2026-12-05):** 2025 Instructions for Form 8960, Line 13 and the Line 13 MAGI Worksheet (line 2(a) Form 2555 line 42; line 2(b) the line 44 deductions allocable to it); IRC 1411(d). Farm income on line 4a/4b follows the same Schedule C rule (2025 Instructions, line 4a).
