import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8911 as m

CHARGER = {"description": "ELECTRIC CHARGER", "placed_in_service": "2025-03-01", "eligible_census_tract": True, "geoid": "48201100000", "cost": 1000, "main_home": True}

def run(props, **kw):
    return m.run({"properties": props, "form_1040_line_16": 5000, **kw}, 2025)

class T(unittest.TestCase):
    def test_ats13_charger(self):
        # Schedule A: 1,000 x 30% = 300 (line 21); IRS test return: line 4 300, tax 162 -> credit 162, the rest lost
        r = run([CHARGER], form_1040_line_16=162)
        L, S = r["lines"], r["schedule_a"][0]
        self.assertEqual((S["18"], S["19"], S["20"], S["21"]), (1000, 300, 1000, 300))
        self.assertEqual((L["A"], L["4"], L["5"], L["7"], L["8"], L["9"], L["10"]), (1, 300, 162, 162, 0, 162, 162))
        self.assertTrue(any(x.get("item") == "f8911_lost" for x in r["open_items"]))

    def test_cap_and_credits_first(self):
        # 5,000 charger: 1,500, capped at 1,000; tax 3,000 less child tax credit 2,200 = 800
        r = run([{**CHARGER, "cost": 5000}], form_1040_line_16=3000, other_credits=2200)
        self.assertEqual((r["schedule_a"][0]["19"], r["schedule_a"][0]["21"], r["lines"]["7"], r["lines"]["10"]), (1500, 1000, 800, 800))

    def test_tentative_minimum_tax_limits(self):
        r = run([CHARGER], form_1040_line_16=2000, tentative_minimum_tax=1900)
        self.assertEqual(r["lines"]["10"], 100)

    def test_not_allowed(self):
        self.assertEqual(run([{**CHARGER, "eligible_census_tract": False}])["lines"]["10"], 0)
        self.assertEqual(run([{**CHARGER, "placed_in_service": "2024-11-01"}])["lines"]["10"], 0)
        self.assertEqual(run([{**CHARGER, "main_home": False}])["lines"]["10"], 0)
        r = run([{**CHARGER, "eligible_census_tract": None}])
        self.assertEqual((r["ready"], r["open_items"][0]["gap_id"]), (False, "f8911_ELECTRIC CHARGER_tract"))

    def test_business_part_to_form_3800(self):
        # 40% business use: business 400 x 6% = 24 to Form 3800 line 1s; personal 600 x 30% = 180
        r = run([{**CHARGER, "business_use_pct": 40}])
        S = r["schedule_a"][0]
        self.assertEqual((S["10"], S["14"], S["16"], S["18"], S["21"], r["lines"]["3"], r["lines"]["10"], r["ready"]), (400, 24, 24, 600, 180, 24, 180, True))
        self.assertEqual(r["gives_lines"]["form_3800.line_1s"], 24)

if __name__ == "__main__": unittest.main()
