# Provenance: form-1116, tax year 2025 (final), 2026 (draft)
Line structure (1a, 3a-3g, 6-7, 8-14, 15-24, Part IV 25-35): 2025 Form 1116 (irs.gov/pub/irs-prior/f1116--2025.pdf).
Line 3e gross income from all sources, line 3f ratio to four places, line 18 (1040 line 11b less line 14 plus Schedule 1-A line 37), line 20 (1040 line 16 plus Schedule 2 line 1z less Form 4972 tax), adjustment exception ($394,600 / $197,300 worksheet line 5; foreign qualified dividends and capital gain distributions under $20,000), $5,000 interest-allocation threshold, high-taxed passive income: 2025 Instructions for Form 1116 (irs.gov/instructions/i1116).
37% top individual rate for the high-tax kickout: IRC §1 as adjusted for 2025 (Rev. Proc. 2024-40).
Category definitions: Pub. 514.
Modeling choice: line 3e is the pipeline's IRC §61 gross income sum (stated in SKILL.md).
Checked by hand: evals/2025/harness/test_pipeline_1116.py in the Taxman repo; PolicyEngine applies no Form 1116 limit, so its FTC is not compared for these households.
Line 10 and Schedule B (Form 1116) lines 1-8 (oldest year first up to the excess limitation; 10th preceding year expires; current-year excess on line 6; carryback on line 7 only to an excess limitation year): 2025 Instructions for Form 1116, line 10; Instructions for Schedule B (Form 1116) (Rev. December 2022, irs.gov/pub/irs-pdf/i1116sb.pdf); IRC 904(c).
Line 12 reduction for taxes on income excluded on Form 2555 (numerator, denominator, non-segregable alternative) and excluded income in lines 3d and 3e but not 1a: 2025 Instructions for Form 1116, lines 1a, 3d, 3e and 12.
Foreign branch category (Part IV line 26) and certain income re-sourced by treaty (separate Form 1116 per treaty country, Part IV line 30, Form 8833; exception for the U.S. citizen-resident relief rule): 2025 Instructions for Form 1116, Categories of Income b and f.
Checked by hand: skills/form-1116/tests (Schedule B used and excess years, Form 2555 reduction, treaty and branch) and evals/2025/integration/test_form_1116_depth.py.
