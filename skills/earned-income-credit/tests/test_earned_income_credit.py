import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import earned_income_credit as e
C = e.load_rules(2025)
class T(unittest.TestCase):
    def test_table_values(self):
        self.assertEqual(e.table_credit(1, 0, False, C), 2)          # first band midpoint 25 x 7.65%
        self.assertEqual(e.table_credit(75, 0, False, C), 6)
        self.assertEqual(e.table_credit(12730, 1, False, C), 4328)   # plateau
        self.assertEqual(e.table_credit(50434, 1, False, C), 0)
        self.assertEqual(e.table_credit(30000, 2, False, C), round(7152 - 0.2106 * (30025 - 23350)))
        self.assertEqual(e.table_credit(30000, 2, True, C), 7152)    # joint phaseout starts later
    def test_printed_2025_table_rows(self):
        # 2025 Form 1040 instructions, EIC Table (single/HOH 0,1,2,3 | MFJ 0,1,2,3)
        rows = {1: ((2, 9, 10, 11), (2, 9, 10, 11)), 50: ((6, 26, 30, 34), (6, 26, 30, 34)),
                8450: ((649, 2882, 3390, 3814), (649, 2882, 3390, 3814)), 8500: ((649, 2899, 3410, 3836), (649, 2899, 3410, 3836)),
                12700: ((488, 4328, 5090, 5726), (649, 4328, 5090, 5726)), 12750: ((484, 4328, 5110, 5749), (649, 4328, 5110, 5749)),
                17850: ((94, 4328, 7152, 8046), (638, 4328, 7152, 8046)), 17900: ((90, 4328, 7152, 8046), (634, 4328, 7152, 8046)),
                23300: ((0, 4328, 7152, 8046), (221, 4328, 7152, 8046)), 23350: ((0, 4324, 7147, 8041), (217, 4328, 7152, 8046)),
                30000: ((0, 3261, 5746, 6640), (0, 4328, 7152, 8046))}
        for amt, (single, joint) in rows.items():
            for k in range(4):
                self.assertEqual(e.table_credit(amt, k, False, C), single[k], (amt, k, "single"))
                self.assertEqual(e.table_credit(amt, k, True, C), joint[k], (amt, k, "mfj"))
    def test_run(self):
        r = e.run({"filing_status": "hoh", "agi": 20000, "earned_income": 20000, "qualifying_children_with_ssn": 2}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.earned_income_credit"], 7152)
        r = e.run({"filing_status": "single", "agi": 30000, "earned_income": 20000, "qualifying_children_with_ssn": 1}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.earned_income_credit"], e.table_credit(30000, 1, False, C))
    def test_eligibility(self):
        self.assertEqual(e.run({"filing_status": "single", "agi": 9000, "earned_income": 9000, "taxpayer_dob": "2003-01-01"}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 0)  # age 22
        self.assertEqual(e.run({"filing_status": "single", "agi": 9000, "earned_income": 9000, "taxpayer_dob": "1990-01-01"}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 649)
        self.assertEqual(e.run({"filing_status": "hoh", "agi": 9000, "earned_income": 9000, "investment_income": 12000, "qualifying_children_with_ssn": 1}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 0)
        self.assertEqual(e.run({"filing_status": "mfs", "agi": 9000, "earned_income": 9000, "qualifying_children_with_ssn": 1}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 0)
        self.assertGreater(e.run({"filing_status": "mfs", "agi": 9000, "earned_income": 9000, "qualifying_children_with_ssn": 1, "mfs_lived_apart_last_6_months": True}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 0)
        self.assertFalse(e.run({"filing_status": "single", "agi": 9000, "earned_income": 9000, "prior_disallowance": True}, 2025)["ready"])
class T8862(unittest.TestCase):
    def test_gate(self):
        import earned_income_credit as e
        base = {"filing_status": "single", "agi": 12000, "earned_income": 12000, "taxpayer_dob": "1995-01-01", "prior_disallowance": True}
        self.assertEqual(e.run(base, 2025)["out_of_scope"][0]["item"], "form_8862")
        self.assertEqual(e.run({**base, "form_8862_allowed": False}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 0)
        self.assertEqual(e.run({**base, "form_8862_allowed": True}, 2025)["gives_lines"]["form_1040.earned_income_credit"], 542)
class TPub596(unittest.TestCase):
    """Chapter 6 examples in Pub. 596 (2025)."""
    def test_cameron_and_jordan_grey(self):
        # joint, two children with SSNs, earned income 33,030, AGI 33,555, interest 525: table 6,614 on earned income,
        # 6,498 on AGI; the smaller, 6,498
        r = e.run({"filing_status": "mfj", "agi": 33555, "earned_income": 33030, "investment_income": 525, "qualifying_children_with_ssn": 2,
                   "taxpayer_dob": "1990-01-01", "spouse_dob": "1990-01-01"}, 2025)
        self.assertEqual((e.table_credit(33030, 2, True, C), e.table_credit(33555, 2, True, C), r["gives_lines"]["form_1040.earned_income_credit"]), (6614, 6498, 6498))
    def test_jamie_smith(self):
        # single, no children, wages 17,000, AGI 24,400: not less than 19,104, so no EIC
        r = e.run({"filing_status": "single", "agi": 24400, "earned_income": 17000, "investment_income": 0, "qualifying_children_with_ssn": 0,
                   "taxpayer_dob": "1960-06-01"}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.earned_income_credit"], 0)

if __name__ == "__main__": unittest.main()
