import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import form_5329 as m

class T(unittest.TestCase):
    def test_code_1_no_form_needed(self):
        r = m.run({"early": [{"amount": 20000}]}, 2025)
        self.assertEqual(r["tax"], 2000); self.assertFalse(r["required"]); self.assertTrue(r["schedule_2_line_8_no_form"])

    def test_exception_amount(self):
        r = m.run({"early": [{"amount": 15000, "exception_code": "08", "exception_amount": 5000}]}, 2025)
        self.assertEqual((r["lines"]["2"], r["lines"]["3"], r["lines"]["4"]), (5000, 10000, 1000)); self.assertTrue(r["required"])

    def test_simple_25(self):
        r = m.run({"early": [{"amount": 10000, "simple_first_two_years": True}, {"amount": 4000}]}, 2025)
        self.assertEqual(r["lines"]["4"], 2900); self.assertTrue(r["required"])

    def test_plan_only_exception_rejected_for_ira(self):
        r = m.run({"early": [{"amount": 10000, "exception_code": "01", "exception_amount": 10000, "is_ira": True}]}, 2025)
        self.assertEqual(r["lines"]["4"], 1000); self.assertFalse(r["ready"])

    def test_traditional_excess(self):
        r = m.run({"traditional": {"excess_2025": 2000, "value_dec31": 50000}}, 2025)
        self.assertEqual((r["lines"]["16"], r["lines"]["17"]), (2000, 120))

    def test_traditional_excess_limited_by_value(self):
        r = m.run({"traditional": {"excess_2025": 2000, "value_dec31": 1500}}, 2025)
        self.assertEqual(r["lines"]["17"], 90)

    def test_roth_partial_phaseout_excess(self):
        # (158,000-150,000)/15,000 = 0.533; 7,000 x 0.533 = 3,731; 7,000-3,731 = 3,269 -> 3,270; excess 3,730; 6% = 223.8
        r = m.run({"filing_status": "single", "roth": {"contributions": 7000, "base_limit": 7000, "magi": 158000, "value_dec31": 20000}}, 2025)
        self.assertEqual((r["lines"]["roth_limit"], r["lines"]["23"], r["lines"]["25"]), (3270, 3730, 224))

    def test_roth_above_range(self):
        r = m.run({"filing_status": "mfj", "roth": {"contributions": 7000, "base_limit": 7000, "magi": 250000, "value_dec31": 7100}}, 2025)
        self.assertEqual((r["lines"]["23"], r["lines"]["25"]), (7000, 420))

    def test_roth_under_range_no_form(self):
        r = m.run({"filing_status": "single", "roth": {"contributions": 7000, "base_limit": 7000, "magi": 100000}}, 2025)
        self.assertEqual(r["tax"], 0); self.assertFalse(r["required"])

    def test_roth_prior_excess_absorbed(self):
        # 2024 excess 1,000; 2025 contributed 5,000 of a 7,000 limit -> 2,000 room absorbs it
        r = m.run({"filing_status": "single", "roth": {"contributions": 5000, "base_limit": 7000, "magi": 90000, "prior_excess": 1000, "value_dec31": 30000}}, 2025)
        self.assertEqual((r["lines"]["19"], r["lines"]["22"], r["lines"]["25"]), (2000, 0, 0))

    def test_exception_12_whole_amount(self):
        r = m.run({"early": [{"amount": 5000, "exception_code": "12", "exception_amount": None}]}, 2025)
        self.assertEqual((r["lines"]["3"], r["tax"]), (0, 0)); self.assertTrue(r["required"])

    def test_code_j_needs_form(self):
        r = m.run({"early": [{"amount": 10000, "code_1_only": False}]}, 2025)
        self.assertEqual(r["tax"], 1000); self.assertTrue(r["required"])

    def test_hsa_excess_part_vii(self):
        r = m.run({"hsa": {"excess_2025": 200, "value_dec31": 9000}}, 2025)
        self.assertEqual((r["lines"]["47"], r["lines"]["48"], r["lines"]["49"], r["required"]), (200, 200, 12, True))

    def test_hsa_prior_excess_absorbed(self):
        # 2024 excess 500; 2025 contributions 300 under the limit absorb 300; 100 taxable distribution absorbs 100; 100 left
        r = m.run({"hsa": {"prior_excess": 500, "shortfall": 300, "taxable_distributions": 100, "value_dec31": 5000}}, 2025)
        self.assertEqual((r["lines"]["46"], r["lines"]["48"], r["lines"]["49"]), (100, 100, 6))

    def test_200_minimum(self):
        # 164,990: 14,990/15,000 = 0.999 -> 7,000 x 0.999 = 6,993; 7 -> 10 -> $200 minimum
        r = m.run({"filing_status": "single", "roth": {"contributions": 7000, "base_limit": 7000, "magi": 164990, "value_dec31": 9000}}, 2025)
        self.assertEqual(r["lines"]["roth_limit"], 200)

class TPub590A(unittest.TestCase):
    """Worked examples in Pub. 590-A (2025)."""
    def test_excess_contribution_6_percent(self):
        # 7,500 contributed, limit 7,000: 500 excess, not withdrawn by the due date -> line 16 500, line 17 30
        r = m.run({"traditional": {"excess_2025": 500, "value_dec31": 7511}}, 2025)
        self.assertEqual((r["lines"]["15"], r["lines"]["16"], r["lines"]["17"], r["tax"]), (500, 500, 30, 30))

    def test_roth_worksheet_2_2_illustrated(self):
        # single, 45, compensation 150,000, MAGI 151,000: 1,000 / 15,000 = 0.067; 7,000 x 0.067 = 469; 7,000 - 469 = 6,531 -> 6,540.
        # (The example's text says 6,530; its worksheet shows 6,540, which is what the round-up rule gives.)
        c = m.load_rules(2025)
        self.assertEqual(m.roth_limit(151000, "single", None, 7000, 0, c), 6540)

    def test_tom_jones_early_distribution(self):
        # Pub. 590-B: 3,000 early distribution, no exception: 10% = 300
        self.assertEqual(m.run({"early": [{"amount": 3000}]}, 2025)["tax"], 300)

if __name__ == "__main__":
    unittest.main()
