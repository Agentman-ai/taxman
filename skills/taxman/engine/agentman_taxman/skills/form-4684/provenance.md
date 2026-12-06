# Provenance: form-4684, tax year 2025 (final)
| Rule | Source |
|---|---|
| Section A lines 1-18: $100 / $500 on line 11, line 15 netting and the smaller-of rule for qualified disaster losses to Schedule A line 16, line 16, line 17 10% of Form 1040 line 11b, line 18 to Schedule A line 15 | 2025 Form 4684, irs.gov/pub/irs-pdf/f4684.pdf |
| Federally declared disaster requirement and the casualty-gain exception; qualified disaster loss rules and date window; non-itemizers add the net qualified disaster loss to the standard deduction on Form 1040 line 12e | 2025 Instructions for Form 4684, irs.gov/instructions/i4684 |

Read through text extractions on 2026-12-05. Worksheet 1-1 (non-disaster losses against gains) wasn't read line by line; it is applied as its stated cap (non-disaster losses count up to the gains).

Checked: 6 unit tests worked by hand from the form's lines (for example a 50,000 drop in value, 20,000 of insurance, AGI 80,000: 29,900 − 8,000 = 21,900). Two pipeline households: `single-federal-disaster-casualty-itemizer` (39,900 − 9,000 = 30,900 on Schedule A line 15) and `single-qualified-disaster-standard-deduction` (12,500 added to the 15,750 standard deduction). PolicyEngine-US has the casualty deduction switched off from 2018 and doesn't add qualified disaster losses to the standard deduction, so those comparisons are marked not compared and checked by hand.
