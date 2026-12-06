import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_c as c
class T(unittest.TestCase):
    def test_ats12(self):
        r = c.run({"name": "Energy Build", "materially_participates": True, "gross_receipts": 35235,
                   "expenses": {"15": 550, "17": 125, "8": 1000, "18": 2500, "27b": 6532, "22": 200}}, 2025)
        L = r["lines"]
        self.assertEqual((L["7"], L["28"], L["31"]), (35235, 10907, 24328)); self.assertTrue(r["ready"])
    def test_cogs_miles_meals(self):
        r = c.run({"materially_participates": True, "gross_receipts": 50000, "returns_allowances": 1000,
                   "cogs": {"beginning_inventory": 2000, "purchases": 10000, "ending_inventory": 3000},
                   "business_miles": 1000, "vehicle_records_written": True, "meals_full_cost": 801}, 2025)
        L = r["lines"]
        self.assertEqual((L["3"], L["4"], L["9"], L["24b"]), (49000, 9000, 700, 401))
        self.assertEqual(L["31"], 49000 - 9000 - 700 - 401)
    def test_loss_asks_at_risk(self):
        r = c.run({"materially_participates": True, "gross_receipts": 100, "expenses": {"18": 500}}, 2025)
        self.assertEqual(r["lines"]["31"], -400); self.assertFalse(r["ready"])
    def test_loss_limited_by_form_6198(self):
        b = {"materially_participates": True, "gross_receipts": 1000, "expenses": {"18": 9000}, "all_investment_at_risk": False}
        r = c.run(b, 2025)
        self.assertEqual((r["open_items"][0]["requires"], r["ready"]), ("form-6198", False))
        r = c.run({**b, "line_31_from_form_6198": 5000}, 2025)
        self.assertEqual((r["lines"]["31_before_6198"], r["lines"]["31"], r["gives_lines"]["schedule_se.nonfarm_profit"], r["ready"]), (-8000, -5000, -5000, True))
    def test_refer_out(self):
        self.assertFalse(c.run({"materially_participates": True, "expenses": {"13": 500}}, 2025)["ready"])
        self.assertFalse(c.run({"materially_participates": False, "gross_receipts": 5}, 2025)["ready"])
        self.assertFalse(c.run({"gross_receipts": 5}, 2025)["ready"])
    def test_bad_line(self):
        with self.assertRaises(ValueError): c.run({"expenses": {"99": 1}}, 2025)
    def test_line_30_from_form_8829(self):
        b = {"materially_participates": True, "gross_receipts": 30000, "expenses": {"18": 5000}, "home": {"method": "simplified"}}
        r = c.run(b, 2025)
        self.assertEqual((r["lines"]["29"], r["lines"]["30"], r["open_items"][0]["requires"], r["ready"]), (25000, 0, "form-8829", False))
        r = c.run({**b, "line_30_from_form_8829": 1500}, 2025)
        self.assertEqual((r["lines"]["30"], r["lines"]["31"], r["ready"]), (1500, 23500, True))
if __name__ == "__main__": unittest.main()
