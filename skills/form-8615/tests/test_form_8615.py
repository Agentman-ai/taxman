import importlib.util, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
import form_8615 as m

# The tax comes from the caller; these tests use the tax-computation skill when it sits beside this one.
_p = os.path.join(HERE, "..", "..", "tax-computation", "calc", "tax_computation.py")
_spec = importlib.util.spec_from_file_location("tax_computation", _p)
tc = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tc)
TC = tc.load_rules(2025)


def tax(ti, qd, ncg, st):
    return tc.gains_worksheet(ti, qd, ncg, st, TC)[25] if (qd or ncg) else tc.tax_on(ti, st, TC)


PARENT = {"filing_status": "mfj", "taxable_income": 150000, "tax": tc.tax_on(150000, "mfj", TC)}


def run(child, **k):
    return m.run({"child": {"date_of_birth": "2013-05-01", **child}, "parent": PARENT, **k}, 2025, tax)


class TInstructions(unittest.TestCase):
    """Examples in the 2025 Instructions for Form 8615."""
    def test_amanda_unearned_income(self):
        # dividends 1,300 + interest 1,400 + gains 300 less losses 200; wages 2,100 (earned): unearned income 2,800
        r = run({"total_income": 4900, "earned_income": 2100, "agi": 4900, "taxable_income": 3300, "qualified_dividends": 1300})
        self.assertEqual(r["lines"]["1"], 2800)

    def test_roger_and_eleanor_line_2(self):
        r = run({"agi": 8000, "itemizes": True, "itemized_directly_connected": 300, "taxable_income": 7700})
        self.assertEqual(r["lines"]["2"], 2700)                                  # larger of 1,350 + 300 or 2,700
        r = run({"agi": 15900, "itemizes": True, "itemized_directly_connected": 1500, "taxable_income": 14400})
        self.assertEqual((r["lines"]["1"], r["lines"]["2"]), (15900, 2850))      # 16,000 less the 100 penalty; 1,350 + 1,500

    def test_persimmon_line_12b(self):
        # Sharon's line 5 3,000; Jerry 2,800 and Mike 3,200 on line 7: 6,000; line 12a 9,000; line 12b 0.333
        r = run({"agi": 5700, "taxable_income": 4350}, other_children_line_5=6000)
        self.assertEqual((r["lines"]["5"], r["lines"]["7"], r["lines"]["12a"], r["lines"]["12b"]), (3000, 6000, 9000, "0.333"))

    def test_who_must_file(self):
        self.assertFalse(run({"agi": 2700, "taxable_income": 1350})["required"])           # not more than 2,700
        r = m.run({"child": {"date_of_birth": "2008-01-01", "agi": 9000, "taxable_income": 7650, "earned_income_over_half_support": True},
                   "parent": PARENT}, 2025, tax)
        self.assertFalse(r["applies"])                                          # 18 (January 1) with earned income over half of support
        r = m.run({"child": {"date_of_birth": "2002-01-01", "full_time_student": True, "agi": 9000, "taxable_income": 7650},
                   "parent": PARENT}, 2025, tax)
        self.assertFalse(r["applies"])                                          # January 1, 2002: 24


class THandWorked(unittest.TestCase):
    def test_interest_only_child(self):
        # age 12, interest 10,000, standard deduction 1,350: taxable income 8,650. Line 5 7,300.
        # Line 9 - line 10 = tax(157,300) - tax(150,000) joint = 7,300 x 22% = 1,606.
        # Line 15: tax on 1,350 (single) 136; line 16 1,742; line 17: tax on 8,650 = 868; line 18 1,742.
        r = run({"agi": 10000, "taxable_income": 8650})
        L = r["lines"]
        self.assertEqual((L["3"], L["5"], L["8"], L["11"], L["13"], L["14"], L["15"], L["16"], L["17"], L["18"]),
                         (7300, 7300, 157300, 1606, 1606, 1350, 136, 1742, 868, 1742))
        self.assertEqual(r["gives_lines"]["form_1040.tax"], 1742)

    def test_line_5_worksheet_1_qualified_dividends(self):
        # dividends 10,000, all qualified; line 2 2,700 and lines 3 and 5 equal: Worksheet #1.
        # line 4 = 1.000; line 6 = 2,700; line 8 = 7,300 of qualified dividends on line 5.
        r = run({"agi": 10000, "taxable_income": 8650, "qualified_dividends": 10000})
        self.assertEqual((r["line_5_worksheet"]["#"], r["line_5_worksheet"]["8"], r["line_8_split"]["qualified_dividends"]), (1, 7300, 7300))
        # parent's 15% rate on 7,300 of qualified dividends: 1,095; child's 1,350 at 0%
        self.assertEqual((r["lines"]["11"], r["lines"]["15"], r["lines"]["17"], r["lines"]["18"]), (1095, 0, 0, 1095))

    def test_refer_out(self):
        self.assertFalse(run({"agi": 10000, "taxable_income": 8650, "has_28_or_1250_gain": True})["ready"])


if __name__ == "__main__":
    unittest.main()
