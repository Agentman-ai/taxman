import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_3 as s
class T(unittest.TestCase):
    def test_sum(self):
        r = s.run({"child_care_credit": 600}, 2025); self.assertEqual(r["lines"]["8"], 600)
        self.assertFalse(s.run({"other_lines": {"6b": 500}}, 2025)["ready"])
        r = s.run({"child_care_credit": 600, "education_credits": 1500}, 2025)
        self.assertEqual((r["lines"]["3"], r["lines"]["8"], r["gives_lines"]["form_1040.schedule_3_credits"]), (1500, 2100, 2100))
class T2(unittest.TestCase):
    def test_lines_1_and_4(self):
        r = s.run({"foreign_tax_credit": 120, "child_care_credit": 600, "education_credits": 1500, "retirement_savings_credit": 200}, 2025)
        self.assertEqual((r["lines"]["1"], r["lines"]["4"], r["lines"]["8"]), (120, 200, 2420))
class T3(unittest.TestCase):
    def test_energy_lines(self):
        r = s.run({"retirement_savings_credit": 200, "residential_clean_energy_credit": 2800, "energy_efficient_home_improvement_credit": 600}, 2025)
        self.assertEqual((r["lines"]["5a"], r["lines"]["5b"], r["lines"]["8"]), (2800, 600, 3600))
class T4(unittest.TestCase):
    def test_part_ii(self):
        w = {"taxpayer": [{"employer": "A", "social_security_withheld": 7440}, {"employer": "B", "social_security_withheld": 5580}],
             "spouse": [{"employer": "C", "social_security_withheld": 6000}]}
        r = s.run({"net_premium_tax_credit": 560, "extension_payment": 2000, "withholding_by_employer": w}, 2025)
        # taxpayer 13,020 - 10,918.20 = 2,101.80 -> 2,102; spouse one employer -> 0
        self.assertEqual((r["lines"]["9"], r["lines"]["10"], r["lines"]["11"], r["lines"]["15"], r["gives_lines"]["form_1040.schedule_3_payments"]), (560, 2000, 2102, 4662, 4662))
    def test_single_employer_overwithheld(self):
        w = {"taxpayer": [{"social_security_withheld": 11500}, {"social_security_withheld": 3000}]}
        # first employer counts as 10,918.20 only: 13,918.20 - 10,918.20 = 3,000
        self.assertEqual(s.run({"withholding_by_employer": w}, 2025)["lines"]["11"], 3000)
        self.assertEqual(s.run({"withholding_by_employer": {"taxpayer": [{"social_security_withheld": 11500}]}}, 2025)["lines"]["11"], 0)
    def test_rrta_mix_refers_out(self):
        w = {"taxpayer": [{"social_security_withheld": 7000}, {"rrta_tier1_withheld": 5000}]}
        self.assertFalse(s.run({"withholding_by_employer": w}, 2025)["ready"])
    def test_lines_6c_6d(self):
        r = s.run({"child_care_credit": 100, "adoption_credit": 3800, "elderly_disabled_credit": 25}, 2025)
        self.assertEqual((r["lines"]["6c"], r["lines"]["6d"], r["lines"]["7"], r["lines"]["8"]), (3800, 25, 3825, 3925))
    def test_line_6j(self):
        r = s.run({"elderly_disabled_credit": 25, "alternative_fuel_refueling_credit": 300}, 2025)
        self.assertEqual((r["lines"]["6j"], r["lines"]["7"], r["lines"]["8"]), (300, 325, 325))
    def test_line_6a(self):
        r = s.run({"general_business_credit": 2000, "clean_vehicle_credit": 4500}, 2025)
        self.assertEqual((r["lines"]["6a"], r["lines"]["7"], r["lines"]["8"]), (2000, 6500, 6500))
if __name__ == "__main__": unittest.main()
