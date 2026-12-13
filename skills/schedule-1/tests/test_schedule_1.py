import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_1 as s
class T(unittest.TestCase):
    def test_ats12(self):
        r = s.run({"business_income": [24328], "deductible_se_tax": [1719], "self_employed_health_insurance": [1000]}, 2025)
        self.assertEqual((r["lines"]["10"], r["lines"]["26"]), (24328, 2719))
    def test_loss_and_other(self):
        r = s.run({"business_income": [5000, -7000], "unemployment": 3000, "early_withdrawal_penalty": 40}, 2025)
        self.assertEqual((r["lines"]["3"], r["lines"]["10"], r["lines"]["26"]), (-2000, 1000, 40))
        self.assertFalse(s.run({"other_lines": {"21": 2500}}, 2025)["ready"])
    def test_ira_deduction(self):
        r = s.run({"ira_deduction": 3500, "early_withdrawal_penalty": 40}, 2025)
        self.assertEqual((r["lines"]["20"], r["lines"]["26"]), (3500, 3540))
    def test_hsa_educator_student_loan(self):
        r = s.run({"hsa_deduction": [4300, 1000], "hsa_taxable": [2000], "educator_expenses": 300, "student_loan_interest": 1667, "business_income": [100]}, 2025)
        self.assertEqual((r["lines"]["8f"], r["lines"]["9"], r["lines"]["10"], r["lines"]["13"], r["lines"]["26"]), (2000, 2000, 2100, 5300, 7267))
    def test_schedule_e_line_5(self):
        r = s.run({"schedule_e": -15000, "business_income": [20000]}, 2025)
        self.assertEqual((r["lines"]["5"], r["lines"]["10"]), (-15000, 5000))
    def test_form_4797_line_4(self):
        r = s.run({"form_4797": -36600, "schedule_e": 1000}, 2025)
        self.assertEqual((r["lines"]["4"], r["lines"]["10"]), (-36600, -35600))
    def test_line_8r_scholarships(self):
        # Pub. 970: the taxable part of a scholarship not on a W-2 goes on line 8r and into line 9
        r = s.run({"other_lines": {"8r": 4000}}, 2025)
        self.assertEqual((r["lines"]["8r"], r["lines"]["9"], r["lines"]["10"], r["ready"]), (4000, 4000, 4000, True))
        self.assertFalse(s.run({"other_lines": {"8h": 500}}, 2025)["ready"])   # still not built
        r = s.run({"other_lines": {"8b": 500}, "gambling_winnings": 1000}, 2025)   # line 8b gambling winnings
        self.assertEqual((r["lines"]["8b"], r["lines"]["9"], r["lines"]["10"], r["ready"]), (1500, 1500, 1500, True))

    def test_farm_and_foreign_exclusion(self):
        # Form 2555 line 45 goes on line 8d in parentheses and reduces line 9; line 50 on line 24j, through line 25 to line 26
        r = s.run({"farm_income": [12000], "foreign_earned_income_exclusion": [130000], "housing_deduction": [4000], "scholarship_grants": 1000}, 2025)
        L = r["lines"]
        self.assertEqual((L["6"], L["8d"], L["9"], L["10"], L["24j"], L["25"], L["26"]), (12000, 130000, -129000, -117000, 4000, 4000, 4000))

if __name__ == "__main__": unittest.main()
