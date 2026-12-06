import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_b as b

class T(unittest.TestCase):
    def test_totals(self):
        r = b.run({"interest": [{"payer": "Bank A", "box1_interest": 800.40}, {"payer": "Treasury Direct", "box3_treasury_interest": 650, "box8_tax_exempt": 0},
                                {"payer": "Muni fund", "box8_tax_exempt": 400}],
                   "dividends": [{"payer": "Fund X", "box1a_ordinary": 3000, "box1b_qualified": 2500, "box2a_cap_gain_dist": 700, "box7_foreign_tax": 12, "box4_withheld": 0}]}, 2025)
        g = r["gives_lines"]
        self.assertEqual((r["lines"]["4"], r["lines"]["6"]), (1450, 3000))
        self.assertEqual((g["form_1040.tax_exempt_interest"], g["form_1040.qualified_dividends"], g["schedule_d.capital_gain_distributions"]), (400, 2500, 700))
        self.assertEqual(g["form_1040.treasury_interest_state_exempt"], 650)
        self.assertTrue(r["required"])               # dividends over $1,500
        self.assertEqual(r["open_items"][0]["requires"], "form-1116")
    def test_not_required_at_threshold(self):
        r = b.run({"interest": [{"payer": "Bank", "box1_interest": 1500}]}, 2025)
        self.assertFalse(r["required"])
        r = b.run({"interest": [{"payer": "Bank", "box1_interest": 1501}]}, 2025)
        self.assertTrue(r["required"])
    def test_foreign_account_forces_part_iii(self):
        r = b.run({"interest": [{"payer": "Bank", "box1_interest": 10}], "foreign_account": True}, 2025)
        self.assertTrue(r["required"]); self.assertFalse(r["ready"])
    def test_rate_worksheet_flag(self):
        r = b.run({"dividends": [{"payer": "REIT", "box1a_ordinary": 100, "box2a_cap_gain_dist": 50, "box2b_unrecaptured_1250": 20}]}, 2025)
        self.assertTrue(r["gives_lines"]["schedule_d.distributions_need_rate_worksheets"])
    def test_refers_out(self):
        self.assertFalse(b.run({"interest_adjustments": True}, 2025)["ready"])

if __name__ == "__main__":
    unittest.main()
