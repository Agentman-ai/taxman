import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import schedule_r as m

DIS = {"date_of_birth": "1975-06-01", "retired_permanently_totally_disabled": True, "taxable_disability_income": 16000,
       "reached_mandatory_retirement_age": False, "physician_statement": True}

class T(unittest.TestCase):
    def test_box_2_tax_limited(self):
        # line 12 = 5,000; (16,000 - 7,500) / 2 = 4,250; 750 x 15% = 113 (112.50 rounded); tax 25 limits it
        r = m.run({"filing_status": "single", "agi": 16000, "tax_line_18": 25, "people": {"taxpayer": DIS}}, 2025)
        L = r["lines"]
        self.assertEqual((r["box"], L["12"], L["17"], L["19"], L["20"], L["22"]), ("2", 5000, 4250, 750, 113, 25))

    def test_box_1_with_social_security(self):
        # 5,000 - (2,000 nontaxable SS + (12,000 - 7,500)/2 = 2,250) = 750 -> 113
        r = m.run({"filing_status": "single", "agi": 12000, "nontaxable_social_security": 2000, "tax_line_18": 500,
                   "people": {"taxpayer": {"date_of_birth": "1955-01-01"}}}, 2025)
        self.assertEqual((r["box"], r["lines"]["18"], r["lines"]["22"]), ("1", 4250, 113))

    def test_age_65_cutoff(self):
        self.assertEqual(m.run({"filing_status": "single", "agi": 0, "people": {"taxpayer": {"date_of_birth": "1961-01-01"}}}, 2025)["box"], "1")
        self.assertIsNone(m.run({"filing_status": "single", "agi": 0, "people": {"taxpayer": {"date_of_birth": "1961-01-02"}}}, 2025)["box"])

    def test_box_6(self):
        # line 10 7,500; line 11 = 5,000 + 4,000 = 9,000; line 12 7,500 (Schedule R instructions example)
        sp = {**DIS, "taxable_disability_income": 4000}
        r = m.run({"filing_status": "mfj", "agi": 14000, "tax_line_18": 1000,
                   "people": {"taxpayer": {"date_of_birth": "1958-01-01"}, "spouse": sp}}, 2025)
        L = r["lines"]
        self.assertEqual((r["box"], L["11"], L["12"], L["16"], L["17"], L["19"], L["20"]), ("6", 9000, 7500, 4000, 2000, 5500, 825))

    def test_boxes_3_4_5_7(self):
        old, young = {"date_of_birth": "1950-01-01"}, {"date_of_birth": "1980-01-01"}
        b = lambda t, s: m.run({"filing_status": "mfj", "agi": 0, "people": {"taxpayer": t, "spouse": s}}, 2025)["box"]
        self.assertEqual((b(old, old), b(DIS, young), b(DIS, DIS), b(old, young)), ("3", "4", "5", "7"))

    def test_mfs_needs_living_apart(self):
        p = {"taxpayer": {"date_of_birth": "1950-01-01"}}
        self.assertIsNone(m.run({"filing_status": "mfs", "agi": 0, "people": p}, 2025)["box"])
        self.assertEqual(m.run({"filing_status": "mfs", "agi": 0, "lived_apart_all_year": True, "people": p}, 2025)["lines"]["10"], 3750)

    def test_over_income_zero(self):
        r = m.run({"filing_status": "single", "agi": 17500, "tax_line_18": 1000, "people": {"taxpayer": {"date_of_birth": "1950-01-01"}}}, 2025)
        self.assertEqual((r["lines"]["19"], r["lines"]["22"]), (0, 0))

    def test_disabled_needs_disability_income_and_age_answer(self):
        self.assertIsNone(m.run({"filing_status": "single", "agi": 0, "people": {"taxpayer": {**DIS, "taxable_disability_income": 0}}}, 2025)["box"])
        r = m.run({"filing_status": "single", "agi": 0, "people": {"taxpayer": {**DIS, "reached_mandatory_retirement_age": None}}}, 2025)
        self.assertFalse(r["ready"])
        self.assertIsNone(m.run({"filing_status": "single", "agi": 0, "people": {"taxpayer": {**DIS, "reached_mandatory_retirement_age": True}}}, 2025)["box"])

    def test_credit_limit_subtracts_lines_1_2_6l(self):
        r = m.run({"filing_status": "single", "agi": 12000, "tax_line_18": 300, "schedule_3_lines_1_2_6l": 250,
                   "people": {"taxpayer": {"date_of_birth": "1955-01-01"}}}, 2025)
        self.assertEqual((r["lines"]["21"], r["lines"]["22"]), (50, 50))

class TPub524(unittest.TestCase):
    """Examples in Pub. 524 (the online edition is for 2023; the Schedule R amounts are fixed in the law and the same for 2025)."""
    def test_joint_66_and_64_no_credit(self):
        # 66 and 64 (not disabled), AGI 14,630, nontaxable benefits 3,200: line 12 5,000; 13c 3,200; 17 2,315; 18 5,515; 19 0
        r = m.run({"filing_status": "mfj", "agi": 14630, "tax_line_18": 500, "nontaxable_social_security": 3200,
                   "people": {"taxpayer": {"date_of_birth": "1959-03-01"}, "spouse": {"date_of_birth": "1961-03-01", "retired_permanently_totally_disabled": False}}}, 2025)
        L = r["lines"]
        self.assertEqual((L["12"], L["13c"], L["17"], L["18"], L["19"], r["gives_lines"]["schedule_3.elderly_disabled_credit"]), (5000, 3200, 2315, 5515, 0, 0))
    def test_jesse_disabled_single(self):
        # 58, disability pension 14,200, AGI 14,300, nontaxable benefits 700: 5,000; 4,100; 900; 15% = 135; limited to tax 46
        jesse = {**DIS, "date_of_birth": "1967-01-01", "taxable_disability_income": 14200}
        r = m.run({"filing_status": "single", "agi": 14300, "tax_line_18": 46, "nontaxable_social_security": 700, "people": {"taxpayer": jesse}}, 2025)
        L = r["lines"]
        self.assertEqual((L["12"], L["17"], L["18"], L["19"], L["20"], L["22"]), (5000, 3400, 4100, 900, 135, 46))
    def test_riley_and_parker_no_credit(self):
        # both disabled, disability pay 6,400 and 1,700 (line 12 7,500), AGI 27,850, nontaxable benefits 2,000: 2,000 + 8,925 > 7,500
        riley = {**DIS, "date_of_birth": "1972-01-01", "taxable_disability_income": 6400}
        parker = {**DIS, "date_of_birth": "1976-01-01", "taxable_disability_income": 1700}
        r = m.run({"filing_status": "mfj", "agi": 27850, "tax_line_18": 900, "nontaxable_social_security": 2000, "people": {"taxpayer": riley, "spouse": parker}}, 2025)
        L = r["lines"]
        self.assertEqual((L["12"], L["17"], L["18"], L["19"], r["gives_lines"]["schedule_3.elderly_disabled_credit"]), (7500, 8925, 10925, 0, 0))

if __name__ == "__main__":
    unittest.main()
