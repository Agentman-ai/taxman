import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import social_security_benefits as s
class T(unittest.TestCase):
    def test_ats8_none_taxable(self):
        r = s.run({"filing_status": "mfs", "lived_with_spouse": False, "net_benefits": [1000], "other_income": 17800}, 2025)
        self.assertEqual((r["worksheet"][5], r["lines"]["6b"], r["lines"]["6d"]), (18300, 0, True))
    def test_mfj_middle_band(self):
        # benefits 24,000; other 30,000 -> line 7 = 42,000; 9 = 10,000; 11 = 0; 12 = 10,000; 13 = 5,000; 14 = 5,000
        r = s.run({"filing_status": "mfj", "net_benefits": [14000, 10000], "other_income": 30000}, 2025)
        self.assertEqual(r["lines"]["6b"], 5000)
    def test_single_85pct_band(self):
        # benefits 30,000; other 60,000 -> 7 = 75,000; 9 = 50,000; 11 = 41,000; 13 = 4,500; 14 = 4,500; 15 = 34,850; 16 = 39,350; 17 = 25,500
        r = s.run({"filing_status": "single", "net_benefits": [30000], "other_income": 60000}, 2025)
        self.assertEqual(r["lines"]["6b"], 25500)
        r = s.run({"filing_status": "single", "net_benefits": [20000], "other_income": 22000, "tax_exempt_interest": 1000, "worksheet_adjustments": 500}, 2025)
        # 7 = 10,000+22,000+1,000-500 = 32,500; 9 = 7,500; 11 = 0; 13 = 3,750; 14 = 3,750
        self.assertEqual(r["lines"]["6b"], 3750)
    def test_mfs_lived_with(self):
        r = s.run({"filing_status": "mfs", "lived_with_spouse": True, "net_benefits": [10000], "other_income": 2000}, 2025)
        self.assertEqual(r["lines"]["6b"], 5950)   # 85% of 7,000
    def test_asks_and_refers(self):
        self.assertFalse(s.run({"filing_status": "mfs", "net_benefits": [10]}, 2025)["ready"])
        self.assertFalse(s.run({"filing_status": "single", "net_benefits": [10], "lump_sum_prior_year": True}, 2025)["ready"])
class TPub915(unittest.TestCase):
    """Worksheet 1 examples in Pub. 915 (2025). The skill's worksheet keys run one behind the 2025 worksheet's line numbers from line 5 on,
    because it has no line for excluded income (referred out): Pub line 6 = W[5], line 8 = W[7], line 18 = W[17], line 19 = taxable."""
    def test_example_1_single(self):
        r = s.run({"filing_status": "single", "net_benefits": [5980], "other_income": 28990}, 2025)
        W = r["worksheet"]
        self.assertEqual((W[2], W[5], W[9], W[13], W[14], W[17], r["lines"]["6b"]), (2990, 31980, 6980, 3490, 2990, 5083, 2990))
    def test_example_2_hopkins_none_taxable(self):
        r = s.run({"filing_status": "mfj", "net_benefits": [5600], "other_income": 29750, "worksheet_adjustments": 1000}, 2025)
        self.assertEqual((r["worksheet"][7], r["lines"]["6b"]), (31550, 0))
    def test_example_3_johnson(self):
        r = s.run({"filing_status": "mfj", "net_benefits": [10000], "other_income": 40500}, 2025)
        W = r["worksheet"]
        self.assertEqual((W[9], W[11], W[12], W[13], W[15], W[16], W[17], r["lines"]["6b"]), (13500, 1500, 12000, 6000, 1275, 6275, 8500, 6275))
    def test_example_4_mfs_lived_together(self):
        r = s.run({"filing_status": "mfs", "lived_with_spouse": True, "net_benefits": [4000], "other_income": 8000}, 2025)
        self.assertEqual((r["worksheet"][16], r["worksheet"][17], r["lines"]["6b"]), (8500, 3400, 3400))

if __name__ == "__main__": unittest.main()
