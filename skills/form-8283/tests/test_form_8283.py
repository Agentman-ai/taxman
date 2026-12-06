import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8283 as m
C = m.load_rules(2025)
def run(*gifts): return m.run({"noncash_gifts": list(gifts)}, 2025)
FULL = {"date_contributed": "2025-06-01", "date_acquired": "2020-01-01", "how_acquired": "purchase", "fmv_method": "thrift shop value"}

class TPub526(unittest.TestCase):
    """Worked examples in Pub. 526 (2025)."""
    def test_used_car_sold_by_charity(self):
        # bought for 9,000; guide value 6,000; the charity sold it for 2,900: deduct 2,900 with Form 1098-C attached
        r = run({**FULL, "description": "2019 sedan", "kind": "vehicle", "fmv": 6000, "basis": 9000, "gross_proceeds": 2900, "acknowledgment_attached": True})
        self.assertEqual((r["items"][0]["deduction"], [s["group"] for s in r["section_a"]], r["ready"]), (2900, ["2019 sedan"], True))
        r = run({**FULL, "description": "2019 sedan", "kind": "vehicle", "fmv": 6000, "basis": 9000, "gross_proceeds": 2900})
        self.assertEqual((r["items"][0]["deduction"], r["ready"]), (0, False))      # no acknowledgment, no deduction
    def test_stock_held_5_months(self):
        # FMV 1,000, basis 800, held 5 months: the 200 would be short-term gain, so 800
        r = run({"description": "100 sh XYZ", "kind": "public_security", "fmv": 1000, "basis": 800, "date_acquired": "2025-01-10",
                 "date_contributed": "2025-06-10", "how_acquired": "purchase", "fmv_method": "market price"})
        self.assertEqual((r["items"][0]["deduction"], r["gives_lines"]["schedule_a.charitable_noncash"]), (800, 800))
    def test_coat_thrift_value(self):
        # bought for 300 three years ago; similar coats sell for 50: deduct 50 (no Form 8283 at 50)
        r = run({**FULL, "description": "wool coat", "kind": "clothing", "fmv": 50, "basis": 300})
        self.assertEqual((r["items"][0]["deduction"], r["required"]), (50, False))
    def test_vehicle_proceeds_500_or_less(self):
        # sold for 400 with FMV 1,200: the smaller of 500 or FMV
        r = run({**FULL, "description": "old truck", "kind": "vehicle", "fmv": 1200, "basis": 5000, "gross_proceeds": 400})
        self.assertEqual(r["items"][0]["deduction"], 500)
    def test_vehicle_exception_uses_fmv(self):
        r = run({**FULL, "description": "van", "kind": "vehicle", "fmv": 4000, "basis": 20000, "vehicle_exception": "significant intervening use", "acknowledgment_attached": True})
        self.assertEqual(r["items"][0]["deduction"], 4000)

class TSections(unittest.TestCase):
    def test_similar_items_grouped(self):
        # two clothing donations of 300 each: a 600 group over 500 -> Section A
        g = {**FULL, "kind": "clothing", "similar_group": "clothing", "basis": 1000}
        r = run({**g, "description": "bags of clothes (March)", "fmv": 300}, {**g, "description": "bags of clothes (Oct)", "fmv": 300})
        self.assertEqual((r["section_a"][0]["deduction"], r["required"], r["gives_lines"]["schedule_a.charitable_noncash"]), (600, True, 600))
    def test_section_b_needs_appraisal(self):
        r = run({**FULL, "description": "sofa set", "kind": "household", "fmv": 6000, "basis": 9000})
        self.assertEqual((r["section_b"][0]["deduction"], r["ready"]), (6000, False))
        r = run({**FULL, "description": "sofa set", "kind": "household", "fmv": 6000, "basis": 9000, "qualified_appraisal": True})
        self.assertTrue(r["ready"])
    def test_not_good_condition(self):
        r = run({**FULL, "description": "worn chair", "kind": "household", "fmv": 200, "basis": 900, "good_used_condition": False})
        self.assertEqual(r["items"][0]["deduction"], 0)
        r = run({**FULL, "description": "antique bed", "kind": "household", "fmv": 900, "basis": 300, "good_used_condition": False, "qualified_appraisal": True})
        self.assertEqual((r["items"][0]["deduction"], len(r["section_b"])), (900, 1))
    def test_appreciated_long_term_property_is_capital_gain_property(self):
        # stock held over a year worth 12,000 (basis 2,000): deducted at value, as capital gain property (30% limit in schedule-a)
        r = run({**FULL, "description": "200 sh ABC", "kind": "public_security", "fmv": 12000, "basis": 2000})
        g = r["gives_lines"]
        self.assertEqual((r["items"][0]["deduction"], r["section_a"][0]["deduction"], g["schedule_a.charitable_capital_gain_50"], g["schedule_a.charitable_noncash"], r["ready"]), (12000, 12000, 12000, 0, True))
        r = run({**FULL, "description": "200 sh ABC", "kind": "public_security", "fmv": 12000, "basis": 2000, "donee_private_foundation": True})
        self.assertEqual((r["gives_lines"]["schedule_a.charitable_capital_gain_other_orgs"], r["ready"]), (12000, True))
        r = run({**FULL, "description": "painting", "kind": "art", "fmv": 12000, "basis": 2000, "donee_private_foundation": True, "qualified_appraisal": True})
        self.assertEqual((r["items"][0]["deduction"], r["gives_lines"]["schedule_a.charity_special_gifts"], r["ready"]), (0, True, False))
    def test_missing_columns(self):
        r = run({"description": "laptop", "kind": "household", "fmv": 700, "date_contributed": "2025-06-01", "held_over_12_months": True})
        self.assertIn("basis", r["open_items"][0]["question"])

if __name__ == "__main__":
    unittest.main()
