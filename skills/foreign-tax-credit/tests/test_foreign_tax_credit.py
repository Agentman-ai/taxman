import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import foreign_tax_credit as f
DIV = {"source": "1099-DIV", "payer": "Fund", "foreign_tax": 180}
class T(unittest.TestCase):
    def test_election(self):
        r = f.run({"filing_status": "single", "items": [DIV, {"source": "1099-INT", "foreign_tax": 40}], "holding_period_met": True, "form_1040_line_16": 5000}, 2025)
        self.assertEqual((r["method"], r["gives_lines"]["schedule_3.foreign_tax_credit"], r["ready"]), ("election_no_1116", 220, True))
    def test_limited_by_regular_tax(self):
        r = f.run({"filing_status": "single", "items": [DIV], "holding_period_met": True, "form_1040_line_16": 100}, 2025)
        self.assertEqual(r["lines"]["1"], 100)
    def test_over_limit_needs_1116(self):
        r = f.run({"filing_status": "single", "items": [{**DIV, "foreign_tax": 301}], "holding_period_met": True, "form_1040_line_16": 5000}, 2025)
        self.assertEqual((r["method"], r["ready"], r["out_of_scope"], r["lines"].get("1")), ("form_1116", True, [], None))
        self.assertEqual(f.run({"filing_status": "single", "items": [DIV], "use_form_1116": True, "holding_period_met": True, "form_1040_line_16": 5000}, 2025)["method"], "form_1116")
        r = f.run({"filing_status": "mfj", "items": [{**DIV, "foreign_tax": 600}], "holding_period_met": True, "form_1040_line_16": 5000}, 2025)
        self.assertEqual(r["lines"]["1"], 600)
    def test_k1_and_nonpassive(self):
        self.assertEqual(f.run({"filing_status": "single", "items": [{"source": "K-1", "foreign_tax": 50}], "holding_period_met": True, "form_1040_line_16": 5000}, 2025)["method"], "form_1116")
        self.assertEqual(f.run({"filing_status": "single", "items": [DIV], "all_foreign_income_passive": False, "holding_period_met": True, "form_1040_line_16": 5000}, 2025)["method"], "form_1116")
    def test_holding_period_and_deduction(self):
        r = f.run({"filing_status": "single", "items": [DIV], "form_1040_line_16": 5000}, 2025)
        self.assertEqual(([g["gap_id"] for g in r["open_items"]], r["lines"]["1"]), (["foreign_tax_holding_period"], 180))
        self.assertEqual(f.run({"filing_status": "single", "items": [DIV], "holding_period_met": False, "form_1040_line_16": 5000}, 2025)["lines"]["1"], 0)
        r = f.run({"filing_status": "single", "items": [DIV], "deduct_on_schedule_a": True}, 2025)
        self.assertEqual(r["gives_lines"], {"schedule_3.foreign_tax_credit": 0, "schedule_a.foreign_income_tax": 180})
    def test_none(self):
        self.assertFalse(f.run({"filing_status": "single", "items": []}, 2025)["required"])
if __name__ == "__main__": unittest.main()
