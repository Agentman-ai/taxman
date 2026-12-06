import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8880 as f
T1 = {"who": "taxpayer", "date_of_birth": "1990-01-01", "student": False}
class T(unittest.TestCase):
    def test_table_edges(self):
        c = f.load_rules(2025)
        self.assertEqual(str(f.rate(23750, "single", c)), "0.5"); self.assertEqual(str(f.rate(23751, "single", c)), "0.2")
        self.assertEqual(str(f.rate(39500, "single", c)), "0.1"); self.assertEqual(str(f.rate(39501, "single", c)), "0.0")
        self.assertEqual(str(f.rate(47500, "mfj", c)), "0.5"); self.assertEqual(str(f.rate(51000, "mfj", c)), "0.2")
        self.assertEqual(str(f.rate(79000, "mfj", c)), "0.1"); self.assertEqual(str(f.rate(79001, "mfj", c)), "0.0")
        self.assertEqual(str(f.rate(38250, "hoh", c)), "0.2"); self.assertEqual(str(f.rate(59251, "hoh", c)), "0.0")
    def test_single_half_rate(self):
        r = f.run({"filing_status": "single", "agi": 22000, "tax_line_18": 900, "people": [{**T1, "ira_and_able_contributions": 3000}]}, 2025)
        L = r["lines"]
        self.assertEqual((L["7"], L["9"], L["10"], L["11"], L["12"]), (2000, "0.5", 1000, 900, 900))
    def test_joint_distributions_both_columns(self):
        sp = {"who": "spouse", "date_of_birth": "1991-01-01", "student": False, "elective_deferrals": 1500, "distributions": 300}
        r = f.run({"filing_status": "mfj", "agi": 48000, "tax_line_18": 3000,
                   "people": [{**T1, "elective_deferrals": 2500, "distributions": 200}, sp]}, 2025)
        c = r["lines"]["columns"]
        self.assertEqual((c["taxpayer"]["4"], c["taxpayer"]["6"], c["spouse"]["4"], c["spouse"]["6"]), (500, 2000, 500, 1000))
        self.assertEqual((r["lines"]["7"], r["lines"]["9"], r["lines"]["12"]), (3000, "0.2", 600))
    def test_ineligible_people_and_limit(self):
        r = f.run({"filing_status": "single", "agi": 15000, "tax_line_18": 500, "people": [{**T1, "student": True, "ira_and_able_contributions": 1000}]}, 2025)
        self.assertEqual(r["lines"]["12"], 0)
        r = f.run({"filing_status": "single", "agi": 15000, "tax_line_18": 500, "people": [{**T1, "date_of_birth": "2008-01-02", "ira_and_able_contributions": 1000}]}, 2025)
        self.assertEqual(r["lines"]["12"], 0)
        r = f.run({"filing_status": "single", "agi": 15000, "tax_line_18": 500, "people": [{**T1, "date_of_birth": "2008-01-01", "ira_and_able_contributions": 1000}]}, 2025)
        self.assertEqual(r["lines"]["12"], 500)
        r = f.run({"filing_status": "single", "agi": 15000, "tax_line_18": 500, "schedule_3_lines_1_3_6d_6l": 500, "people": [{**T1, "ira_and_able_contributions": 1000}]}, 2025)
        self.assertEqual(r["lines"]["12"], 0)
    def test_gap_and_spouse_ignored_unless_joint(self):
        r = f.run({"filing_status": "single", "agi": 15000, "tax_line_18": 500, "people": [{"who": "taxpayer", "date_of_birth": "1990-01-01", "ira_and_able_contributions": 100}]}, 2025)
        self.assertEqual([g["gap_id"] for g in r["open_items"]], ["student_taxpayer"])
        r = f.run({"filing_status": "mfs", "agi": 15000, "tax_line_18": 500, "people": [{**T1}, {"who": "spouse", "date_of_birth": "1990-01-01", "student": False, "ira_and_able_contributions": 2000}]}, 2025)
        self.assertEqual(r["lines"]["7"], 0)
if __name__ == "__main__": unittest.main()
