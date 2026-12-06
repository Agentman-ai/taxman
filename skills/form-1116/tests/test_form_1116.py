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
        for k in ("itemized", "prior_carryover", "foreign_losses", "form_2555", "qbi_deduction"):
            r = f.run({**BASE, k: 1000 if k in ("prior_carryover", "qbi_deduction") else True}, 2025)
            self.assertFalse(r["ready"], k); self.assertEqual(r["gives_lines"]["schedule_3.foreign_tax_credit"], 0)
        r = f.run({**BASE, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 1000, "foreign_tax": 400}]}}}, 2025)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1116_high_tax_kickout")
        r = f.run({**BASE, "interest_expense": 500, "categories": {"passive": {"items": [{"country": "RIC", "gross_income": 6000, "foreign_tax": 300}]}}}, 2025)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1116_line_4")
    def test_zero_taxable(self):
        r = f.run({**BASE, "form_1040_line_11b": 10000, "form_1040_line_14": 15750, "form_1040_line_16": 0}, 2025)
        self.assertEqual((r["forms"]["passive"]["18"], r["forms"]["passive"]["19"], r["part_iv"]["35"]), (0, "0", 0))
if __name__ == "__main__": unittest.main()
