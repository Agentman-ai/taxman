import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calc"))
from form_4562 import run
import form_4562 as m

def A(**k):
    return {"description": "asset", "cls": 7, "cost": 10000, "month_placed": 3, "acquired_after_2025_01_19": False, **k}

class T(unittest.TestCase):
    def test_40_percent_allowance_then_half_year(self):
        # acquired before Jan 20, 2025: 40% of 10,000 = 4,000; 6,000 x 14.29% (Table A-1, 7-year) = 857
        r = run({"assets_2025": [A()]})
        self.assertEqual((r["lines"]["14"], r["lines"]["19"]["19c"]["deduction"], r["lines"]["22"], r["ready"]), (4000, 857, 4857, True))

    def test_100_percent_allowance_after_jan_19(self):
        r = run({"assets_2025": [A(acquired_after_2025_01_19=True)]})
        self.assertEqual((r["lines"]["14"], r["lines"]["22"]), (10000, 10000))
        r = run({"assets_2025": [A(acquired_after_2025_01_19=True)], "elect_40_percent": True})
        self.assertEqual(r["lines"]["22"], 4857)

    def test_section_179_business_income_limit_and_carryover(self):
        r = run({"assets_2025": [A(cost=30000, section_179=30000)], "business_income_limit": 20000})
        L = r["lines"]
        self.assertEqual((L["9"], L["11"], L["12"], L["13"], L["14"], L["22"]), (30000, 20000, 20000, 10000, 0, 20000))

    def test_dollar_limit_phase_down(self):
        r = run({"assets_2025": [A(cost=4100000, section_179=2500000)], "business_income_limit": 5000000})
        self.assertEqual((r["lines"]["4"], r["lines"]["5"], r["lines"]["12"]), (100000, 2400000, 2400000))

    def test_mid_quarter_convention(self):
        # 8,000 of 10,000 placed in service in Nov (> 40%): mid-quarter. Feb asset 2,000 x 35% = 700; Nov asset 8,000 x 5% = 400
        r = run({"assets_2025": [A(cls=5, cost=2000, month_placed=2), A(cls=5, cost=8000, month_placed=11)],
                 "elect_out_special_allowance_classes": [5]})
        self.assertTrue(r["mid_quarter"])
        self.assertEqual(r["lines"]["19"]["19b"]["deduction"], 1100)

    def test_prior_year_asset_line_17(self):
        # 5-year, half-year, placed in service in 2023: 2025 is recovery year 3, 19.20%
        r = run({"prior_assets": [{"description": "computer", "cls": 5, "year_placed": 2023, "convention": "HY", "depreciable_basis": 10000}]})
        self.assertEqual((r["lines"]["17"], r["lines"]["22"]), (1920, 1920))

    def test_listed_property_refers_out(self):
        r = run({"assets_2025": [A(listed=True)]})
        self.assertFalse(r["ready"])
        self.assertEqual(r["out_of_scope"][0]["item"], "listed_property")

    def test_passenger_car_limited_by_business_use(self):
        # i4562 example: 2025 car, 60% business use, no special allowance: limit 12,200 x 60% = 7,320
        V = {"description": "car", "cls": 5, "vehicle": True, "listed": True, "cost": 50000, "business_miles": 9000, "total_miles": 15000,
             "gvw_pounds": 4500, "month_placed": 3, "acquired_after_2025_01_19": True, "written_evidence": True}
        r = run({"assets_2025": [V], "elect_out_special_allowance_classes": [5]})
        L = r["lines"]
        self.assertEqual((L["26"][0]["limit"], L["26"][0]["depreciation"], L["28"], L["21"], L["14"], L["22"]), (7320, 6000, 6000, 6000, 0, 6000))
        # 30,000 x 20% = 6,000 is under the limit. With the 100% special allowance: limit 20,200 x 60% = 12,120
        r = run({"assets_2025": [V]})
        self.assertEqual((r["lines"]["26"][0]["limit"], r["lines"]["28"], r["lines"]["14"], r["lines"]["22"]), (12120, 12120, 0, 12120))

    def test_heavy_suv_179_cap_no_auto_limit(self):
        # 7,000-pound SUV, 100% business, 80,000: section 179 capped at 31,300; the rest 100% special allowance; no passenger limit
        V = {"description": "SUV", "cls": 5, "vehicle": True, "listed": True, "cost": 80000, "business_use": 1.0, "gvw_pounds": 7000,
             "month_placed": 5, "acquired_after_2025_01_19": True, "section_179": 80000, "written_evidence": True}
        r = run({"assets_2025": [V], "business_income_limit": 500000})
        L = r["lines"]
        self.assertEqual((L["29"], L["12"], L["28"], L["22"]), (31300, 31300, 48700, 80000))

    def test_vehicle_50_percent_or_less_uses_ads_line_27(self):
        # Pub. 946 ch. 5: 40% business use: basis 30,000 x 40% = 12,000, ADS straight line 5 years, half-year (Table A-8) 10% = 1,200;
        # no section 179 (the 5,000 elected isn't allowed) or special allowance; limit 12,200 x 40% = 4,880 doesn't bind
        V = {"description": "car", "cls": 5, "vehicle": True, "listed": True, "cost": 30000, "business_use": 0.4, "gvw_pounds": 4500,
             "month_placed": 3, "acquired_after_2025_01_19": True, "written_evidence": True, "section_179": 5000}
        r = run({"assets_2025": [V], "business_income_limit": 100000})
        L = r["lines"]
        self.assertEqual((L["27"][0]["basis"], L["27"][0]["limit"], L["27"][0]["depreciation"], L["26"], L["2"], L["12"], L["14"], L["28"], L["22"]),
                         (12000, 4880, 1200, [], 0, 0, 0, 1200, 1200))
        self.assertTrue(r["ready"])
        self.assertTrue(any("section_179_not_allowed" in g["item"] for g in r["open_items"]))

    def test_ads_mid_quarter_and_heavy_suv(self):
        # only asset placed in November: mid-quarter, Table A-12 5-year 2.5%: 60,000 x 30% = 18,000 x 2.5% = 450
        V = {"description": "car", "cls": 5, "vehicle": True, "cost": 60000, "business_use": 0.3, "gvw_pounds": 4000, "month_placed": 11,
             "acquired_after_2025_01_19": True, "written_evidence": True}
        r = run({"assets_2025": [V]})
        self.assertEqual((r["mid_quarter"], r["lines"]["27"][0]["method"], r["lines"]["22"]), (True, "S/L - MQ4", 450))
        # 7,000-pound SUV, 45% business: no passenger limit; 100,000 x 45% = 45,000 x 10% = 4,500
        S = {"description": "SUV", "cls": 5, "vehicle": True, "cost": 100000, "business_use": 0.45, "gvw_pounds": 7000, "month_placed": 6,
             "acquired_after_2025_01_19": True, "written_evidence": True}
        r = run({"assets_2025": [S]})
        self.assertEqual((r["lines"]["27"][0]["limit"], r["lines"]["22"]), (None, 4500))
        # a prior-year vehicle whose business use fell to 50% or less still refers out (recapture)
        r = run({"prior_assets": [{"description": "car", "cls": 5, "vehicle": True, "year_placed": 2024, "depreciable_basis": 30000, "business_use": 0.4}]})
        self.assertEqual(r["out_of_scope"][0]["item"], "listed_50_percent_or_less")

    def test_prior_year_vehicle_limit(self):
        # 2024 car, 5-year HY, MACRS basis 40,000 at 100% business: year 2 32% = 12,800, under a 19,600 limit... use limit 10,000 to see the cap
        r = run({"prior_assets": [{"description": "car", "cls": 5, "vehicle": True, "year_placed": 2024, "convention": "HY",
                                   "depreciable_basis": 40000, "business_use": 1.0, "limit_this_year": 10000}]})
        self.assertEqual((r["lines"]["28"], r["lines"]["17"], r["lines"]["22"]), (10000, 0, 10000))

    def test_amt_line_2l_150_percent_declining_balance(self):
        # Pub. 946 Table A-14 printed values (150% DB, half-year) reproduced: 7-year last year 6.13, 5-year 8.33
        self.assertEqual((m.amt_150db(7, "HY"), m.amt_150db(5, "HY")[-1], m.amt_150db(3, "MQ1")[0]),
                         ([10.71, 19.13, 15.03, 12.25, 12.25, 12.25, 12.25, 6.13], 8.33, 43.75))
        # 10-year property placed in service 2016 that didn't qualify for the special allowance (used, bought before 9/28/2017):
        # regular year 10 (Table A-1) 6.55% of 50,000 = 3,275; AMT 150% DB 8.74% = 4,370; line 2l = -1,095
        P = {"description": "orchard equipment", "cls": 10, "year_placed": 2016, "convention": "HY", "depreciable_basis": 50000}
        r = run({"prior_assets": [{**P, "special_allowance": "not_qualified"}]})
        self.assertEqual((r["lines"]["17"], r["gives_lines"]["form_6251.line_2l"]), (3275, -1095))
        # claimed the special allowance, or placed in service after 2017: no adjustment; unknown: asks
        self.assertEqual(run({"prior_assets": [{**P, "special_allowance": "claimed"}]})["gives_lines"]["form_6251.line_2l"], 0)
        self.assertEqual(run({"prior_assets": [{**P, "year_placed": 2019}]})["gives_lines"]["form_6251.line_2l"], 0)
        self.assertFalse(run({"prior_assets": [P]})["ready"])
        # elected out after 2015: no adjustment (i6251 line 2l)
        self.assertEqual(run({"prior_assets": [{**P, "special_allowance": "elected_out"}]})["gives_lines"]["form_6251.line_2l"], 0)

    def test_missing_month_and_acquisition_date_are_questions(self):
        r = run({"assets_2025": [{"description": "saw", "cls": 7, "cost": 900}]})
        self.assertEqual(r["open_items"][0]["item"], "saw.month_placed")
        r = run({"assets_2025": [{"description": "saw", "cls": 7, "cost": 900, "month_placed": 4}]})
        self.assertEqual(r["open_items"][0]["item"], "saw.acquired_after_2025_01_19")

if __name__ == "__main__":
    unittest.main()


class QPP(unittest.TestCase):
    PLANT = {"description": "Plant 2", "cost": 2000000, "cls": "39", "month_placed": 3, "qualified_production_property": True,
             "construction_began_after_2025_01_19": True, "original_use": True, "used_by_taxpayer": True, "production_share": 1}

    def test_full_production_building(self):
        r = m.run({"assets_2025": [self.PLANT]}, 2026)
        self.assertEqual((r["lines"]["14"], r["lines"]["22"], r["ready"]), (2000000, 2000000, True))
        self.assertIn("QPP", r["notes"][0])

    def test_office_part_refers_out(self):
        r = m.run({"assets_2025": [{**self.PLANT, "production_share": 0.75}]}, 2026)
        self.assertEqual(r["lines"]["14"], 1500000)
        self.assertEqual(r["out_of_scope"][0]["item"], "real_property")

    def test_questions_and_2025_date(self):
        r = m.run({"assets_2025": [{k: v for k, v in self.PLANT.items() if k != "original_use"}]}, 2026)
        self.assertEqual([g["item"] for g in r["open_items"]], ["Plant 2.original_use"])
        r = m.run({"assets_2025": [{**self.PLANT, "placed_in_service_after_2025_07_04": False}]}, 2025)
        self.assertEqual((r["lines"]["14"], r["out_of_scope"][0]["item"]), (0, "qualified_production_property"))
