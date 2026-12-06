import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_se as s
class T(unittest.TestCase):
    def test_ats12(self):
        r = s.run({"filing_status": "single", "nonfarm_profit": 24328, "social_security_wages": 105878, "medicare_wages": 105878}, 2025)
        L = r["lines"]
        self.assertEqual((L["4a"], L["6"], L["8d"], L["9"], L["10"], L["11"], L["12"], L["13"]),
                         (22467, 22467, 105878, 70222, 2786, 652, 3438, 1719))   # IRS scenario prints 62,722 on line 9; 176,100 - 105,878 = 70,222
        self.assertTrue(r["ready"])
    def test_over_wage_base(self):
        r = s.run({"filing_status": "mfj", "nonfarm_profit": 50000, "social_security_wages": 180000, "medicare_wages": 180000}, 2025)
        self.assertEqual((r["lines"]["10"], r["lines"]["11"]), (0, 1339))      # 46,175 x 2.9% = 1,339.08
    def test_partial_base(self):
        r = s.run({"filing_status": "single", "nonfarm_profit": 100000, "social_security_wages": 150000, "medicare_wages": 150000}, 2025)
        self.assertEqual(r["lines"]["9"], 26100); self.assertEqual(r["lines"]["10"], 3236)  # 26,100 x 12.4% = 3,236.40
        self.assertTrue(r["ready"])            # 150,000 + 92,350 > 200,000: Additional Medicare Tax is now form-8959's job
        self.assertEqual(r["gives_lines"]["schedule_se.net_earnings"], r["lines"]["6"])
    def test_under_400(self):
        r = s.run({"filing_status": "single", "nonfarm_profit": 434}, 2025)                  # 400.80
        self.assertTrue(r["required"])
        r = s.run({"filing_status": "single", "nonfarm_profit": 433}, 2025)                  # 399.88: under $400 before rounding
        self.assertFalse(r["required"]); self.assertEqual(r["gives_lines"]["schedule_2.self_employment_tax"], 0)
    def test_loss(self):
        r = s.run({"filing_status": "single", "nonfarm_profit": -5000}, 2025)
        self.assertFalse(r["required"])
    def test_farm_crp_and_tips(self):
        # line 1a farm profit, line 1b CRP payments subtracted for social security recipients, line 8b Form 4137 line 10
        r = s.run({"filing_status": "single", "farm_profit": 40000, "crp_payments_excluded": 6000, "nonfarm_profit": 0,
                   "social_security_wages": 160000, "unreported_tips_4137": 10000}, 2025)
        L = r["lines"]
        self.assertEqual((L["3"], L["4a"], L["8d"], L["9"], L["10"]), (34000, 31399, 170000, 6100, 756))
        self.assertTrue(r["ready"])
class TOptional(unittest.TestCase):
    # 2025 Schedule SE Part II: line 14 $7,240; farm method if gross farm income <= $10,860 or net farm profits < $7,840;
    # nonfarm method if net nonfarm profits < $7,840 and < 72.189% of gross nonfarm income, regularly self-employed, at most 5 times
    def test_farm_optional_with_loss(self):
        # gross farm income 9,000, a 2,000 loss: line 15 = 6,000; 4a = 0 (lines 1a/1b skipped); SE tax on 6,000
        r = s.run({"filing_status": "single", "farm_profit": -2000, "optional_method": {"farm": True, "gross_farm_income": 9000}}, 2025)
        L = r["lines"]
        self.assertEqual((L["1a"], L["3"], L["15"], L["4b"], L["4c"], L["6"], L["10"], L["11"], L["12"], L["13"]),
                         (0, 0, 6000, 6000, 6000, 6000, 744, 174, 918, 459))
        self.assertEqual(r["gives_lines"]["earned_income.self_employment"], 6000 - 459)
    def test_farm_optional_capped(self):
        # gross 30,000 but net profit 5,000 (< 7,840): two-thirds is 20,000, capped at 7,240
        r = s.run({"filing_status": "single", "farm_profit": 5000, "optional_method": {"farm": True, "gross_farm_income": 30000}}, 2025)
        self.assertEqual((r["lines"]["15"], r["lines"]["6"]), (7240, 7240))
    def test_farm_optional_not_allowed(self):
        r = s.run({"filing_status": "single", "farm_profit": 9000, "optional_method": {"farm": True, "gross_farm_income": 20000}}, 2025)
        self.assertNotIn("15", r["lines"]); self.assertEqual(r["lines"]["3"], 9000); self.assertTrue(r["notes"])
    def test_nonfarm_optional(self):
        # gross receipts 6,000, profit 1,500 (25%): line 17 = 4,000; actual 1,385 is less, so allowed
        r = s.run({"filing_status": "single", "nonfarm_profit": 1500, "optional_method": {"nonfarm": True, "gross_nonfarm_income": 6000,
                   "regularly_self_employed": True, "nonfarm_prior_years_used": 2}}, 2025)
        L = r["lines"]
        self.assertEqual((L["2"], L["16"], L["17"], L["4c"], L["12"]), (0, 7240, 4000, 4000, 612))
    def test_nonfarm_tests(self):
        base = {"filing_status": "single", "nonfarm_profit": 1500}
        for om in ({"nonfarm": True, "gross_nonfarm_income": 6000, "regularly_self_employed": False},
                   {"nonfarm": True, "gross_nonfarm_income": 6000, "regularly_self_employed": True, "nonfarm_prior_years_used": 5},
                   {"nonfarm": True, "gross_nonfarm_income": 2000, "regularly_self_employed": True}):   # 1,500 isn't under 72.189% of 2,000
            r = s.run({**base, "optional_method": om}, 2025)
            self.assertNotIn("17", r["lines"]); self.assertEqual(r["lines"]["2"], 1500); self.assertTrue(r["notes"])
    def test_both_methods(self):
        # farm line 15 = 5,000 (gross 7,500); line 16 = 2,240; nonfarm two-thirds of 9,000 = 6,000 capped at 2,240;
        # actual nonfarm earnings 2,000 x 92.35% = 1,847 <= 2,240, allowed; total 7,240
        r = s.run({"filing_status": "single", "farm_profit": 1000, "nonfarm_profit": 2000,
                   "optional_method": {"farm": True, "gross_farm_income": 7500, "nonfarm": True, "gross_nonfarm_income": 9000, "regularly_self_employed": True}}, 2025)
        L = r["lines"]
        self.assertEqual((L["15"], L["16"], L["17"], L["4b"], L["6"]), (5000, 2240, 2240, 7240, 7240))
    def test_both_methods_below_actual(self):
        # line 16 = 240 after a 7,000 farm line 15; actual nonfarm 5,000 x 92.35% = 4,618 > 240: nonfarm method not allowed
        r = s.run({"filing_status": "single", "farm_profit": 500, "nonfarm_profit": 5000,
                   "optional_method": {"farm": True, "gross_farm_income": 10500, "nonfarm": True, "gross_nonfarm_income": 7500, "regularly_self_employed": True}}, 2025)
        L = r["lines"]
        self.assertEqual((L["15"], L.get("17"), L["2"], L["4a"], L["4b"]), (7000, None, 5000, 4618, 7000))
if __name__ == "__main__": unittest.main()
