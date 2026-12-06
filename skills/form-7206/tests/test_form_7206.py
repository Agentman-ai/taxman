import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_7206 as f
class T(unittest.TestCase):
    def test_ats12(self):
        r = f.run({"premiums": 1000, "months_employer_plan_available": 0, "net_profit": 24328, "all_net_profits": 24328, "deductible_se_tax": 1719}, 2025)
        L = r["lines"]
        self.assertEqual((L["3"], L["6"], L["7"], L["8"], L["13"], L["14"]), (1000, "1.00000", 1719, 22609, 22609, 1000))
    def test_limited_by_profit_and_ltc(self):
        r = f.run({"premiums": 9000, "months_employer_plan_available": 0, "long_term_care": [{"age": 55, "paid": 2500}, {"age": 35, "paid": 300}],
                   "net_profit": 6000, "all_net_profits": 8000, "deductible_se_tax": 600, "retirement_contributions": 500}, 2025)
        L = r["lines"]
        self.assertEqual(L["2"], 2100); self.assertEqual(L["6"], "0.75000"); self.assertEqual(L["7"], 450)
        self.assertEqual(L["14"], 6000 - 450 - 500)
    def test_asks_and_refers(self):
        self.assertFalse(f.run({"premiums": 1, "net_profit": 10}, 2025)["ready"])
        self.assertFalse(f.run({"premiums": 1, "net_profit": 10, "months_employer_plan_available": 0, "marketplace_premium_tax_credit": True}, 2025)["ready"])
    def test_optional_method_uses_schedule_se_line_4b(self):
        # nonfarm optional method: net profit 1,500 but Schedule SE line 4b 4,000; deductible SE tax 306 (all this business):
        # line 4 = line 5 = 4,000, line 7 306, line 8 3,694; premiums 5,000 limited to 3,694
        r = f.run({"premiums": 5000, "months_employer_plan_available": 0, "net_profit": 1500, "all_net_profits": 1500,
                   "schedule_se_line_4b": 4000, "deductible_se_tax": 306}, 2025)
        L = r["lines"]
        self.assertEqual((L["4"], L["5"], L["6"], L["7"], L["8"], L["14"]), (4000, 4000, "1.00000", 306, 3694, 3694))
        self.assertTrue(r["ready"])
        # farm optional method on a farm loss: line 4 is still line 4b
        self.assertEqual(f.run({"premiums": 2000, "months_employer_plan_available": 0, "net_profit": -2000,
                                "schedule_se_line_4b": 6000, "deductible_se_tax": 459}, 2025)["lines"]["14"], 2000)
        self.assertFalse(f.run({"premiums": 2000, "months_employer_plan_available": 0, "net_profit": 1500, "schedule_se_line_4b": 4000,
                                "other_se_businesses": True}, 2025)["ready"])
if __name__ == "__main__": unittest.main()
