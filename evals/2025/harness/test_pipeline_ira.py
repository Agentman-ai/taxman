"""IRA deduction, Form 8606 and Form 5329 end to end, checked by hand (IRA deduction also matched by PolicyEngine)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_backdoor_clean(self):
        # covered by a plan, MAGI 207,010 >= 89,000: no deduction, 7,000 nondeductible; 7,000/7,010 = 0.99857 -> 7,000 nontaxable, 10 taxable
        r = run("single-backdoor-roth-clean")
        self.assertEqual((r["ira_deduction"], r["form_8606"]["taxpayer"]["18"], r["values"]["ira_distributions"], r["values"]["ira_taxable"], r["values"]["agi"]), (0, 10, 7010, 10, 200010))
        self.assertEqual(r["refer_out"], [])
    def test_backdoor_pro_rata(self):
        # 63,000 pre-tax left at year end: 7,000/70,000 = 0.10000 -> only 700 of the 7,000 conversion is basis
        r = run("single-backdoor-roth-pro-rata")
        L = r["form_8606"]["taxpayer"]
        self.assertEqual((L["10"], L["11"], L["14"], L["18"], r["values"]["ira_taxable"]), ("0.10000", 700, 6300, 6300, 6300))
    def test_partial_deduction(self):
        # 89,000 - 84,000 = 5,000 x 70% = 3,500 deductible, 3,500 nondeductible carried as basis
        r = run("single-ira-deduction-partial")
        self.assertEqual((r["ira_deduction"], r["form_8606"]["taxpayer"]["14"], r["values"]["agi"]), (3500, 3500, 80500))
    def test_spousal(self):
        # spouse not covered, taxpayer covered: 246,000 - 240,000 = 6,000 x 70% = 4,200; spouse uses taxpayer's pay
        r = run("mfj-spousal-ira-spouse-covered")
        self.assertEqual((r["ira_deduction"], r["form_8606"]["spouse"]["1"]), (4200, 2800))
    def test_early_code_1_no_form(self):
        r = run("single-early-ira-distribution")
        self.assertEqual((r["schedule_2_line_8"], r["schedule_2_line_8_no_form"], r["values"]["other_taxes"]), (2000, True, 2000))
        self.assertNotIn("form-5329", r["skills_run"])
    def test_exception_and_simple(self):
        # (15,000 - 5,000 education) x 10% + 4,000 SIMPLE (first 2 years) x 25% = 1,000 + 1,000
        r = run("single-early-exception-and-simple")
        self.assertEqual((r["form_5329"]["taxpayer"]["2"], r["form_5329"]["taxpayer"]["4"], r["schedule_2_line_8_no_form"]), (5000, 2000, False))
    def test_excess_roth(self):
        # Worksheet 2-2: limit 3,270; excess 3,730 x 6% = 224
        r = run("single-excess-roth-contribution")
        self.assertEqual((r["form_5329"]["taxpayer"]["roth_limit"], r["form_5329"]["taxpayer"]["23"], r["schedule_2_line_8"]), (3270, 3730, 224))
    def test_early_roth(self):
        # 40,000 - 30,000 contributions = 10,000 earnings taxable (8606 line 25c), x 10% = 1,000
        r = run("mfj-early-roth-nonqualified")
        self.assertEqual((r["form_8606"]["taxpayer"]["25c"], r["values"]["ira_taxable"], r["form_5329"]["taxpayer"]["4"]), (10000, 10000, 1000))
    def test_conversion_with_phase_out_worksheet_1_1(self):
        # Pub 590-B Worksheet 1-1: (300 + 7,000) / (20,000 + 5,000) = 0.292 -> 1,460 nontaxable, 3,540 taxable;
        # MAGI 83,540 -> Worksheet 1-2: 5,460 x 70% = 3,822 -> 3,830 deductible; Form 8606 lines 13/17 1,460, 14 2,010, 18 3,540
        r = run("single-conversion-phaseout-worksheet-1-1")
        F = r["form_8606"]["taxpayer"]
        self.assertEqual((r["ira_deduction"], F["1"], F["13"], F["14"], F["17"], F["18"], r["values"]["ira_taxable"], r["values"]["agi"]), (3830, 3170, 1460, 2010, 1460, 3540, 3540, 79710))
    def test_prior_excess_deducted_worksheet_1_5(self):
        # Pub 590-A Worksheet 1-5: limit 7,000, 5,000 contributed, 1,000 excess left from 2024 -> 1,000 more deductible (6,000);
        # Form 5329 line 10 (unused limit 2,000) absorbs the 1,000, so no 6% tax
        r = run("single-prior-excess-deducted-worksheet-1-5")
        F = r["form_5329"]["taxpayer"]
        self.assertEqual((r["ira_deduction"], F["9"], F["13"], F["14"], F["17"], r["schedule_2_line_8"], r["values"]["agi"]), (6000, 1000, 2000, 0, 0, 0, 44000))
if __name__ == "__main__": unittest.main()
