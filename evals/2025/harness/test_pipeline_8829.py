"""Business use of home through the whole return: Form 8829 or the simplified method gives Schedule C line 30, and an
itemizer's business share of mortgage interest and real estate taxes comes off Schedule A. PolicyEngine-US takes
self-employment income as an input, so it checks the wiring (AGI, SE tax, QBI, itemized deductions); line 30 is by hand."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_simplified(self):
        # line 29 50,000; 250 sq ft x $5 = 1,250 on line 30; net profit 48,750
        r = run("single-home-office-simplified")
        self.assertIn("form-8829", r["skills_run"])
        self.assertEqual(r["values"]["schedule_1_additional_income"], 48750)
    def test_form_8829_itemizer(self):
        # 300 / 2,400 = 12.5%. Line 8 60,000; line 13 = (18,000 + 6,000) x 12.5% = 3,000; line 24 = 6,400 x 12.5% = 800;
        # depreciation (600,000 - 150,000) x 12.5% = 56,250 x 2.564% = 1,442; line 36 5,242; net profit 54,758.
        # Schedule A keeps the personal part: interest 15,750, real estate tax 5,250 (SALT 8,250); 34,000 itemized.
        r = run("mfj-home-office-8829-itemizer")
        self.assertEqual(r["values"]["schedule_1_additional_income"], 54758)
        self.assertEqual(r["values"]["deduction"], 34000)
class TNoncash(unittest.TestCase):
    def test_car_and_clothes(self):
        # car sold by the charity for 2,900 (Pub. 526 rule), clothing 350 + 250 = 600 (one group, Section A): line 12 3,500.
        # Itemized 15,000 SALT + 14,000 interest + 3,000 cash + 3,500 noncash = 35,500
        r = run("mfj-itemizer-noncash-car-and-clothes")
        self.assertIn("form-8283", r["skills_run"])
        self.assertEqual(r["values"]["deduction"], 35500)
class TWorksheet51(unittest.TestCase):
    def test_vacation_home_itemizer(self):
        # Worksheet 5-1 (F 0.75): Schedule E -3,300 (2a 6,000 + 2b 3,000 + 2d 300 against 6,000 rent; operating and depreciation carried);
        # Schedule A keeps the personal shares: interest 2,000, real estate tax 1,000 (SALT 13,000) + 20,000 cash = 35,000
        r = run("mfj-vacation-home-worksheet-5-1")
        self.assertEqual(r["schedule_e"]["lines"]["41"], -3300)
        self.assertEqual(r["values"]["deduction"], 35000)
if __name__ == "__main__": unittest.main()
