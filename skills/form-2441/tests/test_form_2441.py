import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_2441 as f
class T(unittest.TestCase):
    def test_two_kids(self):
        r = f.run({"filing_status": "mfj", "qualifying_persons": 2, "expenses_paid": 9000, "earned_income_taxpayer": 60000, "earned_income_spouse": 40000,
                   "agi": 100000, "tax_line_18": 8000, "providers": [{"name": "Daycare", "tin": "12-3456789"}]}, 2025)
        self.assertEqual((r["lines"]["6"], r["lines"]["8"], r["gives_lines"]["schedule_3.child_care_credit"]), (6000, "0.20", 1200))
    def test_low_income_rate_and_limit(self):
        r = f.run({"filing_status": "hoh", "qualifying_persons": 1, "expenses_paid": 4000, "earned_income_taxpayer": 16000, "agi": 16000, "tax_line_18": 300}, 2025)
        self.assertEqual((r["lines"]["8"], r["lines"]["9a"], r["gives_lines"]["schedule_3.child_care_credit"]), ("0.34", 1020, 300))
        self.assertEqual(f.decimal_for(15000, f.load_rules(2025)), f.decimal_for(1, f.load_rules(2025)))
        self.assertEqual(str(f.decimal_for(43001, f.load_rules(2025))), "0.20")
    def test_spouse_earned_income_limit(self):
        r = f.run({"filing_status": "mfj", "qualifying_persons": 1, "expenses_paid": 3000, "earned_income_taxpayer": 80000, "earned_income_spouse": 1000, "agi": 81000, "tax_line_18": 5000}, 2025)
        self.assertEqual(r["lines"]["6"], 1000)
        r = f.run({"filing_status": "mfj", "qualifying_persons": 1, "expenses_paid": 3000, "earned_income_taxpayer": 80000, "earned_income_spouse": 0, "spouse_student_or_disabled_months": 9, "agi": 80000, "tax_line_18": 5000}, 2025)
        self.assertEqual(r["lines"]["6"], 2250)
    def test_benefits(self):
        r = f.run({"filing_status": "mfj", "qualifying_persons": 2, "expenses_paid": 8000, "dependent_care_benefits": 5000, "earned_income_taxpayer": 90000, "earned_income_spouse": 50000, "agi": 140000, "tax_line_18": 15000}, 2025)
        self.assertEqual((r["lines"]["3"], r["gives_lines"]["form_1040.dependent_care_benefits"], r["gives_lines"]["schedule_3.child_care_credit"]), (1000, 0, 200))
    def test_mfs_and_provider(self):
        self.assertEqual(f.run({"filing_status": "mfs", "qualifying_persons": 1, "expenses_paid": 3000}, 2025)["gives_lines"]["schedule_3.child_care_credit"], 0)
        self.assertFalse(f.run({"filing_status": "single", "qualifying_persons": 1, "expenses_paid": 1, "providers": [{"name": "Sitter"}]}, 2025)["ready"])
class TPub503(unittest.TestCase):
    """Worked examples in Pub. 503 (2025): which expenses count toward the credit."""
    def line(self, **kw):
        base = {"filing_status": "mfj", "qualifying_persons": 1, "providers": [{"name": "Care", "tin": "00-0000000"}], "agi": 60000, "tax_line_18": 10000}
        return f.run({**base, **kw}, 2025)["lines"]
    def test_jim_and_sharon_deemed_income(self):
        # Jim earns 29,000; Sharon, a student, is treated as earning 250 a month for 11 months (2,750); 3,300 of expenses -> 2,750 count
        L = self.line(expenses_paid=3300, earned_income_taxpayer=29000, earned_income_spouse=0, spouse_student_or_disabled_months=11, agi=29000)
        self.assertEqual(L["6"], 2750)
    def test_remarried_lower_earner(self):
        # 18,000 and 2,000 of earned income, 3,000 for a 5-year-old -> 2,000 count
        self.assertEqual(self.line(expenses_paid=3000, earned_income_taxpayer=18000, earned_income_spouse=2000)["6"], 2000)
    def test_george_benefits_reduce_limit(self):
        # widower, 24,000; he paid 2,900 for a 4-year-old and his employer paid the provider 1,000 more (excluded).
        # Limit 3,000 - 1,000 = 2,000: "only $2,000 of the $2,900". expenses_paid includes benefit-paid care (3,900), as Form 2441 line 2 does
        self.assertEqual(self.line(filing_status="hoh", expenses_paid=3900, earned_income_taxpayer=24000, dependent_care_benefits=1000, agi=24000)["6"], 2000)
    def test_randall_benefits_reduce_limit(self):
        # two children, 6,000 of expenses, 5,000 excluded -> 1,000
        self.assertEqual(self.line(qualifying_persons=2, expenses_paid=6000, earned_income_taxpayer=40000, earned_income_spouse=30000, dependent_care_benefits=5000)["6"], 1000)

if __name__ == "__main__": unittest.main()
