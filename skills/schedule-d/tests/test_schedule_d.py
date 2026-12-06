import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_d as d

C, _ = d.load_rules(2025)
def sale(**k):
    base = {"description": "100 sh XYZ", "reported_on": "1099-B", "basis_reported": True}
    base.update(k); return base

class Term(unittest.TestCase):
    def test_one_year_boundary(self):
        self.assertEqual(d.term("2024-03-01", "2025-03-01", C), "short")   # exactly one year
        self.assertEqual(d.term("2024-03-01", "2025-03-02", C), "long")
        self.assertEqual(d.term("INHERITED", "2025-01-05", C), "long")
        self.assertIsNone(d.term("VARIOUS", "2025-01-05", C))

class Boxes(unittest.TestCase):
    def test_all_twelve(self):
        cases = [("short", "1099-B", True, False, "A"), ("short", "1099-B", False, False, "B"), ("short", "none", None, False, "C"),
                 ("short", "1099-DA", True, False, "G"), ("short", "1099-DA", False, False, "H"), ("short", "none", None, True, "I"),
                 ("long", "1099-B", True, False, "D"), ("long", "1099-B", False, False, "E"), ("long", "none", None, False, "F"),
                 ("long", "1099-DA", True, False, "J"), ("long", "1099-DA", False, False, "K"), ("long", "none", None, True, "L")]
        for t, src, br, digital, box in cases:
            self.assertEqual(d.box_for({"reported_on": src, "basis_reported": br, "digital_asset": digital}, t, C)["box"], box)

class Run(unittest.TestCase):
    def test_mixed_year(self):
        r = d.run({"filing_status": "mfj", "capital_gain_distributions": 700, "sales": [
            sale(date_acquired="2025-01-10", date_sold="2025-06-01", proceeds=5000, basis=6000),                        # A, -1000, totals only
            sale(date_acquired="2025-02-01", date_sold="2025-07-01", proceeds=3000, basis=4000, wash_sale_disallowed=400),  # A with W: 8949
            sale(date_acquired="2020-05-01", date_sold="2025-05-01", proceeds=20000, basis=12000),                     # D, +8000
            sale(date_acquired="2019-01-01", date_sold="2025-08-01", proceeds=4000.40, basis=1000, basis_reported=False), # E, +3000
        ]}, 2025)
        L = r["lines"]
        self.assertEqual((L["1a"], L["1b"], L["7"]), (-1000, -600, -1600))
        self.assertEqual((L["8a"], L["9"], L["13"], L["15"]), (8000, 3000, 700, 11700))
        self.assertEqual(L["16"], 10100)
        self.assertEqual(r["gives_lines"]["schedule_d.net_capital_gain_for_tax"], 10100)   # min(11,700, 10,100)
        self.assertEqual([x["box"] + x["codes"] for x in r["form_8949"]], ["AW", "E"])
    def test_loss_limit_and_carryover(self):
        r = d.run({"filing_status": "single", "sales": [sale(date_acquired="2025-01-02", date_sold="2025-02-01", proceeds=1000, basis=9000),
                                                         sale(date_acquired="2020-01-02", date_sold="2025-02-01", proceeds=1000, basis=3000)]}, 2025)
        self.assertEqual((r["lines"]["7"], r["lines"]["15"], r["lines"]["16"], r["lines"]["21"]), (-8000, -2000, -10000, -3000))
        self.assertEqual(r["gives_lines"]["form_1040.capital_gain"], -3000)
        self.assertEqual(r["gives_lines"]["schedule_d.net_capital_gain_for_tax"], 0)
        co = d.carryover_out(50000, {"l7": -8000, "l15": -2000, "l21_positive": 3000})
        self.assertEqual((co["short_term_carryover"], co["long_term_carryover"]), (5000, 2000))   # short-term used first
        r = d.run({"filing_status": "mfs", "sales": [sale(date_acquired="2025-01-02", date_sold="2025-02-01", proceeds=0, basis=5000)]}, 2025)
        self.assertEqual(r["lines"]["21"], -1500)
    def test_carryover_when_taxable_income_negative(self):
        co = d.carryover_out(-4000, {"l7": -10000, "l15": 0, "l21_positive": 3000})
        self.assertEqual(co["short_term_carryover"], 10000)          # nothing used: income already below zero
    def test_carryover_in(self):
        r = d.run({"filing_status": "mfj", "short_term_carryover": 2500, "long_term_carryover": 1000,
                   "sales": [sale(date_acquired="2020-01-01", date_sold="2025-03-03", proceeds=10000, basis=4000)]}, 2025)
        self.assertEqual((r["lines"]["6"], r["lines"]["14"], r["lines"]["16"]), (-2500, -1000, 2500))
        self.assertEqual(r["gives_lines"]["schedule_d.net_capital_gain_for_tax"], 2500)
    def test_only_distributions(self):
        r = d.run({"filing_status": "single", "capital_gain_distributions": 900}, 2025)
        self.assertFalse(r["required"])
        self.assertEqual((r["gives_lines"]["form_1040.capital_gain"], r["gives_lines"]["form_1040.line_7b_no_schedule_d"]), (900, True))
    def test_gaps_and_refer_out(self):
        r = d.run({"filing_status": "single", "sales": [sale(date_acquired="VARIOUS", date_sold="2025-03-03", proceeds=1, basis=1),
                                                         sale(date_acquired="2020-01-01", date_sold="2025-03-03", proceeds=1, basis=None, basis_reported=False),
                                                         sale(date_acquired="2020-01-01", date_sold="2025-03-03", proceeds=1, basis=0, collectible=True)]}, 2025)
        self.assertEqual(len(r["open_items"]), 2); self.assertEqual(len(r["out_of_scope"]), 1); self.assertFalse(r["ready"])
        r = d.run({"filing_status": "single", "sales": [sale(date_acquired="VARIOUS", broker_term="long", date_sold="2025-03-03", proceeds=10, basis=1)]}, 2025)
        self.assertTrue(r["ready"]); self.assertEqual(r["lines"]["8a"], 9)

class TForm4797(unittest.TestCase):
    def test_4797_gain_and_unrecaptured_1250(self):
        # line 11 158,000 from Form 4797; worksheet line 9 60,000 -> line 19 60,000
        r = d.run({"filing_status": "single", "form_4797_gain": 158000, "unrecaptured_1250_ws_line_9": 60000}, 2025)
        L = r["lines"]
        self.assertEqual((L["11"], L["15"], L["16"], L["17"], L["19"]), (158000, 158000, 158000, "yes", 60000))
        self.assertEqual(r["gives_lines"]["schedule_d.line_19"], 60000)

    def test_unrecaptured_reduced_by_loss_carryover(self):
        # worksheet lines 15-17: a 70,000 long-term carryover takes 70,000 off; 60,000 - 70,000 -> 0
        r = d.run({"filing_status": "single", "form_4797_gain": 158000, "unrecaptured_1250_ws_line_9": 60000, "long_term_carryover": 70000}, 2025)
        self.assertEqual((r["unrecaptured_1250_worksheet"]["17"], r["lines"]["19"]), (70000, 0))
        r = d.run({"filing_status": "single", "form_4797_gain": 158000, "unrecaptured_1250_ws_line_9": 60000, "long_term_carryover": 20000}, 2025)
        self.assertEqual(r["lines"]["19"], 40000)

class TPub550(unittest.TestCase):
    """Pub. 550 (2025), chapter 4: Bob and Shelly, a 7,000 capital loss and taxable income of 26,000: 3,000 deducted, 4,000 carried to 2026.
    With a 2,000 loss: 2,000 deducted, nothing carried."""
    def test_bob_and_shelly(self):
        r = d.run({"filing_status": "mfj", "sales": [sale(date_acquired="2025-01-10", date_sold="2025-06-10", proceeds=3000, basis=10000)]}, 2025)
        g = r["gives_lines"]
        self.assertEqual(g["form_1040.capital_gain"], -3000)
        co = d.carryover_out(26000 + 3000 - 3000, {"l7": g["schedule_d.line_7"], "l15": g["schedule_d.line_15"], "l21_positive": g["schedule_d.line_21_positive"]})
        self.assertEqual((co["short_term_carryover"], co["long_term_carryover"]), (4000, 0))
        r = d.run({"filing_status": "mfj", "sales": [sale(date_acquired="2025-01-10", date_sold="2025-06-10", proceeds=8000, basis=10000)]}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.capital_gain"], -2000)

class Codes(unittest.TestCase):
    """Form 8949 columns (f) and (g): 2025 Instructions for Form 8949."""
    def test_example_4_incorrect_basis(self):
        # sold for 1,000, held 3 months; 1099-B shows basis 900 reported to the IRS, correct basis 100: (e) 900, (g) 800, (h) 900, code B
        rows, _, _ = d.classify([sale(date_acquired="2025-01-02", date_sold="2025-04-02", proceeds=1000, basis=900, correct_basis=100)], C)
        r = rows[0]
        self.assertEqual((r["box"], r["basis"], r["adjustment"], r["gain"], r["codes"], r["totals_only"]), ("A", 900, 800, 900, "B", False))
        # basis not reported to the IRS (box B): correct basis in (e), -0- in (g)
        rows, _, _ = d.classify([sale(date_acquired="2025-01-02", date_sold="2025-04-02", proceeds=1000, basis=900, correct_basis=100, basis_reported=False)], C)
        self.assertEqual((rows[0]["box"], rows[0]["basis"], rows[0]["adjustment"], rows[0]["gain"]), ("B", 100, 0, 900))

    def test_codes_e_l_n_o_t(self):
        rows, _, _ = d.classify([
            sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=6000, basis=2000, selling_expenses_not_reflected=1000),  # Example 3: (h) 3,000
            sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=500, basis=900, nondeductible_loss=400),
            sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=5000, basis=3000, nominee=True),
            sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=5000, basis=3000, other_adjustment=-250),
            sale(date_acquired="VARIOUS", date_sold="2025-04-02", proceeds=5000, basis=3000, broker_term="short", corrected_term="long")], C)
        self.assertEqual([(r["codes"], r["adjustment"], r["gain"]) for r in rows],
                         [("E", -1000, 3000), ("L", 400, 0), ("N", -2000, 0), ("O", -250, 1750), ("T", 0, 2000)])
        self.assertEqual(rows[4]["box"], "D")

    def test_market_discount_worksheet(self):
        # proceeds 10,000, basis 9,200: line 3 800; accrued market discount 300: line 5 300 ordinary (interest), (g) (300)
        r = d.run({"filing_status": "single", "sales": [sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=10000, basis=9200, accrued_market_discount=300)]}, 2025)
        row = r["form_8949"][0]
        self.assertEqual((row["codes"], row["adjustment"], row["gain"], r["gives_lines"]["schedule_b.market_discount_interest"]), ("D", -300, 500, 300))
        rows, _, _ = d.classify([sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=10000, basis=9200, accrued_market_discount=300,
                                      market_discount_included_currently=True)], C)
        self.assertEqual((rows[0]["adjustment"], rows[0]["market_discount_interest"]), (0, 0))

    def test_unsupported_code_refers_out(self):
        _, _, oos = d.classify([sale(date_acquired="2020-01-01", date_sold="2025-04-02", proceeds=1, basis=1, adjustment_codes=["H"])], C)
        self.assertTrue(oos)

    def test_form_6252_lines_4_and_11(self):
        r = d.run({"filing_status": "single", "form_6252_short": 800, "form_6252_long": 1000}, 2025)
        self.assertEqual((r["lines"]["4"], r["lines"]["11"], r["lines"]["16"]), (800, 1000, 1800))

    def test_form_6781_lines_4_and_11(self):
        r = d.run({"filing_status": "single", "form_6781_short": -1600, "form_6781_long": -2401}, 2025)
        self.assertEqual((r["lines"]["4"], r["lines"]["11"], r["lines"]["16"]), (-1600, -2401, -4001))


class WashSales(unittest.TestCase):
    """Pub. 550 (2025), Wash Sales examples."""
    def test_basic(self):
        # 100 shares bought for 1,000, sold for 750, 100 bought within 30 days for 800: 250 disallowed, new basis 1,050
        r = d.wash_sale({"shares": 100, "date_acquired": "2025-01-02", "date_sold": "2025-05-01", "proceeds": 750, "basis": 1000},
                        [{"date": "2025-05-20", "shares": 100, "cost": 800}])
        self.assertEqual((r["disallowed"], r["allowed_loss"], r["replacements"][0]["new_basis"]), (250, 0, 1050))
        self.assertEqual(r["replacements"][0]["holding_period_from"], "2025-01-21")   # the sold shares' 119 days carry over

    def test_fewer_shares_bought(self):
        # 100 M shares (5,000) sold January 3, 2025 for 4,000; 50 bought 12/13/2024 for 2,750 and 25 on 12/20/2024 for 1,125:
        # 750 of the 1,000 loss disallowed; new bases 3,250 and 1,375; 250 deductible
        r = d.wash_sale({"shares": 100, "date_acquired": "2024-09-20", "date_sold": "2025-01-03", "proceeds": 4000, "basis": 5000},
                        [{"date": "2024-12-13", "shares": 50, "cost": 2750}, {"date": "2024-12-20", "shares": 25, "cost": 1125}])
        self.assertEqual((r["disallowed"], r["allowed_loss"]), (750, 250))
        self.assertEqual([x["new_basis"] for x in r["replacements"]], [3250, 1375])

    def test_more_shares_bought(self):
        # sold 100 shares January 29, 2025 at a 1,000 loss; 50 bought on each of February 3-6: 500 to the February 3 and 4 lots
        r = d.wash_sale({"shares": 100, "date_acquired": "2024-09-16", "date_sold": "2025-01-29", "proceeds": 4000, "basis": 5000},
                        [{"date": f"2025-02-0{k}", "shares": 50, "cost": 2000} for k in (3, 4, 5, 6)])
        self.assertEqual((r["disallowed"], [(x["date"], x["basis_increase"]) for x in r["replacements"]]), (1000, [("2025-02-03", 500), ("2025-02-04", 500)]))

    def test_ira_purchase(self):
        # shares bought in an IRA within 30 days: the loss is disallowed and not added to any basis
        r = d.wash_sale({"shares": 100, "date_acquired": "2024-01-02", "date_sold": "2025-05-01", "proceeds": 750, "basis": 1000},
                        [{"date": "2025-05-02", "shares": 100, "cost": 760, "ira": True}])
        self.assertEqual((r["disallowed"], r["replacements"][0]["basis_increase"]), (250, 0))

if __name__ == "__main__":
    unittest.main()
