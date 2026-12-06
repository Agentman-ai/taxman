import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import filing_status_dependents as f

C = f.load_rules(2025)

class T(unittest.TestCase):
    def test_basic(self):
        for st, amt in (("single", 15750), ("mfs", 15750), ("mfj", 31500), ("qss", 31500), ("hoh", 23625)):
            self.assertEqual(f.standard_deduction(st, 0, C)[0], amt)
    def test_matches_irs_chart(self):
        for st, row in C["chart_check"].items():
            if st == "source":
                continue
            for i, amt in enumerate(row, start=1):
                self.assertEqual(f.standard_deduction(st, i, C)[0], amt, (st, i))
    def test_dependent(self):
        self.assertEqual(f.standard_deduction("single", 0, C, True, 0)[0], 1350)
        self.assertEqual(f.standard_deduction("single", 0, C, True, 900)[0], 1350)
        self.assertEqual(f.standard_deduction("single", 0, C, True, 5000)[0], 5450)
        self.assertEqual(f.standard_deduction("single", 0, C, True, 40000)[0], 15750)
        self.assertEqual(f.standard_deduction("single", 1, C, True, 5000)[0], 7450)
    def test_zero_cases(self):
        self.assertEqual(f.standard_deduction("mfs", 0, C, spouse_itemizes_separately=True)[0], 0)
        self.assertEqual(f.standard_deduction("single", 0, C, dual_status=True)[0], 0)
    def test_age_cutoff(self):
        self.assertTrue(f.is_65_or_older("1961-01-01", C))
        self.assertFalse(f.is_65_or_older("1961-01-02", C))
    def test_run(self):
        r = f.run({"filing_status": "mfj", "taxpayer_date_of_birth": "1958-03-01", "spouse_date_of_birth": "1970-11-19", "spouse_blind": True}, 2025)
        self.assertEqual(r["values"]["boxes_checked"], 2)
        self.assertEqual(r["gives_lines"]["household.standard_deduction"], 34700)
        r = f.run({"filing_status": "hoh", "taxpayer_date_of_birth": "1980-01-01", "spouse_blind": True}, 2025)
        self.assertEqual(r["gives_lines"]["household.standard_deduction"], 23625)
    def test_unknown_year(self):
        with self.assertRaises(ValueError):
            f.run({"filing_status": "single"}, 2026)

if __name__ == "__main__":
    unittest.main()
