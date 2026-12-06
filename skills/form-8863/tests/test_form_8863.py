import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8863 as f
STU = {"name": "Student", "relationship": "dependent", "tuition_and_fees_paid": 6000, "half_time_in_degree_program": True,
       "received_1098t": True, "institution": {"name": "College", "ein": "00-0000000"}}
class T(unittest.TestCase):
    def test_full_aotc(self):
        r = f.run({"filing_status": "mfj", "magi": 120000, "students": [STU], "tax_line_18": 9000}, 2025)
        L = r["lines"]
        self.assertEqual((L["part_iii"][0]["30"], L["1"], L["6"], L["7"], L["8"], L["9"], L["19"]), (2500, 2500, "1.000", 2500, 1000, 1500, 1500))
        self.assertEqual(r["gives_lines"], {"form_1040.american_opportunity_credit": 1000, "schedule_3.education_credits": 1500})
    def test_partial_expenses_and_assistance(self):
        s = {**STU, "tuition_and_fees_paid": 3000, "course_materials_paid": 400, "tax_free_assistance": 1000}
        p = f.run({"filing_status": "single", "magi": 40000, "students": [s], "tax_line_18": 3000}, 2025)["lines"]["part_iii"][0]
        self.assertEqual((p["27"], p["28"], p["29"], p["30"]), (2400, 400, 100, 2100))
        s2 = {**STU, "tuition_and_fees_paid": 1500}
        self.assertEqual(f.run({"filing_status": "single", "magi": 40000, "students": [s2], "tax_line_18": 3000}, 2025)["lines"]["part_iii"][0]["30"], 1500)
    def test_phaseout(self):
        L = f.run({"filing_status": "single", "magi": 85000, "students": [STU], "tax_line_18": 9000}, 2025)["lines"]
        self.assertEqual((L["4"], L["6"], L["7"], L["8"], L["19"]), (5000, "0.500", 1250, 500, 750))
        L = f.run({"filing_status": "mfj", "magi": 173333, "students": [STU], "tax_line_18": 9000}, 2025)["lines"]
        self.assertEqual(L["6"], "0.333")
        self.assertEqual(f.run({"filing_status": "single", "magi": 90000, "students": [STU], "tax_line_18": 9000}, 2025)["lines"]["7"], 0)
    def test_llc(self):
        s = {**STU, "relationship": "self", "half_time_in_degree_program": False, "tuition_and_fees_paid": 12000, "course_materials_paid": 500}
        r = f.run({"filing_status": "single", "magi": 50000, "students": [s], "tax_line_18": 5000}, 2025)
        L = r["lines"]
        self.assertEqual((L["part_iii"][0]["31"], L["11"], L["12"], L["18"], L["19"], L["8"]), (12000, 10000, 2000, 2000, 2000, 0))
        self.assertTrue(L["part_iii"][0]["aotc_not_allowed_because"].startswith("Not enrolled"))
    def test_two_students_aotc_and_llc_and_tax_limit(self):
        grad = {**STU, "name": "Grad", "completed_first_4_years": True, "tuition_and_fees_paid": 5000}
        r = f.run({"filing_status": "mfj", "magi": 150000, "students": [STU, grad], "tax_line_18": 1800, "schedule_3_lines_1_2_6d_6l": 600}, 2025)
        L = r["lines"]
        self.assertEqual((L["1"], L["8"], L["9"], L["18"]), (2500, 1000, 1500, 1000))
        self.assertEqual(L["credit_limit_worksheet"]["3"], 2500)
        self.assertEqual(L["19"], 1200)
    def test_under_24_restriction(self):
        base = {"filing_status": "single", "magi": 20000, "tax_line_18": 500, "taxpayer_date_of_birth": "2004-05-05",
                "students": [{**STU, "relationship": "self"}]}
        r = f.run({**base, "parent_alive_end_of_year": True, "earned_income_less_than_half_of_support": True, "taxpayer_full_time_student": True}, 2025)
        self.assertEqual((r["lines"]["7_box_checked"], r["lines"]["8"], r["lines"]["9"], r["lines"]["19"]), (True, 0, 2500, 500))
        r = f.run({**base, "parent_alive_end_of_year": True, "earned_income_less_than_half_of_support": False, "taxpayer_full_time_student": True}, 2025)
        self.assertEqual(r["lines"]["8"], 1000)
        r = f.run(base, 2025)
        self.assertEqual((r["lines"]["8"], r["ready"]), (0, False))
        r = f.run({**base, "filing_status": "mfj"}, 2025)
        self.assertEqual(r["lines"]["8"], 1000)
    def test_not_eligible(self):
        self.assertEqual(f.run({"filing_status": "mfs", "magi": 50000, "students": [STU], "tax_line_18": 9000}, 2025)["gives_lines"]["form_1040.american_opportunity_credit"], 0)
        r = f.run({"filing_status": "single", "magi": 30000, "taxpayer_claimed_as_dependent": True, "students": [STU], "tax_line_18": 9000}, 2025)
        self.assertEqual(r["gives_lines"]["schedule_3.education_credits"], 0)
    def test_four_prior_years_and_gaps(self):
        r = f.run({"filing_status": "single", "magi": 30000, "students": [{**STU, "aotc_claimed_prior_years": 4}], "tax_line_18": 9000}, 2025)
        self.assertIn("31", r["lines"]["part_iii"][0])
        r = f.run({"filing_status": "single", "magi": 30000, "taxpayer_date_of_birth": "1980-01-01", "students": [{**STU, "institution": {}, "received_1098t": False}], "tax_line_18": 9000}, 2025)
        self.assertEqual({g["gap_id"] for g in r["open_items"]}, {"institution_ein", "form_1098t"})
class T8862(unittest.TestCase):
    def test_gate(self):
        base = {"filing_status": "mfj", "magi": 100000, "students": [STU], "tax_line_18": 9000, "aotc_prior_disallowance": True}
        self.assertFalse(f.run(base, 2025)["ready"])
        r = f.run({**base, "form_8862_allowed": True, "form_8862_blocked_students": ["Student"]}, 2025)
        self.assertEqual((r["lines"]["1"], r["lines"]["10"], r["lines"]["19"]), (0, 6000, 1200))
        r = f.run({**base, "form_8862_allowed": True}, 2025)
        self.assertEqual(r["lines"]["1"], 2500)
class TPub970(unittest.TestCase):
    """Worked examples in Pub. 970 (2025), chapters 2 and 3."""
    SELF = {**STU, "relationship": "self"}
    def g(self, r): return r["gives_lines"]["form_1040.american_opportunity_credit"], r["gives_lines"]["schedule_3.education_credits"]
    def test_bill_examples(self):
        # Bill, 28, single, 5,600 of qualified expenses. Ex. 1 (MAGI 39,250, tax 2,585): credit 2,500 (1,000 refundable, 1,500 nonrefundable).
        # Ex. 2 (5,600 scholarship excluded): no credit. Ex. 3 (4,000 of it included, MAGI 43,250, tax 3,065): 4,000 of expenses, credit 2,500.
        s = {**self.SELF, "tuition_and_fees_paid": 5600}
        self.assertEqual(self.g(f.run({"filing_status": "single", "magi": 39250, "students": [s], "tax_line_18": 2585}, 2025)), (1000, 1500))
        self.assertEqual(self.g(f.run({"filing_status": "single", "magi": 39250, "students": [{**s, "tax_free_assistance": 5600}], "tax_line_18": 2585}, 2025)), (0, 0))
        r = f.run({"filing_status": "single", "magi": 43250, "students": [{**s, "tax_free_assistance": 1600}], "tax_line_18": 3065}, 2025)
        self.assertEqual((r["lines"]["part_iii"][0]["27"], self.g(r)), (4000, (1000, 1500)))
    def test_jane_four_ways(self):
        # Jane, 28, head of household, 6,000 of qualified expenses and a 5,500 scholarship, four ways of treating it:
        # (excluded / all included / 3,500 included / 1,500 included) -> expenses 500 / 6,000 / 4,000 / 2,000, tax before credits 51 / 603 / 403 / 201,
        # AOC 251 (200 refundable + 51) / 1,603 (1,000 + 603) / 1,403 (1,000 + 403) / 1,001 (800 + 201)
        s = {**self.SELF, "tuition_and_fees_paid": 6000}
        for excl, magi, tax, want in ((5500, 24125, 51, (200, 51)), (0, 29625, 603, (1000, 603)), (2000, 27625, 403, (1000, 403)), (4000, 25625, 201, (800, 201))):
            with self.subTest(included=5500 - excl):
                self.assertEqual(self.g(f.run({"filing_status": "hoh", "magi": magi, "students": [{**s, "tax_free_assistance": excl}], "tax_line_18": tax}, 2025)), want)
    def test_jack_and_kay_and_phase_out(self):
        # Jack and Kay, joint, MAGI 70,000, 4,300 of expenses: 2,500. Joint MAGI 165,000, 5,000 of expenses: 2,500 x 15,000 / 20,000 = 1,875
        stu = {**STU, "tuition_and_fees_paid": 4300}
        self.assertEqual(f.run({"filing_status": "mfj", "magi": 70000, "students": [stu], "tax_line_18": 9000}, 2025)["lines"]["1"], 2500)
        L = f.run({"filing_status": "mfj", "magi": 165000, "students": [{**STU, "tuition_and_fees_paid": 5000}], "tax_line_18": 20000}, 2025)["lines"]
        self.assertEqual((L["6"], L["7"]), ("0.750", 1875))
    def test_judy_lifetime_learning(self):
        # Judy, single, 4,500 of usable expenses: Ex. 1 (MAGI 30,600, tax 1,547) 900; Ex. 2 (1,500 scholarship excluded) 600;
        # Ex. 3 (scholarship included, MAGI 32,100, tax 1,727) 900
        s = {**self.SELF, "half_time_in_degree_program": False, "tuition_and_fees_paid": 4500}
        self.assertEqual(f.run({"filing_status": "single", "magi": 30600, "students": [s], "tax_line_18": 1547}, 2025)["lines"]["19"], 900)
        self.assertEqual(f.run({"filing_status": "single", "magi": 30600, "students": [{**s, "tax_free_assistance": 1500}], "tax_line_18": 1547}, 2025)["lines"]["19"], 600)
        self.assertEqual(f.run({"filing_status": "single", "magi": 32100, "students": [s], "tax_line_18": 1727}, 2025)["lines"]["19"], 900)

if __name__ == "__main__": unittest.main()
