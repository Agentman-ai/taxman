import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8959 as f
class T(unittest.TestCase):
    def test_wages_over_threshold_with_withholding(self):
        # single, box 5 300,000; box 6 = 1.45% x 300,000 + 0.9% x 100,000 = 5,250
        r = f.run({"filing_status": "single", "medicare_wages": 300000, "medicare_tax_withheld": 5250}, 2025); L = r["lines"]
        self.assertEqual((L["6"], L["7"], L["18"], L["21"], L["22"], L["24"]), (100000, 900, 900, 4350, 900, 900))
    def test_joint_two_earners_no_withholding(self):
        # 180,000 + 150,000 = 330,000; 80,000 over 250,000 -> 720; neither employer withheld extra
        r = f.run({"filing_status": "mfj", "medicare_wages": 330000, "medicare_tax_withheld": 4785}, 2025)
        self.assertEqual((r["lines"]["7"], r["lines"]["22"], r["gives_lines"]["schedule_2.additional_medicare_tax"]), (720, 0, 720))
    def test_self_employment_threshold_reduced_by_wages(self):
        # wages 150,000; SE 110,820; threshold left 50,000; 60,820 x 0.9% = 547
        r = f.run({"filing_status": "single", "medicare_wages": 150000, "medicare_tax_withheld": 2175, "se_income": 110820}, 2025); L = r["lines"]
        self.assertEqual((L["7"], L["11"], L["12"], L["13"], L["18"]), (0, 50000, 60820, 547, 547))
        r = f.run({"filing_status": "single", "medicare_wages": 150000, "medicare_tax_withheld": 2175, "se_income": -5000}, 2025)
        self.assertEqual(r["lines"]["8"], 0)
        r = f.run({"filing_status": "mfs", "medicare_wages": 0, "se_income": 130000}, 2025)
        self.assertEqual(r["lines"]["13"], 45)
    def test_box5_question(self):
        r = f.run({"filing_status": "single", "medicare_wages": None, "wages_box1": 180000, "w2_earners": 1}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "8959_box5")
        r = f.run({"filing_status": "single", "medicare_wages": None, "wages_box1": 100000, "w2_earners": 1}, 2025)
        self.assertEqual((r["open_items"], r["required"]), ([], False))
        r = f.run({"filing_status": "single", "medicare_wages": 250000}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "8959_box6")
    def test_rrta_refers_out(self):
        self.assertFalse(f.run({"filing_status": "single", "medicare_wages": 0, "rrta_compensation": 210000}, 2025)["ready"])
    def test_lines_2_and_3(self):
        r = f.run({"filing_status": "single", "medicare_wages": 190000, "form_4137_line_6": 8000, "form_8919_line_6": 10000, "medicare_tax_withheld": 2755}, 2025)
        self.assertEqual((r["lines"]["4"], r["lines"]["6"], r["lines"]["7"], r["ready"]), (208000, 8000, 72, True))
if __name__ == "__main__": unittest.main()
