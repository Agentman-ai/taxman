import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8814 as m


def run(**ch):
    return m.run({"child": {"name": "Kid", "date_of_birth": "2019-03-01", **ch}}, 2025)


class TInstructions(unittest.TestCase):
    def test_fred(self):
        # 2025 Instructions for Form 8814, example: Fred, 6, ordinary dividends 2,190 (all qualified) and a 610 capital gain
        # distribution. Line 4 2,800; line 6 100; line 7 0.78; line 8 0.22; line 9 78; line 10 22.
        r = run(ordinary_dividends=2190, qualified_dividends=2190, capital_gain_distributions=610)
        L = r["lines"]
        self.assertEqual((L["4"], L["6"], L["9"], L["10"], L["11"], L["12"]), (2800, 100, 78, 22, 100, 0))
        self.assertEqual((r["gives_lines"]["form_1040.qualified_dividends"], r["gives_lines"]["schedule_d.line_13"]), (78, 22))
        self.assertEqual(L["15"], 135)                                           # line 14 1,450 is $1,350 or more

    def test_january_1_birthdays(self):
        # born January 1, 2007: 19 at the end of 2025 (only if a full-time student); January 1, 2002: 24, never
        self.assertFalse(run(date_of_birth="2007-01-01", taxable_interest=3000)["allowed"])
        self.assertTrue(run(date_of_birth="2007-01-01", full_time_student=True, taxable_interest=3000)["allowed"])
        self.assertFalse(run(date_of_birth="2002-01-01", full_time_student=True, taxable_interest=3000)["allowed"])


class TLines(unittest.TestCase):
    def test_small_amounts_and_limits(self):
        r = run(taxable_interest=2000)                                           # under 2,700: no line 12; tax 10% of 650
        self.assertEqual((r["lines"].get("12"), r["lines"]["15"]), (None, 65))
        self.assertEqual(run(taxable_interest=1200)["lines"]["15"], 0)
        r = run(taxable_interest=5000)                                           # interest only: line 11 0, line 12 2,300
        self.assertEqual((r["lines"]["11"], r["lines"]["12"], r["gives_lines"]["schedule_1.line_8z"]), (0, 2300, 2300))
        self.assertFalse(run(taxable_interest=13500)["allowed"])
        self.assertFalse(run(taxable_interest=3000, withholding=10)["allowed"])
        self.assertFalse(run(taxable_interest=3000, private_activity_bond_interest=50)["ready"])


if __name__ == "__main__":
    unittest.main()
