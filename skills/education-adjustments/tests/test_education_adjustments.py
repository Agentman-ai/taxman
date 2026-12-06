import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import education_adjustments as m

def run(**kw):
    return m.run({"filing_status": "single", **kw}, 2025)

class T(unittest.TestCase):
    def test_educator_caps_per_person(self):
        r = run(filing_status="mfj", educators={"taxpayer": {"eligible_educator": True, "expenses": 450}, "spouse": {"eligible_educator": True, "expenses": 120}})
        self.assertEqual(r["lines"]["11"], 420)
        self.assertEqual(run(educators={"taxpayer": {"eligible_educator": False, "expenses": 450}})["lines"]["11"], 0)

    def test_student_loan_under_threshold(self):
        r = run(student_loan_interest=3100, total_income=60000)
        self.assertEqual(r["lines"]["21"], 2500)

    def test_student_loan_phaseout(self):
        # 92,500 - 85,000 = 7,500 / 15,000 = 0.500 -> 2,000 x 0.5 = 1,000 off
        r = run(student_loan_interest=2000, total_income=92500)
        self.assertEqual((r["student_loan_worksheet"]["7"], r["lines"]["21"]), ("0.500", 1000))

    def test_joint_phaseout_with_educator_and_other_adjustments(self):
        # 181,300 - (300 + 1,000) = 180,000; 10,000 / 30,000 = 0.333 -> 2,500 x 0.333 = 832.50 -> 833; 1,667
        r = m.run({"filing_status": "mfj", "student_loan_interest": 2500, "total_income": 181300, "schedule_1_other_adjustments": 1000,
                   "educators": {"taxpayer": {"eligible_educator": True, "expenses": 300}}}, 2025)
        self.assertEqual((r["student_loan_worksheet"]["4"], r["student_loan_worksheet"]["7"], r["lines"]["21"]), (180000, "0.333", 1667))

    def test_fully_phased_out(self):
        self.assertEqual(run(student_loan_interest=2500, total_income=100000)["lines"]["21"], 0)

    def test_mfs_and_dependent(self):
        self.assertEqual(run(filing_status="mfs", student_loan_interest=2500, total_income=40000)["lines"]["21"], 0)
        self.assertEqual(run(claimed_as_dependent=True, student_loan_interest=2500, total_income=20000)["lines"]["21"], 0)

    def test_foreign_exclusion_refers_out(self):
        self.assertFalse(run(student_loan_interest=1000, total_income=50000, foreign_or_pr_exclusion=True)["ready"])

class TPub970(unittest.TestCase):
    """Pub. 970 (2025), chapter 4, Figuring the Deduction: joint return, MAGI 185,000 (no other adjustments)."""
    def test_example_1_interest_800(self):
        # reduction 400; deduction 400
        r = m.run({"filing_status": "mfj", "student_loan_interest": 800, "total_income": 185000}, 2025)
        self.assertEqual((r["student_loan_worksheet"]["7"], r["lines"]["21"]), ("0.500", 400))

    def test_example_2_interest_2750(self):
        # limited to 2,500; reduction 1,250; deduction 1,250
        r = m.run({"filing_status": "mfj", "student_loan_interest": 2750, "total_income": 185000}, 2025)
        self.assertEqual(r["lines"]["21"], 1250)

    def test_can_you_claim_examples(self):
        # Example 1: 600 paid, not a dependent -> 600; Example 2: claimed as a dependent -> none
        self.assertEqual(run(student_loan_interest=600, total_income=40000)["lines"]["21"], 600)
        self.assertEqual(run(student_loan_interest=1100, total_income=20000, claimed_as_dependent=True)["lines"]["21"], 0)

if __name__ == "__main__":
    unittest.main()
