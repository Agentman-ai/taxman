import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8835 as m

WIND = {"name": "Ridge turbine", "type": "wind", "construction_began": "2022-05-01", "placed_in_service": "2023-06-01",
        "kwh_sold": 1500000, "qualified_facility": "a", "materially_participates": True}

class T(unittest.TestCase):
    def test_small_wind_after_2021(self):
        # 1,500,000 kWh x $0.006 = 9,000; under 1 MW so line 9 = 9,000 x 5 = 45,000; inside the 4-year period: Form 3800 line 4e
        r = m.run({"facilities": [WIND]}, 2025)
        F = r["facilities"][0]
        self.assertEqual((F["2"], F["6"], F["8"], F["9"], F["13"]), (9000, 9000, 9000, 45000, 45000))
        self.assertEqual((r["gives_lines"]["form_3800.line_4e"], r["gives_lines"]["form_3800.line_1f"], r["ready"]), (45000, 0, True))

    def test_bonuses_and_bonds(self):
        # domestic content and energy community: 10% of line 9 each; tax-exempt bonds 20% of capital, capped at 15% of line 4
        r = m.run({"facilities": [{**WIND, "domestic_content": True, "energy_community": True, "tax_exempt_bond_ratio": "0.20"}]}, 2025)
        F = r["facilities"][0]
        self.assertEqual((F["5b"], F["5c"], F["5d"], F["6"], F["9"], F["10"], F["11"], F["13"]), (1800, 1350, 1350, 7650, 38250, 3825, 3825, 45900))

    def test_pre_2022_wind_phasedown_and_1f(self):
        # placed in service 2020, construction began 2019: 1,000,000 x $0.030 = 30,000, less 60% = 12,000; 4-year period over: line 1f
        r = m.run({"facilities": [{**WIND, "construction_began": "2019-03-01", "placed_in_service": "2020-09-01", "kwh_sold": 1000000}]}, 2025)
        F = r["facilities"][0]
        self.assertEqual((F["2"], F["7g"], F["8"], F["9"], F["13"]), (30000, 18000, 12000, 12000, 12000))
        self.assertEqual((r["gives_lines"]["form_3800.line_4e"], r["gives_lines"]["form_3800.line_1f"]), (0, 12000))

    def test_four_year_period_ends_in_2025(self):
        r = m.run({"facilities": [{**WIND, "placed_in_service": "2021-07-01", "construction_began": "2020-01-01", "kwh_sold": 1000000}]}, 2025)
        self.assertFalse(r["ready"])
        r = m.run({"facilities": [{**WIND, "placed_in_service": "2021-07-01", "construction_began": "2020-01-01", "kwh_sold": 1000000,
                                    "kwh_in_4_year_period": 500000}]}, 2025)
        # 30,000 less 40% (construction 2020) = 18,000; half in the 4-year period
        self.assertEqual((r["gives_lines"]["form_3800.line_4e"], r["gives_lines"]["form_3800.line_1f"]), (9000, 9000))

    def test_not_allowed(self):
        r = m.run({"facilities": [{**WIND, "construction_began": "2025-02-01", "placed_in_service": "2025-08-01"}]}, 2025)
        self.assertFalse(r["ready"])
        r = m.run({"facilities": [{**WIND, "construction_began": "2012-01-01", "placed_in_service": "2014-06-01"}]}, 2025)
        self.assertEqual((r["lines"]["15"], r["facilities"][0]["not_allowed"][:24]), (0, "The 10-year credit perio"))
        r = m.run({"facilities": [{**WIND, "materially_participates": False}]}, 2025)   # passive: goes to form-8582-cr, not Form 3800 directly
        self.assertTrue(r["ready"]); self.assertEqual(r["gives_lines"]["form_3800.line_4e"] + r["gives_lines"]["form_3800.line_1f"], 0)
        self.assertEqual(sum(x["current"] for x in r["gives_lines"]["form_8582_cr.credits"]), r["lines"]["13"])
        self.assertFalse(m.run({"facilities": [{**WIND, "elective_payment": True}]}, 2025)["ready"])

    def test_open_loop_rate(self):
        r = m.run({"facilities": [{**WIND, "type": "landfill_gas", "kwh_sold": 2000000, "qualified_facility": "d"}]}, 2025)
        self.assertEqual((r["facilities"][0]["2"], r["facilities"][0]["9"]), (6000, 6000))

class Y2026(unittest.TestCase):
    def test_2026_pre_2022_rate(self):
        # 2026: pre-2022 wind is 3.1 cents (Instructions for Form 8835, 2026 draft). Began 2019, in service 2020:
        # 1,000,000 x $0.031 = 31,000, less 60% phasedown = 12,400
        r = m.run({"facilities": [{**WIND, "construction_began": "2019-03-01", "placed_in_service": "2020-09-01", "kwh_sold": 1000000}]}, 2026)
        F = r["facilities"][0]
        self.assertEqual((r["rules_status"], F["2"], F["7g"]), ("draft", 31000, 18600))
        r = m.run({"facilities": [WIND]}, 2026)   # after 2021: still 0.6 cents x 5
        self.assertEqual(r["facilities"][0]["9"], 45000)

if __name__ == "__main__": unittest.main()
