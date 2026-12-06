import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_4797 as m

def run(disps, **kw):
    return m.run({"dispositions": disps, **kw}, 2025)

BLDG = {"description": "Oak St house", "kind": "1250", "date_acquired": "2019-06-15", "date_sold": "2025-08-20", "sales_price": 360000,
        "cost_basis": 275000, "selling_expenses": 21600, "depreciation": 60000, "reported_on_1099s": True, "activity": "Oak St"}
LAND = {"description": "Oak St land", "kind": "land", "date_acquired": "2019-06-15", "date_sold": "2025-08-20", "sales_price": 90000,
        "cost_basis": 50000, "selling_expenses": 5400, "reported_on_1099s": True, "activity": "Oak St"}

class T(unittest.TestCase):
    def test_rental_sale_building_and_land(self):
        # building: 360,000 - (275,000 + 21,600 - 60,000) = 123,400 in Part III, no 1250 recapture (straight line)
        # land: 90,000 - 55,400 = 34,600 in Part I; line 7 = 158,000 to Schedule D; unrecaptured 1250 = min(60,000, 123,400)
        r = run([BLDG, LAND])
        col = r["part_iii"][0]["column"]
        self.assertEqual((col["23"], col["24"], col["26g"]), (236600, 123400, 0))
        L = r["lines"]
        self.assertEqual((L["1a"], L["2"], L["30"], L["31"], L["32"], L["6"], L["7"], L["17"]), (450000, 34600, 123400, 0, 123400, 123400, 158000, 0))
        self.assertEqual((r["gives_lines"]["schedule_d.line_11"], r["unrecaptured_1250_worksheet"]["9"]), (158000, 60000))
        self.assertEqual(r["gain_by_activity"], {"Oak St": 158000})

    def test_unrecaptured_limited_to_gain(self):
        r = run([{**BLDG, "sales_price": 250000}])
        # 250,000 - 236,600 = 13,400 gain; smaller of depreciation 60,000 and gain 13,400
        self.assertEqual((r["lines"]["7"], r["unrecaptured_1250_worksheet"]["9"]), (13400, 13400))

    def test_building_loss_goes_to_part_i(self):
        r = run([{**BLDG, "sales_price": 200000}])
        self.assertEqual((r["part_i"][0]["g"], r["lines"]["7"], r["lines"]["11"], r["lines"]["18b"], r["gives_lines"]["schedule_d.line_11"]), (-36600, -36600, -36600, -36600, 0))
        self.assertEqual(r["unrecaptured_1250_worksheet"], {})

    def test_1245_recapture(self):
        # appliances: 2,000 - (5,000 - 4,000) = 1,000 gain, all ordinary (25b) -> line 13, line 18b
        r = run([{"description": "Appliances", "kind": "1245", "date_acquired": "2020-01-10", "date_sold": "2025-08-20", "sales_price": 2000, "cost_basis": 5000, "depreciation": 4000}])
        L = r["lines"]
        self.assertEqual((r["part_iii"][0]["column"]["25b"], L["31"], L["32"], L["13"], L["18b"], L["7"]), (1000, 1000, 0, 1000, 1000, 0))

    def test_short_term_part_ii(self):
        r = run([{**BLDG, "date_acquired": "2024-09-01", "date_sold": "2025-08-20", "depreciation": 5000, "sales_price": 300000}])
        # 300,000 - (296,600 - 5,000) = 8,400 ordinary
        self.assertEqual((r["part_ii"][0]["g"], r["lines"]["10"], r["lines"]["18b"], r["lines"]["7"]), (8400, 8400, 8400, 0))

    def test_anniversary_is_not_more_than_one_year(self):
        self.assertFalse(m.held_more_than_one_year("2024-08-20", "2025-08-20"))
        self.assertTrue(m.held_more_than_one_year("2024-08-20", "2025-08-21"))

    def test_lookback_instructions_example(self):
        # Instructions, line 8: 2025 net section 1231 gain 2,000 with 7,000 nonrecaptured -> all 2,000 ordinary on line 12
        land = {**LAND, "sales_price": 57400}
        r = run([land], prior_1231_losses=7000)
        L = r["lines"]
        self.assertEqual((L["7"], L["8"], L["9"], L["12"], L["17"], r["gives_lines"]["schedule_d.line_11"]), (2000, 7000, 0, 2000, 2000, 0))
        r = run([{**LAND, "sales_price": 60400}], prior_1231_losses=1000)
        self.assertEqual((r["lines"]["9"], r["lines"]["12"], r["gives_lines"]["schedule_d.line_11"]), (4000, 1000, 4000))

    def test_refer_outs_and_questions(self):
        self.assertFalse(run([{**BLDG, "section_121": True}])["ready"])
        self.assertFalse(run([{**BLDG, "accelerated_depreciation": True}])["ready"])
        r = run([{**BLDG, "kind": None}])
        self.assertIn("4797_Oak St house_kind", [g["gap_id"] for g in r["open_items"]])

class TOpenAccount(unittest.TestCase):
    def test_open_account_repayment_is_part_ii_ordinary(self):
        # Form 7203 line 34 gain of 2,000 on open account debt: ordinary, Form 4797 Part II line 10, to Schedule 1 line 4 (line 18b)
        r = run([{"description": "Gamma Inc open account", "kind": "open_account_repayment", "date_acquired": "2023-01-01",
                  "date_sold": "2025-06-30", "sales_price": 2000, "cost_basis": 0}])
        self.assertEqual((r["lines"]["10"], r["lines"]["18b"], r["lines"]["7"]), (2000, 2000, 0))

class TForm6252(unittest.TestCase):
    def test_installment_lines(self):
        # Form 6252 line 26 for 1231 property to line 4; year-of-sale recapture (line 12) to line 13
        r = m.run({"dispositions": [], "form_6252_line_4": 333, "form_6252_recapture": 6000}, 2025)
        L = r["lines"]
        self.assertEqual((L["4"], L["7"], L["13"], L["18b"], r["gives_lines"]["schedule_d.line_11"], r["required"]), (333, 333, 6000, 6000, 333, True))

if __name__ == "__main__":
    unittest.main()
