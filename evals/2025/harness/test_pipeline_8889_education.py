"""Form 8889 and Schedule 1 lines 11 and 21 end to end. Educator and student loan deductions also matched by PolicyEngine."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_hsa_employer_and_excess(self):
        # 4,300 - 1,500 employer = 2,800 deductible; 3,000 contributed -> 200 excess x 6% = 12 (Form 5329 Part VII)
        r = run("single-hsa-employer-excess")
        self.assertEqual((r["hsa_deduction"], r["values"]["agi"], r["form_5329"]["taxpayer"]["49"], r["values"]["other_taxes"]), (2800, 67200, 12, 12))
    def test_hsa_family_split_catch_up(self):
        # 8,550 split 4,275 each; the 58-year-old adds 1,000 on line 7
        r = run("mfj-hsa-family-55-catch-up")
        self.assertEqual((r["form_8889"]["taxpayer"]["8"], r["form_8889"]["spouse"]["8"], r["hsa_deduction"], r["values"]["agi"]), (5275, 4275, 9550, 120450))
    def test_hsa_nonqualified_distribution(self):
        r = run("single-hsa-nonqualified-distribution")
        self.assertEqual((r["form_8889"]["taxpayer"]["16"], r["values"]["agi"], r["schedule_2_line_18"]), (2000, 52000, 400))
    def test_student_loan_phaseout(self):
        r = run("single-student-loan-phaseout")
        self.assertEqual((r["student_loan_interest_deduction"], r["values"]["agi"]), (1000, 91500))
    def test_educators_and_student_loan(self):
        # 450 capped at 300 + 300 = 600; (181,300 - 600 - 170,000) / 30,000 = 0.357 -> 2,500 - 893 = 1,607
        r = run("mfj-educators-and-student-loan")
        self.assertEqual((r["educator_expenses"], r["student_loan_interest_deduction"], r["values"]["agi"]), (600, 1607, 179093))
if __name__ == "__main__": unittest.main()
