import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import self_employed_retirement as m

def run(**kw):
    return m.run({"person": "taxpayer", "plan_type": "sep", **kw}, 2025)

class T(unittest.TestCase):
    def test_pub560_example(self):
        # Pub. 560 (2025) ch. 5 example: profit 200,000, 8.5% plan, SE deduction 13,596 -> 186,404 x 0.078 = 14,540; 29,750; max 14,540
        r = run(net_profit=200000, deductible_se_tax=13596, plan_contribution_rate="0.085", employer_contribution=14540)
        W = r["worksheet"]
        self.assertEqual((W["3"], W["4"], W["5"], W["6"], W["7"], W["21"], r["lines"]["16"]), (186404, "0.078", 14540, 29750, 14540, 14540, 14540))

    def test_rate_table_whole_percent(self):
        c = m.load_rules(2025)
        self.assertEqual(str(m.self_employed_rate("0.25", c)), "0.200000")
        self.assertEqual(str(m.self_employed_rate("0.15", c)), "0.130435")
        self.assertEqual(str(m.self_employed_rate("0.105", c)), "0.095")   # Rate Worksheet example

    def test_contribution_limited_to_max(self):
        # 80,000 profit, SE ded 5,652 -> 74,348 x 0.2 = 14,870 (rounded from 14,869.6)
        r = run(net_profit=80000, deductible_se_tax=5652, plan_contribution_rate="0.25", employer_contribution=20000)
        self.assertEqual((r["worksheet"]["5"], r["lines"]["16"]), (14870, 14870))
        self.assertTrue(any(o["item"] == "nondeductible_contributions" for o in r["open_items"]))

    def test_dollar_limit(self):
        r = run(net_profit=500000, deductible_se_tax=18000, plan_contribution_rate="0.25", employer_contribution=80000)
        self.assertEqual((r["worksheet"]["6"], r["worksheet"]["21"], r["lines"]["16"]), (87500, 70000, 70000))

    def test_solo_401k_deferrals_and_catch_up(self):
        # 100,000 profit, SE ded 7,065 -> 92,935; 0.2 -> 18,587; step 9 23,500; 10 46,500; 11 69,435; 12 34,718 (34,717.5); 13 18,587
        # 14 74,348; 15 23,500; 16 50,848; 17 7,500; 18 7,500; 19 49,587
        r = m.run({"plan_type": "solo_401k", "net_profit": 100000, "deductible_se_tax": 7065, "plan_contribution_rate": "0.25",
                   "employer_contribution": 18587, "elective_deferrals": 23500, "catch_up_contributions": 7500, "age_at_year_end": 55}, 2025)
        W = r["worksheet"]
        self.assertEqual((W["5"], W["12"], W["13"], W["15"], W["18"], W["21"], r["lines"]["16"]), (18587, 34718, 18587, 23500, 7500, 49587, 49587))

    def test_age_60_63_catch_up_and_roth(self):
        r = m.run({"plan_type": "solo_401k", "net_profit": 100000, "deductible_se_tax": 7065, "plan_contribution_rate": "0.25",
                   "employer_contribution": 0, "elective_deferrals": 23500, "catch_up_contributions": 11250, "age_at_year_end": 61, "designated_roth": 5000}, 2025)
        self.assertEqual((r["worksheet"]["17"], r["worksheet"]["20"], r["lines"]["16"]), (11250, 5000, 29750))

    def test_deferrals_share_limit_with_w2_plan(self):
        r = m.run({"plan_type": "solo_401k", "net_profit": 60000, "deductible_se_tax": 4239, "plan_contribution_rate": "0",
                   "elective_deferrals": 10000, "elective_deferrals_other_plans": 20000}, 2025)
        self.assertEqual((r["worksheet"]["9"], r["lines"]["16"]), (3500, 3500))

    def test_refers_out(self):
        self.assertFalse(run(plan_type="simple_ira", net_profit=50000, employer_contribution=1000)["ready"])
        r = run(net_profit=50000, deductible_se_tax=3532, plan_contribution_rate="0.25", employer_contribution=5000, other_se_income=True)
        self.assertEqual((r["ready"], r["lines"]["16"]), (False, 0))

if __name__ == "__main__":
    unittest.main()
