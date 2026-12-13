import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_1116 as f
WS = {"5": 70000, "23": 9000, "24": 9200}
BASE = {"filing_status": "single", "standard_deduction": 15750, "gross_income_all_sources": 100000,
        "form_1040_line_11b": 100000, "form_1040_line_14": 15750, "form_1040_line_16": 13000, "qdcg_worksheet": WS,
        "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 10000, "qualified_dividends_and_cgd": 6000, "foreign_tax": 900}]}}}
class T(unittest.TestCase):
    def test_passive_ric(self):
        r = f.run(BASE, 2025); L = r["forms"]["passive"]
        # 3f = 10,000/100,000 = 0.1000; 3g = 1,575; line 7 = 8,425; line 18 = 84,250; ratio 0.1000 -> 1,300; tax 900 < 1,300
        self.assertEqual((L["3f"], L["3g"], L["7"], L["17"], L["18"], L["19"], L["21"], L["24"]), ("0.1000", 1575, 8425, 8425, 84250, "0.1000", 1300, 900))
        self.assertEqual((r["part_iv"]["27"], r["part_iv"]["35"], r["gives_lines"]["schedule_3.foreign_tax_credit"], r["ready"]), (900, 900, 900, True))
    def test_limited_and_excess(self):
        fx = {**BASE, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 10000, "foreign_tax": 2000}]}}}
        r = f.run(fx, 2025)
        self.assertEqual((r["forms"]["passive"]["24"], r["excess_foreign_tax"], r["part_iv"]["35"]), (1300, {"passive": 700}, 1300))
        self.assertTrue(r["notes"])
    def test_senior_deduction_added_back(self):
        r = f.run({**BASE, "form_1040_line_14": 21750, "schedule_1a_line_37": 6000}, 2025)
        self.assertEqual(r["forms"]["passive"]["18"], 84250)
    def test_two_categories(self):
        fx = {**BASE, "categories": {**BASE["categories"], "general": {"employee_compensation": True,
              "items": [{"country": "UK", "gross_income": 20000, "foreign_tax": 3000}]}}}
        r = f.run(fx, 2025)
        g = r["forms"]["general"]
        self.assertEqual((g["1b"], g["3f"], g["3g"], g["7"], g["19"], g["21"], g["24"]), (True, "0.2000", 3150, 16850, "0.2000", 2600, 2600))
        self.assertEqual((r["part_iv"]["27"], r["part_iv"]["28"], r["part_iv"]["32"], r["part_iv"]["35"]), (900, 2600, 3500, 3500))
    def test_adjustment_exception(self):
        fx = {**BASE, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 30000, "qualified_dividends_and_cgd": 20000, "foreign_tax": 900}]}}}
        r = f.run(fx, 2025)
        self.assertEqual((r["adjustment_exception"], r["ready"]), ({"qualifies": False, "worksheet_needed": True}, False))
        r = f.run({**fx, "qdcg_worksheet": {"5": 70000, "23": 9200, "24": 9200}}, 2025)
        self.assertTrue(r["ready"])
        r = f.run({**BASE, "qdcg_worksheet": {"5": 197301, "23": 9000, "24": 9200}}, 2025)
        self.assertFalse(r["ready"])
        r = f.run({**fx, "qdcg_worksheet": {5: 70000, 23: 9000, 24: 9200}}, 2025)   # integer keys as tax-computation returns them
        self.assertEqual(r["adjustment_exception"]["worksheet_needed"], True)
    def test_refer_outs(self):
        r = f.run({**BASE, "prior_carryover": 1000}, 2025)   # a total without the year detail: ask for last year's Schedule B
        self.assertEqual((r["ready"], r["open_items"][0]["gap_id"]), (False, "form_1116_carryover_by_year"))
        for k in ("itemized", "foreign_losses", "form_2555", "qbi_deduction"):
            r = f.run({**BASE, k: 1000 if k in ("prior_carryover", "qbi_deduction") else True}, 2025)
            self.assertFalse(r["ready"], k); self.assertEqual(r["gives_lines"]["schedule_3.foreign_tax_credit"], 0)
        r = f.run({**BASE, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 1000, "foreign_tax": 400}]}}}, 2025)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1116_high_tax_kickout")
        r = f.run({**BASE, "interest_expense": 500, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 6000, "foreign_tax": 300}]}}}, 2025)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1116_line_4")
    def test_zero_taxable(self):
        r = f.run({**BASE, "form_1040_line_11b": 10000, "form_1040_line_14": 15750, "form_1040_line_16": 0}, 2025)
        self.assertEqual((r["forms"]["passive"]["18"], r["forms"]["passive"]["19"], r["part_iv"]["35"]), (0, "0", 0))
    def test_schedule_b_uses_oldest_first(self):
        # limit 1,300, current tax 900 -> excess limitation 400: 2015 100, 2016 250, then 50 of 2020
        r = f.run({**BASE, "carryovers": {"passive": {"by_year": {"2015": 100, "2016": 250, "2020": 300}}}}, 2025)
        L, b = r["forms"]["passive"], r["schedule_b"]["passive"]
        self.assertEqual((L["10"], L["11"], L["14"], L["23"], L["24"], L["excess_foreign_tax"]), (650, 1550, 1550, 1300, 1300, 0))
        self.assertEqual((b["columns"]["2015"]["4"], b["columns"]["2016"]["4"], b["columns"]["2020"]["4"], b["totals"]["4"]), (-100, -250, -50, -400))
        self.assertEqual((b["columns"]["2015"]["5"], r["carryover_out"]), (0, {"passive": {"2020": 250}}))
        self.assertEqual((r["part_iv"]["35"], r["ready"]), (1300, True))
    def test_schedule_b_excess_year(self):
        # tax 2,000 over a 1,300 limit: nothing used, the 10th preceding year (2015) expires, 700 generated
        fx = {**BASE, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 10000, "foreign_tax": 2000}]}},
              "carryovers": {"passive": {"by_year": {"2014": 50, "2015": 100, "2019": 200}}}}
        r = f.run(fx, 2025); b = r["schedule_b"]["passive"]
        self.assertEqual((r["forms"]["passive"]["10"], r["forms"]["passive"]["24"]), (300, 1300))
        self.assertEqual((b["totals"]["4"], b["columns"]["2015"]["5"], b["current_year"]), (0, -100, {"6": 700, "7": 0, "8": 700}))
        self.assertEqual(r["carryover_out"], {"passive": {"2019": 200, "2025": 700}})
        self.assertTrue(any("2014" in n for n in r["notes"]))
        fx["carryovers"]["passive"]["carryback"] = 200
        self.assertEqual(f.run(fx, 2025)["carryover_out"]["passive"]["2025"], 500)
    def test_carryover_without_current_income(self):
        r = f.run({**BASE, "carryovers": {"general": {"by_year": {"2023": 400}}}}, 2025)
        self.assertEqual((r["forms"]["general"]["1a"], r["forms"]["general"]["10"], r["forms"]["general"]["24"]), (0, 400, 0))
        self.assertEqual(r["carryover_out"]["general"], {"2023": 400})
    def test_form_2555_reduction(self):
        # UK wages 120,000, UK tax 30,000; Form 2555 excludes 100,000 (line 43 = line 45, no deductions)
        # line 12 = 30,000 x 100,000 / 120,000 = 25,000; line 1a = 20,000; line 3d = 120,000
        fx = {**BASE, "gross_income_all_sources": 130000, "form_1040_line_11b": 30000, "form_1040_line_14": 15750, "form_1040_line_16": 1600,
              "categories": {**BASE["categories"], "general": {"employee_compensation": True,
                             "items": [{"country": "UK", "person": "taxpayer", "gross_income": 120000, "foreign_tax": 30000}]}},
              "form_2555": {"taxpayer": {"27": 120000, "43": 100000, "44": 0, "45": 100000, "50": 0}}}
        r = f.run(fx, 2025); g = r["forms"]["general"]
        # 3f = 120,000/130,000 = 0.9231; 3g = 14,539; line 7 = 5,461; line 18 = 14,250; 19 = 0.3832; 21 = 613
        self.assertEqual((g["1a"], g["3d"], g["3f"], g["3g"], g["7"], g["12"], g["14"]), (20000, 120000, "0.9231", 14539, 5461, 25000, 5000))
        self.assertEqual((g["18"], g["19"], g["21"], g["24"], g["excess_foreign_tax"]), (14250, "0.3832", 613, 613, 4387))
        self.assertEqual(r["schedule_b"]["general"]["current_year"]["6"], 4387)
        self.assertTrue(r["ready"])
        fx["form_2555"]["taxpayer"]["44"] = 5000   # business deductions: ask for the total allocable deductions
        self.assertEqual(f.run(fx, 2025)["open_items"][0]["gap_id"], "form_1116_2555_deductions_taxpayer")
        fx["form_2555"]["taxpayer"].update({"45": 95000, "deductions_allocable_to_foreign_earned_income": 6000})
        self.assertEqual(f.run(fx, 2025)["forms"]["general"]["12"], 25000)   # 30,000 x 95,000 / 114,000
        fx["form_2555"]["taxpayer"]["50"] = 3000
        self.assertEqual(f.run(fx, 2025)["out_of_scope"][0]["item"], "form_1116_housing_deduction_taxpayer")
    def test_treaty_and_branch(self):
        fx = {**BASE, "treaty_resourced": [{"country": "UK", "items": [{"country": "UK", "gross_income": 5000, "foreign_tax": 300}]}],
              "categories": {**BASE["categories"], "foreign_branch": {"items": [{"country": "DE", "gross_income": 8000, "foreign_tax": 1000}]}}}
        r = f.run(fx, 2025)
        self.assertEqual(r["forms"]["treaty_resourced_UK"]["treaty_country"], "UK")
        self.assertEqual((r["part_iv"]["26"], r["part_iv"]["27"], r["part_iv"]["30"]), (r["forms"]["foreign_branch"]["24"], 900, 300))
        self.assertTrue(any("8833" in n for n in r["notes"]))
        r = f.run({**BASE, "treaty_resourced": [{"country": "UK", "citizen_resident_relief": True, "items": [{"gross_income": 5000, "foreign_tax": 750}]}]}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "form_1116_citizen_resident_worksheet")
    def test_citizen_resident_worksheet(self):
        # U.S. citizen living in the U.K.: U.S. dividends 10,000 (treaty rate 15%), U.S. interest 5,000 (exempt at source)
        # line 11 = 13,000 / 100,000 = 0.13; line 12 = 0.13 x 15,000 = 1,950; line 16 = 1,500; U.K. tax 3,375, U.K. credit 1,500
        # line 19 = 1,950 - 1,500 = 450; line 20c = 3,375 - 1,500 = 1,875; line 21 = 450
        cr = {"country": "UK", "category": "passive", "residence_tax_on_us_income": 3375, "residence_credit_for_us_tax": 1500,
              "items": [{"kind": "dividends", "gross": 10000, "us_tax_at_source": "treaty_rate", "treaty_rate": "0.15"},
                        {"kind": "interest", "gross": 5000, "us_tax_at_source": "exempt"}]}
        r = f.run({**BASE, "citizen_resident_credit": [cr]}, 2025)
        W = r["citizen_resident_worksheets"][0]
        self.assertEqual((W["country"], W["8_col_b"], W["11"], W["12"], W["14c"], W["16"], W["19"], W["20c"], W["21"]),
                         ("United Kingdom", 15000, "0.1300", 1950, 1500, 1500, 450, 1875, 450))
        # passive form: line 8 = 900 + 3,375; line 12 = 450; line 14 = 3,825; limit 1,300 -> 1,300; Part IV 32 = 1,300 + 450
        L = r["forms"]["passive"]
        self.assertEqual((L["8"], L["12"], L["14"], L["24"], L["excess_foreign_tax"]), (4275, 450, 3825, 1300, 2525))
        self.assertEqual((r["part_iv"]["32"], r["part_iv"]["35"], r["ready"]), (1750, 1750, True))
        self.assertTrue(any("8833 isn't needed" in n for n in r["notes"]))
        r = f.run({**BASE, "citizen_resident_credit": [{**cr, "residence_credit_for_us_tax": 1900}]}, 2025)   # U.K. credit above the source tax
        self.assertEqual(r["citizen_resident_worksheets"][0]["21"], 50)                                     # 1,950 - 1,900
        r = f.run({**BASE, "citizen_resident_credit": [{**cr, "country": "AU"}]}, 2025)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1116_citizen_resident_treaty_credit")
        r = f.run({**BASE, "citizen_resident_credit": [{**cr, "items": [{"kind": "dividends", "gross": 10000, "us_tax_at_source": "treaty_rate"}]}]}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "treaty_credit_rate")
    def test_2026_draft(self):
        r = f.run({**BASE, "carryovers": {"passive": {"by_year": {"2016": 100}}}}, 2026)
        self.assertEqual((r["rules_status"], r["forms"]["passive"]["10"], r["schedule_b"]["passive"]["columns"]["2016"]["4"]), ("draft", 100, -100))
if __name__ == "__main__": unittest.main()
