"""Worked by hand from the Form 6198 lines; the instructions print no example with figures."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calc"))
from form_6198 import run

class T(unittest.TestCase):
    def test_loss_within_amount_at_risk(self):
        r = run({"items": {"1": -8000}, "simplified": {"6": 10000, "7": 2000, "9": 1000}})
        L = r["lines"]
        self.assertEqual((L["5"], L["10b"], L["20"], L["21"], r["gives_lines"]["limited"]), (-8000, 11000, 11000, 8000, False))

    def test_loss_limited_and_split_by_item(self):
        # ordinary loss 9,000 and section 1231 loss 3,000 (line 5 -12,000); at risk 6,000: 3/4 and 1/4 allowed, the rest carried
        r = run({"items": {"1": -9000, "2b": -3000}, "simplified": {"6": 6000}})
        self.assertEqual((r["lines"]["21"], r["allowed_by_item"], r["gives_lines"]["carryover_to_2026"]),
                         (6000, {"1": 4500, "2b": 1500}, {"1": 4500, "2b": 1500}))

    def test_detailed_method_larger(self):
        # Part II 2,000; Part III prior 19b 7,000 + 1,000 - 500 = 7,500: line 20 7,500; loss 10,000 -> 7,500
        r = run({"items": {"1": -10000}, "simplified": {"6": 2000}, "detailed": {"15b": 7000, "16": 1000, "18": 500}})
        self.assertEqual((r["lines"]["19b"], r["lines"]["20"], r["lines"]["21"]), (7500, 7500, 7500))

    def test_prior_carryover_added(self):
        # 2024 disallowed 4,000 ordinary + 2025 loss 1,000 = 5,000 against 3,000 at risk
        r = run({"items": {"1": -1000}, "prior_disallowed": {"1": 4000}, "simplified": {"6": 3000}})
        self.assertEqual((r["lines"]["5"], r["lines"]["21"], r["gives_lines"]["carryover_to_2026"]), (-5000, 3000, {"1": 2000}))

    def test_below_zero_refers_out_and_missing_asks(self):
        r = run({"items": {"1": 500}, "simplified": {"6": 1000, "9": 3000}})
        self.assertEqual(r["out_of_scope"][0]["item"], "at_risk_below_zero")
        self.assertEqual(run({"items": {"1": -1}})["open_items"][0]["item"], "amount_at_risk")

    def test_k1_rental_losses_on_line_4(self):
        # K-1: box 1 ordinary loss 4,000 (line 1), box 2 rental real estate loss 10,000 and section 179 2,000 (line 4, 12,000);
        # line 5 -16,000 against 8,000 at risk: half allowed; line 4's 6,000 split 5,000 rental / 1,000 section 179
        r = run({"items": {"1": -4000}, "item_4_parts": {"rental_real_estate": 10000, "section_179": 2000}, "simplified": {"6": 8000}})
        self.assertEqual((r["lines"]["4"], r["lines"]["5"], r["lines"]["21"], r["allowed_by_item"]), (12000, -16000, 8000, {"1": 2000, "4": 6000}))
        self.assertEqual(r["allowed_by_part"], {"rental_real_estate": 5000, "section_179": 1000})
        # rental income on line 3 offsets: no limit, every part allowed in full
        r = run({"items": {"1": 6000, "3": 3000}, "item_4_parts": {"other_rental": 5000}, "simplified": {"6": 0}})
        self.assertEqual((r["lines"]["5"], r["allowed_by_part"]), (4000, {"other_rental": 5000}))

if __name__ == "__main__":
    unittest.main()
