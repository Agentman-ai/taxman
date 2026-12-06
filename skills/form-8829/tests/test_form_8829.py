import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8829 as m
C = m.load_rules(2025)

def run(home, line_29, itemizing=False, st="single"):
    return m.run({"filing_status": st, "schedule_c_line_29": line_29, "itemizing": itemizing, "home": home}, 2025)

class TPub587(unittest.TestCase):
    """Worked examples in Pub. 587 (2025)."""
    def test_rene_daycare(self):
        # 1,600 of 3,200 sq ft (50%); 3,000 of 8,760 hours (34.25%); 17.12%. Line 8 25,000.
        # Rent 8,400 + utilities 850 = 9,250 x 17.12% = 1,584; painting 500 x 34.25% = 171; line 26 1,755, all allowed.
        r = run({"business_square_feet": 1600, "home_square_feet": 3200, "daycare_not_exclusive": True, "daycare_hours": 3000,
                 "direct": {"20": 500}, "indirect": {"19": 8400, "21": 850}}, 25000)
        L = r["lines"]
        self.assertEqual((L["3"], L["6"], L["7"], L["20"]["a"], L["24"], L["26"], L["27"], L["36"]), ("50.00%", "0.3425", "17.12%", 171, 1584, 1755, 1755, 1755))
        self.assertEqual(r["gives_lines"]["schedule_c.line_30"], 1755)
        self.assertTrue(r["ready"])
    def test_rene_stopped_june_24(self):
        # 1,500 hours of 4,200 available: 35.71%; x 50% = 17.86%
        L = run({"business_square_feet": 1600, "home_square_feet": 3200, "daycare_not_exclusive": True, "daycare_hours": 1500,
                 "daycare_hours_available": 4200, "indirect": {"19": 1000}}, 25000)["lines"]
        self.assertEqual((L["6"], L["7"]), ("0.3571", "17.86%"))
    def test_rene_nap_room(self):
        # basement plus nap room 60% of the home: 34.25% x 60% = 20.55%
        self.assertEqual(run({"business_square_feet": 1920, "home_square_feet": 3200, "daycare_not_exclusive": True, "daycare_hours": 3000,
                              "indirect": {"19": 1000}}, 25000)["lines"]["7"], "20.55%")
    def test_deduction_limit_and_depreciation_carryover(self):
        # gross income 6,000 less other business expenses 2,000 (line 8 4,000); 20% of 15,000 interest and taxes = 3,000; limit 1,000;
        # maintenance, insurance and utilities 20% of 4,000 = 800; 200 left for depreciation of 1,600; 1,400 carried to 2026
        r = run({"business_square_feet": 400, "home_square_feet": 2000, "mortgage_interest_paid": 12000, "real_estate_taxes": 3000,
                 "state_local_taxes_total": 8000, "indirect": {"18": 1000, "20": 1000, "21": 2000},
                 "basis": 342015, "land_value": 30000, "first_business_use": "2015-03-01"}, 4000, itemizing=True)
        L = r["lines"]
        self.assertEqual((L["13"], L["15"], L["24"], L["27"], L["28"], L["40"], L["42"], L["33"], L["36"], L["44"]),
                         (3000, 1000, 800, 800, 200, 62403, 1600, 200, 4000, 1400))
        self.assertEqual((r["gives_lines"]["schedule_a.mortgage_interest_business_part"], r["gives_lines"]["schedule_a.real_estate_tax_business_part"]), (2400, 600))
        self.assertEqual(r["carryover_to_2026"], {"operating_expenses": 0, "excess_casualty_and_depreciation": 1400})

class TSimplified(unittest.TestCase):
    """Simplified method: 2025 Instructions for Schedule C, line 30, and Pub. 587's averaging examples."""
    def test_average_examples(self):
        jay = [0] * 7 + [300] * 5                       # 420 sq ft from July 20: July under 15 days; August-December at 300
        jessie = [0] * 4 + [100] * 3 + [300] * 5        # 100 from April 20; 330 from August 5 (capped at 300)
        guadalupe = [300] * 7 + [0] * 5                 # 300 from January 1 to July 16
        self.assertEqual([m.average_square_feet(x, C) for x in (jay, jessie, guadalupe)], [125, 150, 175])
    def test_worksheet(self):
        r = run({"method": "simplified", "business_square_feet": 200, "home_square_feet": 1800}, 6000)
        self.assertEqual((r["lines"]["4"], r["lines"]["5"], r["gives_lines"]["schedule_c.line_30"]), (1000, 1000, 1000))
        r = run({"method": "simplified", "business_square_feet": 450, "home_square_feet": 2000}, 900)
        self.assertEqual((r["lines"]["2"], r["lines"]["4"], r["lines"]["5"]), (300, 1500, 900))   # capped at 300 sq ft and at gross income
        self.assertEqual(run({"method": "simplified", "business_square_feet": 200, "home_square_feet": 1800}, -500)["lines"]["5"], 0)
    def test_daycare_rate(self):
        # 3,000 of 8,760 hours: $5 x 0.342466 = 1.71 a square foot
        L = run({"method": "simplified", "business_square_feet": 300, "home_square_feet": 2000, "daycare_not_exclusive": True,
                 "daycare_hours": 3000, "daycare_hours_available": 8760}, 20000)["lines"]
        self.assertEqual((L["3b"], L["3c"], L["4"]), ("0.3425", "1.71", 513))

class TRules(unittest.TestCase):
    def test_first_year_depreciation_table(self):
        # first used for business in April 2025: 1.819%; business basis 100,000 -> 1,819
        L = run({"business_square_feet": 250, "home_square_feet": 2500, "basis": 1100000, "land_value": 100000,
                 "first_business_use": "2025-04-10", "indirect": {"21": 3000}}, 50000)["lines"]
        self.assertEqual((L["40"], L["41"], L["42"]), (100000, "1.819", 1819))
    def test_standard_deduction_puts_interest_and_taxes_on_16_17(self):
        r = run({"business_square_feet": 200, "home_square_feet": 2000, "mortgage_interest_paid": 10000, "real_estate_taxes": 5000,
                 "basis": 400000, "land_value": 100000, "first_business_use": "2020-01-01"}, 30000)
        L = r["lines"]
        self.assertEqual((L["16"]["b"], L["17"]["b"], L["13"], L["24"], L["42"]), (10000, 5000, 0, 1500, 769))
        self.assertEqual(r["gives_lines"]["schedule_a.mortgage_interest_business_part"], 0)
    def test_income_limit_carries_operating_expenses(self):
        # line 8 1,000; itemizer: interest 20,000 x 10% = 2,000 > line 8 -> line 15 0; operating 500 and depreciation carried
        r = run({"business_square_feet": 100, "home_square_feet": 1000, "mortgage_interest_paid": 20000, "state_local_taxes_total": 0,
                 "indirect": {"21": 5000}, "basis": 300000, "land_value": 50000, "first_business_use": "2019-06-01", "prior_operating_carryover": 300}, 1000, itemizing=True)
        L = r["lines"]
        self.assertEqual((L["14"], L["15"], L["26"], L["27"], L["36"], L["43"], L["44"]), (2000, 0, 800, 0, 2000, 800, 641))
    def test_refer_outs_and_questions(self):
        r = run({"business_square_feet": 100, "home_square_feet": 1000, "indirect": {"21": 1000}}, 10000)
        self.assertIn("8829_basis", [g["gap_id"] for g in r["open_items"]])
        self.assertFalse(run({"business_square_feet": 1, "home_square_feet": 10, "casualty_loss": 1}, 1)["ready"])
        self.assertFalse(m.run({"filing_status": "single", "schedule_c_line_29": 1}, 2025)["required"])

class TLine11Worksheet(unittest.TestCase):
    """2025 Instructions for Form 8829, Line 11 Worksheet, worked by hand from its lines (10% business use, itemizer)."""
    H = {"business_square_feet": 100, "home_square_feet": 1000, "mortgage_interest_paid": 10000, "real_estate_taxes": 9000,
         "basis": 1, "first_business_use": "2019-01-01"}
    def go(self, salt_magi=None, **k):
        return m.run({"filing_status": "single", "schedule_c_line_29": 10000, "itemizing": True, "salt_magi": salt_magi, "home": {**self.H, **k}}, 2025)
    def test_7d_under_threshold(self):
        # lines 1 11,000, 2 9,000: 5 20,000; 6 900; 7a 19,100; 7d MAGI 300,000 -> 8 40,000; 9 20,900; 10 900; 11 0
        r = self.go(300000, income_or_sales_tax=11000, state_local_taxes_total=20000)
        W = r["line_11_worksheet"]
        self.assertEqual((W["5"], W["6"], W["7a"], W["8"], W["path"], W["10"], W["11"]), (20000, 900, 19100, 40000, "7d", 900, 0))
        self.assertEqual((r["lines"]["11"]["a"], r["gives_lines"]["schedule_a.real_estate_tax_business_part"], r["ready"]), (900, 900, True))
    def test_7c_large_taxes_excess_to_line_17(self):
        # line 1 45,000: 7a 53,100 >= 40,000 -> 8 10,000; 9 0; 10 0; 11 900 to line 17 column (a)
        r = self.go(None, income_or_sales_tax=45000, state_local_taxes_total=54000)
        W = r["line_11_worksheet"]
        self.assertEqual((W["path"], W["8"], W["10"], W["11"], r["lines"]["17"]["a"]), ("7c", 10000, 0, 900, 900))
    def test_iteration_limit_from_magi(self):
        # MAGI 550,000: limit 40,000 - 30% x 50,000 = 25,000; line 1 12,000: 7a 20,100; 9 4,900; 10 900
        W = self.go(550000, income_or_sales_tax=12000, state_local_taxes_total=21000)["line_11_worksheet"]
        self.assertEqual((W["8"], W["9"], W["10"]), (25000, 4900, 900))
        # MAGI 600,000: limit floor 10,000; 9 0; all 900 to line 17
        W = self.go(600000, income_or_sales_tax=12000, state_local_taxes_total=21000)["line_11_worksheet"]
        self.assertEqual((W["8"], W["10"], W["11"]), (10000, 0, 900))
    def test_7d_assumed_without_magi(self):
        W = self.go(None, income_or_sales_tax=11000, state_local_taxes_total=20000)["line_11_worksheet"]
        self.assertEqual((W["path"], W["8"]), ("7d_assumed", 40000))

if __name__ == "__main__":
    unittest.main()
