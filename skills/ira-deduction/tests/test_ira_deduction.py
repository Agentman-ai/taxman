import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import ira_deduction as m

def run(status, people, lo, hi=None, **kw):
    return m.run({"filing_status": status, "people": people, "magi_low": lo, "magi_high": hi if hi is not None else lo, **kw}, 2025)

class T(unittest.TestCase):
    def test_not_covered_full(self):
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 60000, "traditional_contributions": 7000}}, 300000)
        self.assertEqual(r["lines"]["20"], 7000); self.assertEqual(r["people"]["taxpayer"]["nondeductible"], 0)

    def test_covered_above_range_nondeductible(self):
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 200000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 200000)
        self.assertEqual(r["lines"]["20"], 0); self.assertEqual(r["gives_lines"]["form_8606.taxpayer.line_1"], 7000)

    def test_single_partial(self):
        # 89,000 - 84,000 = 5,000 x 70% = 3,500
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 84000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 84000)
        self.assertEqual(r["lines"]["20"], 3500); self.assertEqual(r["people"]["taxpayer"]["nondeductible"], 3500)

    def test_joint_covered_partial_50_plus_rounds_up(self):
        # 146,000 - 136,123 = 9,877 x 40% = 3,950.8 -> 3,960
        r = run("mfj", {"taxpayer": {"date_of_birth": "1970-05-01", "compensation": 136123, "covered_by_workplace_plan": True, "traditional_contributions": 8000}}, 136123)
        self.assertEqual(r["lines"]["20"], 3960)

    def test_spouse_covered_range_and_spousal_comp(self):
        # spouse with no pay uses the other's compensation; 246,000 - 240,000 = 6,000 x 70% = 4,200
        r = run("mfj", {"taxpayer": {"date_of_birth": "1980-01-01", "compensation": 240000, "covered_by_workplace_plan": True},
                        "spouse": {"date_of_birth": "1980-01-01", "compensation": 0, "traditional_contributions": 7000}}, 240000)
        self.assertEqual(r["people"]["spouse"]["deduction"], 4200); self.assertEqual(r["people"]["spouse"]["nondeductible"], 2800)

    def test_minimum_200(self):
        # 89,000 - 88,900 = 100 x 70% = 70 -> $200 minimum
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 88900, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 88900)
        self.assertEqual(r["lines"]["20"], 200)

    def test_excess_over_compensation(self):
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 5000, "traditional_contributions": 7000}}, 5000)
        self.assertEqual(r["lines"]["20"], 5000); self.assertEqual(r["gives_lines"]["form_5329.taxpayer.line_15_excess"], 2000)

    def test_indeterminate_asks_for_worksheet_1_1(self):
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 80000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 80000, 95000)
        self.assertFalse(r["ready"]); self.assertEqual(r["open_items"][0]["gap_id"], "taxpayer_worksheet_1_1")

    def test_determinate_bounds_ok(self):
        r = run("single", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 150000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 150000, 157000)
        self.assertTrue(r["ready"]); self.assertEqual(r["lines"]["20"], 0)

    def test_mfs_lived_apart_is_single(self):
        r = run("mfs", {"taxpayer": {"date_of_birth": "1990-01-01", "compensation": 84000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 84000, lived_with_spouse=False)
        self.assertEqual(r["lines"]["20"], 3500)

class TWorksheet11(unittest.TestCase):
    def test_pub_590b_rose_green_worksheet(self):
        # Pub. 590-B (2025) Worksheet 1-1 (Rose Green): 300 + 2,000 = 2,300; 20,000 + 5,000 = 25,000; 0.092; 460; 4,540; 4,540; 0
        c = m.load_rules(2025)
        L = m.worksheet_1_1({"basis_prior": 300, "value_dec31": 20000, "conversions": 5000}, 2000, c)
        self.assertEqual((L[3], L[6], L[7], L[8], L[9], L[10], L[11]), (2300, 25000, "0.09200", 460, 4540, 4540, 0))

    def test_worksheet_settles_a_phase_out(self):
        # single, covered, wages 80,000, 7,000 contributed, basis 300, converts 5,000, year-end 20,000.
        # MAGI with the conversion at 0 is 80,000 and at full 85,000: the deductions differ, so Worksheet 1-1 decides.
        # Worksheet 1-1: (300 + 7,000) / 25,000 = 0.292 -> 1,460 nontaxable, 3,540 taxable; MAGI 83,540.
        # Worksheet 1-2: 89,000 - 83,540 = 5,460 x 0.70 = 3,822 -> 3,830 deductible, 3,170 nondeductible
        p = {"taxpayer": {"date_of_birth": "1985-01-01", "compensation": 80000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}
        base = {"filing_status": "single", "people": p, "magi_low": 80000, "magi_high": 85000}
        self.assertFalse(m.run(base, 2025)["ready"])
        r = m.run({**base, "worksheet_1_1": {"taxpayer": {"basis_prior": 300, "value_dec31": 20000, "conversions": 5000}}}, 2025)
        self.assertEqual((r["magi_worksheet_1_1"], r["people"]["taxpayer"]["deduction"], r["people"]["taxpayer"]["nondeductible"], r["ready"]), (83540, 3830, 3170, True))

class TPub590A(unittest.TestCase):
    """Worked examples in Pub. 590-A (2025), chapter 1."""
    def test_worksheet_1_2_example_1_rounding(self):
        # Example 1—Illustrated: joint, you covered (66,000), spouse not covered (51,500), MAGI 126,500, 7,000 each.
        # 146,000 - 126,500 = 19,500 x 35% = 6,825. The example shows 6,825, but line 4 says to round a result that isn't a
        # multiple of $10 up to the next one, so this follows the rule: 6,830 (170 nondeductible). Spouse: full 7,000.
        r = run("mfj", {"taxpayer": {"date_of_birth": "1986-01-01", "compensation": 66000, "covered_by_workplace_plan": True, "traditional_contributions": 7000},
                        "spouse": {"date_of_birth": "1986-01-01", "compensation": 51500, "traditional_contributions": 7000}}, 126500)
        P = r["people"]
        self.assertEqual((P["taxpayer"]["deduction"], P["taxpayer"]["nondeductible"], P["spouse"]["deduction"], r["lines"]["20"]), (6830, 170, 7000, 13830))

    def test_worksheet_1_2_example_2_spousal(self):
        # Example 2—Illustrated: joint, you covered (45,500), spouse no pay, MAGI 238,500, 7,000 each. Yours: 0 (MAGI over 146,000).
        # Spouse: 246,000 - 238,500 = 7,500 x 70% = 5,250; line 5 compensation 45,500 - 7,000 = 38,500; deduction 5,250, 1,750 nondeductible.
        r = run("mfj", {"taxpayer": {"date_of_birth": "1986-01-01", "compensation": 45500, "covered_by_workplace_plan": True, "traditional_contributions": 7000},
                        "spouse": {"date_of_birth": "1986-01-01", "compensation": 0, "traditional_contributions": 7000}}, 238500)
        P = r["people"]
        self.assertEqual((P["taxpayer"]["deduction"], P["taxpayer"]["nondeductible"], P["spouse"]["limit"], P["spouse"]["deduction"], P["spouse"]["nondeductible"]),
                         (0, 7000, 7000, 5250, 1750))
        self.assertEqual(m.compensation_limits({"taxpayer": {"compensation": 45500, "traditional_contributions": 7000}, "spouse": {"compensation": 0}}, "mfj")["spouse"], 38500)

    def test_covered_single_over_range(self):
        # single, 29, covered, salary 72,000, MAGI 90,000, 7,000 contributed: nothing deductible, 7,000 to Form 8606
        r = run("single", {"taxpayer": {"date_of_birth": "1996-01-01", "compensation": 72000, "covered_by_workplace_plan": True, "traditional_contributions": 7000}}, 90000)
        self.assertEqual((r["lines"]["20"], r["gives_lines"]["form_8606.taxpayer.line_1"]), (0, 7000))

    def test_contribution_limits(self):
        # Gina (34, 24,000): 7,000. Danny (student, 3,500): 3,500. Both 53, earning 3,800 and 48,000: 8,000 each jointly
        self.assertEqual(run("single", {"taxpayer": {"date_of_birth": "1991-01-01", "compensation": 24000, "traditional_contributions": 7000}}, 24000)["people"]["taxpayer"]["limit"], 7000)
        self.assertEqual(run("single", {"taxpayer": {"date_of_birth": "2004-01-01", "compensation": 3500, "traditional_contributions": 3500}}, 3500)["people"]["taxpayer"]["limit"], 3500)
        r = run("mfj", {"taxpayer": {"date_of_birth": "1972-01-01", "compensation": 3800, "traditional_contributions": 8000},
                        "spouse": {"date_of_birth": "1972-01-01", "compensation": 48000, "traditional_contributions": 8000}}, 51800)
        self.assertEqual((r["people"]["taxpayer"]["limit"], r["people"]["spouse"]["limit"], r["people"]["taxpayer"]["excess"]), (8000, 8000, 0))

    def test_excess_contribution_example(self):
        # single, 45, compensation 31,000, contributed 7,500: 500 excess (6% = 30 on Form 5329 line 17)
        r = run("single", {"taxpayer": {"date_of_birth": "1980-01-01", "compensation": 31000, "traditional_contributions": 7500}}, 31000)
        self.assertEqual((r["lines"]["20"], r["gives_lines"]["form_5329.taxpayer.line_15_excess"]), (7000, 500))

    def test_worksheet_1_5_prior_excess_deducted(self):
        # Worksheet 1-5: maximum deduction 1,500, contributed 1,100, 400 excess from 2024 still in the IRA: 400 more, total 1,500.
        # Modeled as single, covered, MAGI 86,860 (89,000 - 86,860 = 2,140 x 70% = 1,498 -> 1,500).
        r = run("single", {"taxpayer": {"date_of_birth": "1980-01-01", "compensation": 86860, "covered_by_workplace_plan": True,
                                        "traditional_contributions": 1100, "prior_excess": 400}}, 86860)
        P = r["people"]["taxpayer"]
        self.assertEqual((P["worksheet_1_5"][1], P["worksheet_1_5"][3], P["worksheet_1_5"][5], P["deduction"], P["nondeductible"]), (1500, 400, 400, 1500, 0))

if __name__ == "__main__":
    unittest.main()
