import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_h as h

def run(emps, states=None, **kw):
    return h.run({"employees": emps, "states": states if states is not None else [{"state": "OH", "contributions_paid_by_due": 189}], **kw}, 2025)

Q = lambda total: [total / 4] * 4

class T(unittest.TestCase):
    def test_nanny_section_a(self):
        # 40,000 x 12.4% = 4,960; x 2.9% = 1,160; FUTA 7,000 x 0.6% = 42
        r = run([{"name": "N", "cash_wages": 40000, "quarterly_cash_wages": Q(40000), "federal_income_tax_withheld": 3000, "state": "OH"}])
        L = r["lines"]
        self.assertEqual((L["A"], L["1"], L["2"], L["4"], L["7"], L["8"], L["9"], L["13"], L["15"], L["16"], L["25"], L["26"]),
                         (True, 40000, 4960, 1160, 3000, 9120, True, "OH", 7000, 42, 9120, 9162))
        self.assertEqual((r["gives_lines"]["schedule_2.household_employment_taxes"], r["ready"]), (9162, True))

    def test_wage_base_and_additional_medicare(self):
        # 176,100 x 12.4% = 21,836.40; 210,000 x 2.9% = 6,090; 10,000 x 0.9% = 90
        r = run([{"name": "M", "cash_wages": 210000, "quarterly_cash_wages": Q(210000), "state": "OH"}])
        L = r["lines"]
        self.assertEqual((L["1"], L["2"], L["3"], L["4"], L["5"], L["6"], L["8"], L["26"]), (176100, 21836, 210000, 6090, 10000, 90, 28016, 28058))

    def test_under_threshold_only_futa(self):
        # 2,700 all in one quarter: no social security or Medicare, line C yes, FUTA 2,700 x 0.6% = 16
        r = run([{"name": "Y", "cash_wages": 2700, "quarterly_cash_wages": [0, 2700, 0, 0], "state": "OH"}])
        L = r["lines"]
        self.assertEqual((L["A"], L["B"], L["C"], L["8"], L["25"], L["16"], L["26"], r["required"]), (False, False, True, 0, 0, 16, 16, True))

    def test_family_and_student_exclusions(self):
        r = run([{"name": "Kid", "relationship": "child_under_21", "cash_wages": 10000, "quarterly_cash_wages": Q(10000)},
                 {"name": "Wife", "relationship": "spouse", "cash_wages": 10000, "quarterly_cash_wages": Q(10000)}])
        self.assertFalse(r["required"])
        # a 16-year-old student: no social security or Medicare, but FUTA applies (5,000 in one summer quarter)
        r = run([{"name": "Sitter", "under_18": True, "student": True, "household_work_principal_occupation": False, "cash_wages": 5000, "quarterly_cash_wages": [0, 0, 5000, 0]}])
        self.assertEqual((r["lines"]["A"], r["lines"]["16"], r["lines"]["26"]), (False, 30, 30))

    def test_parent_exception(self):
        mom = {"name": "Mom", "relationship": "parent", "cash_wages": 20000, "quarterly_cash_wages": Q(20000)}
        self.assertFalse(run([{**mom, "parent_exception": False}])["required"])
        r = run([{**mom, "parent_exception": True}])
        # counts for social security and Medicare (20,000 x 15.3% = 3,060) but never for FUTA
        self.assertEqual((r["lines"]["8"], r["lines"]["9"], r["lines"]["26"]), (3060, False, 3060))
        self.assertEqual(run([{**mom}])["open_items"][0]["gap_id"], "sch_h_Mom_parent")

    def test_income_tax_withheld_only(self):
        r = run([{"name": "C", "cash_wages": 2000, "quarterly_cash_wages": Q(2000), "federal_income_tax_withheld": 200}])
        L = r["lines"]
        self.assertEqual((L["A"], L["B"], L["7"], L["8"], L["9"], L["26"]), (False, True, 200, 200, False, 200))

    def test_credit_reduction_california(self):
        # CA experience rate 3.4%: e 378, f 238, g 140, h 238; line 19 378; Worksheet 2: 7,000 x 1.2% = 84; line 23 294; FUTA 420 - 294 = 126 (1.8%)
        r = run([{"name": "N", "cash_wages": 30000, "quarterly_cash_wages": Q(30000), "state": "CA"}],
                [{"state": "CA", "experience_rate": "0.034", "contributions_paid_by_due": 238}])
        L = r["lines"]
        self.assertEqual((L["10"], L["17"][0]["e"], L["17"][0]["g"], L["19"], L["21"], L["22"], L["worksheets"]["worksheet_2"][4], L["23"], L["23_box"], L["24"]),
                         (False, 378, 140, 378, 420, 378, 84, 294, True, 126))

    def test_late_contributions_worksheet_1(self):
        # OH 2.7% paid after April 15, 2026: line 19 189 (column g only); Worksheet 1: 189 + 90% x 189 = 359; FUTA 420 - 359 = 61
        r = run([{"name": "N", "cash_wages": 30000, "quarterly_cash_wages": Q(30000), "state": "OH"}],
                [{"state": "OH", "experience_rate": "0.027", "contributions_paid_by_due": 0, "contributions_paid_late": 189}])
        L = r["lines"]
        self.assertEqual((L["11"], L["19"], L["worksheets"]["worksheet_1"][6], L["23"], L["24"]), (False, 189, 170, 359, 61))

    def test_quarter_question_and_agency(self):
        r = run([{"name": "N", "cash_wages": 3100}])
        self.assertTrue(any(g.get("gap_id") == "sch_h_quarters" for g in r["open_items"]))
        self.assertEqual(r["lines"]["8"], 474)   # ATS 1: 3,100 x 15.3% = 474.30
        self.assertFalse(run([{"name": "Agency", "agency_or_contractor": True, "cash_wages": 20000}])["required"])
        self.assertTrue(run([{"name": "N", "cash_wages": 900}], quarter_2024_over_1000=True)["lines"]["C"])

class TPub926(unittest.TestCase):
    def test_mary_brown_and_jane_oak(self):
        # Pub. 926 (2025) example: $70 every Friday from January 31, 48 weeks, $3,360; each side owes 208.32 social security
        # and 48.72 Medicare, so Schedule H line 2 is 416.64 and line 4 97.44 (here 417 and 97, whole dollars).
        # Quarters by calendar (9, 13, 13 and 13 Fridays): 630, 910, 910, 910, so no quarter reaches $1,000 and FUTA doesn't apply.
        r = run([{"name": "Jane A. Oak", "cash_wages": 3360, "quarterly_cash_wages": [630, 910, 910, 910]}])
        L = r["lines"]
        self.assertEqual((L["A"], L["1"], L["2"], L["3"], L["4"], L["8"], L["9"], L["26"]), (True, 3360, 417, 3360, 97, 514, False, 514))

if __name__ == "__main__": unittest.main()
