"""Schedule H through the whole return: Schedule 2 line 9 and Form 1040 total tax. PolicyEngine-US has no household
employment tax, so these amounts are worked by hand; AGI and the rest still match PolicyEngine."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_nanny(self):
        # 40,000 x 15.3% = 6,120 + FUTA 7,000 x 0.6% = 42 -> 6,162 on Schedule 2 line 9, inside line 21 and total tax
        r = run("mfj-nanny-schedule-h")
        H = r["schedule_h"]
        self.assertEqual((H["2"], H["4"], H["8"], H["16"], H["26"], r["schedule_2_line_9"]), (4960, 1160, 6120, 42, 6162, 6162))
        self.assertEqual(r["values"]["other_taxes"], 6162)
        self.assertIn("schedule-h", r["skills_run"])
    def test_student_sitter_and_cleaner(self):
        # neither reaches 2,800 counted for social security (the sitter is an under-18 student); Q3 3,600 >= 1,000 -> FUTA 5,400 x 0.6% = 32
        r = run("single-teen-sitter-and-cleaner-futa-only")
        H = r["schedule_h"]
        self.assertEqual((H["A"], H["B"], H["C"], H["25"], H["15"], H["26"], r["schedule_2_line_9"]), (False, False, True, 0, 5400, 32, 32))
if __name__ == "__main__": unittest.main()
