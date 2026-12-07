---
name: form-8863
description: Education credits (Form 8863, 2025) - American opportunity credit (up to $2,500 per student for the first 4 years of college, 40% refundable) and lifetime learning credit (20% of up to $10,000 per return, nonrefundable), phased out between $80,000-$90,000 MAGI ($160,000-$180,000 joint). Use when the filer, spouse or a claimed dependent paid college or other postsecondary tuition.
license: Apache-2.0
metadata:
  display_name: "Form 8863"
---
# Form 8863: education credits

Beta. Not tax advice. See DISCLAIMER.md in the Taxman repo (github.com/agentman-ai/taxman).

All arithmetic is in `calc/form_8863.py`.

1. For each student (you, your spouse, or a dependent you claim), the skill computes adjusted qualified expenses: tuition and required fees, less tax-free scholarships, grants and employer assistance, less refunds. Course materials count for the American opportunity credit wherever they were bought, and for the lifetime learning credit only if the school required payment to it. Expenses paid with loans count.
2. **American opportunity credit (Part III lines 23-30).** A student qualifies only if all of these hold:
   - Not claimed for this student in 4 earlier years.
   - At least half-time in a degree or credential program.
   - Hasn't finished the first 4 years of college.
   - No felony drug conviction.
   - Has a TIN.
   - The school's EIN is on the form.

   The credit is 100% of the first $2,000 plus 25% of the next $2,000, for at most $2,500 per student.
3. **Lifetime learning credit (Part III line 31, Part II).** Any student who doesn't take the American opportunity credit gets 20% of up to $10,000 of expenses, counted per return, for at most $2,000. One student can't use both credits.
4. **Phase-out (lines 2-6 and 13-17).** The credit is multiplied by (upper limit − MAGI) / range, rounded to 3 decimals. The upper limit is $90,000 ($180,000 joint) and the range is $10,000 ($20,000 joint).
5. **Refundable part (line 8).** 40% of the American opportunity credit is refundable and goes to Form 1040 line 29. You get none of it (line 7 box checked) if all of these hold:
   - You were under 24 at the end of 2025.
   - You were under 18, or 18 with earned income below half your support, or 19-23 and a full-time student with earned income below half your support.
   - A parent was alive at the end of 2025.
   - You aren't filing jointly.

   If any of these answers is missing, the skill asks for it and keeps the refundable part on hold until you answer.
6. **Nonrefundable part (line 19, Credit Limit Worksheet).** The rest of the American opportunity credit plus the lifetime learning credit, limited to Form 1040 line 18 minus Schedule 3 lines 1, 2, 6d and 6l. This goes to Schedule 3 line 3.

After an earlier AOTC denial, form-8862 runs first; a student it blocks (ban, or line 19a/19b) gets the lifetime learning credit instead, if eligible.

No credit if married filing separately or if you can be claimed as someone's dependent; in that case, only the person who claims you can take the credit.

## Asks the person
For each student:
- Each school's name and EIN, and whether a 2025 Form 1098-T arrived.
- Tuition and fees paid in 2025, and course materials.
- Scholarships, grants and refunds.
- Enrollment status, years of college finished, and how many earlier years the American opportunity credit was claimed.
- Any drug felony.

For a filer under 24, also asks about a living parent, full-time study, and whether earned income was below half of support.

## Refers out (not built)
- Nonresident aliens.
- MAGI with foreign or Puerto Rico income exclusions.
- Coordinating the credit with 529 and Coverdell distributions, including electing to treat scholarships as income.
- Recapture after a later refund.
