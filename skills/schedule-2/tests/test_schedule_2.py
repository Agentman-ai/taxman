import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_2 as s
class T(unittest.TestCase):
    def test_ats12(self):
        r = s.run({"self_employment_tax": [3438]}, 2025)
        self.assertEqual((r["lines"]["3"], r["lines"]["21"]), (0, 3438)); self.assertEqual(r["open_items"][0]["gap_id"], "amt_screen")
    def test_amt(self):
        r = s.run({"self_employment_tax": [], "alternative_minimum_tax": 26015, "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["2"], r["lines"]["3"], r["lines"]["21"], r["open_items"]), (26015, 26015, 0, []))
    def test_refer(self):
        self.assertFalse(s.run({"other_lines": {"5": 500}}, 2025)["ready"])
    def test_excess_aptc(self):
        r = s.run({"excess_aptc_repayment": 2796, "alternative_minimum_tax": 100, "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["1a"], r["lines"]["1z"], r["lines"]["3"], r["gives_lines"]["form_1040.schedule_2_tax"]), (2796, 2796, 2896, 2896))
    def test_8959_8960(self):
        r = s.run({"self_employment_tax": [1000], "additional_medicare_tax": 900, "net_investment_income_tax": 2280, "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["11"], r["lines"]["12"], r["lines"]["21"], r["gives_lines"]["form_1040.other_taxes"]), (900, 2280, 4180, 4180))
    def test_line_8(self):
        r = s.run({"additional_tax_on_iras": [2000, 224], "form_5329_not_required": False, "self_employment_tax": [1000], "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["8"], r["lines"]["8_no_form_5329"], r["lines"]["21"]), (2224, False, 3224))
        self.assertTrue(s.run({"additional_tax_on_iras": [2000], "form_5329_not_required": True, "amt_screened": True}, 2025)["lines"]["8_no_form_5329"])
    def test_line_17c(self):
        r = s.run({"hsa_additional_tax": [400], "self_employment_tax": [100], "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["17c"], r["lines"]["18"], r["lines"]["21"]), (400, 400, 500))
    def test_line_9_household(self):
        r = s.run({"household_employment_taxes": 9162, "self_employment_tax": [100], "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["9"], r["lines"]["21"]), (9162, 9262))
    def test_lines_5_to_7(self):
        r = s.run({"unreported_tips_tax": [295], "uncollected_wage_tax": [2295], "amt_screened": True}, 2025)
        self.assertEqual((r["lines"]["5"], r["lines"]["6"], r["lines"]["7"], r["lines"]["21"]), (295, 2295, 2590, 2590))
if __name__ == "__main__": unittest.main()
