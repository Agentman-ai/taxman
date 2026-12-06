import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_2555 as m


def run(**k):
    return m.run({"person": "taxpayer", "test": "bona_fide_residence", "tax_home_foreign": True, **k}, 2025)


class TInstructions(unittest.TestCase):
    def test_line_29b_276_days(self):
        # 2025 Instructions, line 29b example: qualifying period January 1 to October 3, 2025 (276 days), $106.85 a day -> $29,491
        r = run(qualifying_days=276, wages=90000, housing_expenses=40000)
        self.assertEqual(r["lines"]["29b"], 29491)

    def test_line_31_140_days(self):
        # 2025 Instructions, line 31 example: tax home and residence from August 14, 2025 -> 140 days in 2025
        self.assertEqual(m.days_in_year("2025-08-14", "2027-01-31", 2025), 140)
        r = run(qualifying_period={"start": "2025-08-14", "end": None}, wages=60000)
        self.assertEqual((r["lines"]["38"], r["lines"]["39"], r["lines"]["40"]), (140, "0.384", 49920))   # 140/365 to 3 places

    def test_line_20_thirty_percent(self):
        # Pub. 54 example: services and capital both material; 30% of 54,147 = 16,244
        self.assertEqual(m.business_earned_income({"net_profit": 54147, "capital_is_material": True}, m.load_rules(2025)), 16244)
        self.assertEqual(m.business_earned_income({"net_profit": 54147}, m.load_rules(2025)), 54147)


class TLines(unittest.TestCase):
    def test_full_year_wages_cap(self):
        r = run(wages=150000)
        L = r["lines"]
        self.assertEqual((L["27"], L["40"], L["42"], L["45"]), (150000, 130000, 130000, 130000))
        self.assertEqual(r["gives_lines"]["schedule_1.line_8d"], 130000)

    def test_housing_exclusion_half_employer(self):
        # housing amount (line 33) 18,000 with half of foreign earned income from the employer -> housing exclusion 9,000 (Pub. 54)
        r = run(wages=50000, business={"net_profit": 50000}, housing_expenses=38800, employer_provided=50000)
        L = r["lines"]
        self.assertEqual((L["30"], L["32"], L["33"], L["35"], L["36"]), (38800, 20800, 18000, "0.500", 9000))
        self.assertEqual((L["41"], L["42"], L["43"]), (91000, 91000, 100000))
        self.assertNotIn("46", L)                                                 # line 27 isn't more than line 43: no housing deduction

    def test_housing_deduction_self_employed(self):
        r = run(business={"net_profit": 160000}, housing_expenses=39000)
        L = r["lines"]
        self.assertEqual((L["33"], L["36"], L["42"], L["46"], L["47"], L["48"], L["50"]), (18200, 0, 130000, 18200, 30000, 18200, 18200))
        self.assertEqual(r["gives_lines"]["feitw.line_2a"], 148200)

    def test_not_qualified(self):
        self.assertFalse(m.run({"test": "physical_presence", "full_days_in_12_months": 329, "wages": 1}, 2025)["allowed"])
        self.assertFalse(run(us_government_employee=True, wages=1)["allowed"])
        self.assertTrue(m.run({"test": "physical_presence", "full_days_in_12_months": 330, "wages": 1, "qualifying_days": 300}, 2025)["allowed"])


if __name__ == "__main__":
    unittest.main()
