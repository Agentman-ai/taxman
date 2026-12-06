import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_8812 as s
class T(unittest.TestCase):
    def test_full_nonrefundable(self):
        r = s.run({"filing_status": "mfj", "agi": 120000, "ctc_children": 2, "other_dependents": 1, "tax_line_18": 9000, "earned_income": 120000}, 2025)
        self.assertEqual((r["lines"]["8"], r["gives_lines"]["form_1040.child_credits"], r["gives_lines"]["form_1040.additional_child_credit"]), (4900, 4900, 0))
    def test_refundable_part(self):
        # tax 1,000; 2 kids -> 4,400; nonrefundable 1,000; 16a 3,400; 16b 3,400; earned 20,000 -> 15% of 17,500 = 2,625
        r = s.run({"filing_status": "hoh", "agi": 20000, "ctc_children": 2, "tax_line_18": 1000, "earned_income": 20000}, 2025)
        self.assertEqual((r["gives_lines"]["form_1040.child_credits"], r["gives_lines"]["form_1040.additional_child_credit"]), (1000, 2625))
    def test_phaseout_rounds_up(self):
        r = s.run({"filing_status": "single", "agi": 210001, "ctc_children": 1, "tax_line_18": 50000}, 2025)
        self.assertEqual((r["lines"]["10"], r["lines"]["11"], r["lines"]["14"]), (11000, 550, 1650))
        r = s.run({"filing_status": "single", "agi": 250000, "other_dependents": 1, "tax_line_18": 50000}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.child_credits"], 0)
    def test_three_children(self):
        # 3 kids: 16b 5,100; tax 0; earned 10,000 -> 1,125; SS/Medicare withheld 765 -> larger is 1,125
        r = s.run({"filing_status": "hoh", "agi": 10000, "ctc_children": 3, "tax_line_18": 0, "earned_income": 10000, "ss_medicare_withheld": 765}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.additional_child_credit"], 1125)
        r = s.run({"filing_status": "hoh", "agi": 10000, "ctc_children": 3, "tax_line_18": 0, "earned_income": 10000, "ss_medicare_withheld": 3000}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.additional_child_credit"], 3000)
    def test_none(self):
        self.assertFalse(s.run({"filing_status": "single", "agi": 1}, 2025)["required"])
class T8862(unittest.TestCase):
    def test_gate(self):
        import schedule_8812 as m
        base = {"filing_status": "mfj", "agi": 100000, "ctc_children": 1, "tax_line_18": 9000, "prior_disallowance": True}
        self.assertEqual(m.run(base, 2025)["out_of_scope"][0]["item"], "form_8862_ctc")
        self.assertEqual(m.run({**base, "form_8862_allowed": False}, 2025)["gives_lines"]["form_1040.child_credits"], 0)
        self.assertEqual(m.run({**base, "form_8862_allowed": True}, 2025)["gives_lines"]["form_1040.child_credits"], 2200)
if __name__ == "__main__": unittest.main()
