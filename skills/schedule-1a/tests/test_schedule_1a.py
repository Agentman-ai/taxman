import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_1a as s
class T(unittest.TestCase):
    def test_seniors_joint(self):
        r = s.run({"filing_status": "mfj", "agi": 107800, "taxpayer_dob": "1957-04-04", "spouse_dob": "1959-08-08"}, 2025)
        self.assertEqual(r["lines"]["38"], 12000)
        r = s.run({"filing_status": "mfj", "agi": 200000, "taxpayer_dob": "1957-04-04", "spouse_dob": "1962-01-01"}, 2025)
        self.assertEqual((r["lines"]["35"], r["lines"]["38"]), (3000, 3000))        # 6,000 - 6% of 50,000
        r = s.run({"filing_status": "single", "agi": 175000, "taxpayer_dob": "1950-01-01"}, 2025)
        self.assertEqual(r["lines"]["38"], 0)
    def test_birth_date_cutoff(self):
        self.assertEqual(s.run({"filing_status": "single", "agi": 1, "taxpayer_dob": "1961-01-01"}, 2025)["lines"]["38"], 6000)
        self.assertEqual(s.run({"filing_status": "single", "agi": 1, "taxpayer_dob": "1961-01-02"}, 2025)["lines"]["38"], 0)
    def test_mfs(self):
        r = s.run({"filing_status": "mfs", "agi": 17800, "taxpayer_dob": "1953-10-29", "qualified_overtime": 5000}, 2025)
        self.assertEqual(r["lines"]["38"], 0); self.assertEqual(len(r["notes"]), 2)
    def test_tips_overtime_car(self):
        r = s.run({"filing_status": "single", "agi": 160500, "qualified_tips": 30000, "tips_occupation_listed": True,
                   "qualified_overtime": 15000, "car_loan_interest": 12000}, 2025)
        L = r["lines"]
        self.assertEqual((L["13"], L["21"], L["30"]), (24000, 11500, 0))   # tips 25,000-10x100; ot 12,500-10x100; car 10,000-61x200<0
        r = s.run({"filing_status": "mfj", "agi": 100500, "car_loan_interest": 3000}, 2025)
        self.assertEqual(r["lines"]["30"], 3000)
        r = s.run({"filing_status": "single", "agi": 100001, "car_loan_interest": 3000}, 2025)
        self.assertEqual(r["lines"]["30"], 2800)                            # rounded up: 1 x 200
    def test_tips_need_occupation(self):
        self.assertFalse(s.run({"filing_status": "single", "agi": 1, "qualified_tips": 10}, 2025)["ready"])
if __name__ == "__main__": unittest.main()
