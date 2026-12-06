import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import form_8839 as m

KID = {"name": "A", "born_after_2007": True, "identifying_number": "ATIN", "final_in_2025": True}

def run(**kw):
    return m.run({"filing_status": "mfj", "magi": 150000, "tax_line_18": 20000, "credits_before_adoption": 0, **kw}, 2025)

class T(unittest.TestCase):
    def test_full_credit_split(self):
        r = run(children=[{**KID, "qualified_expenses": 20000}])
        L = r["lines"]
        self.assertEqual((L["9"], L["12"], L["13"], L["14"], L["18"]), ("0.000", 17280, 5000, 12280, 12280))

    def test_phase_out_special_needs(self):
        # (279,190 - 259,190) / 40,000 = 0.500; special needs deemed 17,280 -> 8,640
        r = run(magi=279190, children=[{**KID, "special_needs": True, "qualified_expenses": 3000}])
        L = r["lines"]
        self.assertEqual((L["9"], L["children"][0]["10"], L["12"], L["13"], L["14"]), ("0.500", 8640, 8640, 5000, 3640))

    def test_fully_phased_out(self):
        self.assertEqual(run(magi=299190, children=[{**KID, "qualified_expenses": 20000}])["lines"]["12"], 0)

    def test_tax_limit_and_carryforward(self):
        r = run(tax_line_18=6000, credits_before_adoption=2200, children=[{**KID, "qualified_expenses": 15000}])
        L = r["lines"]
        self.assertEqual((L["13"], L["14"], L["17"], L["18"], r["carryforward_to_2026"]), (5000, 10000, 3800, 3800, 6200))

    def test_employer_benefits_first(self):
        # 10,000 excluded in Part III; credit on the other 15,000 of 25,000 expenses
        r = run(magi_part_iii=150000, children=[{**KID, "qualified_expenses": 25000, "w2_box12_t": 10000}])
        L = r["lines"]
        self.assertEqual((L["29"], L["31"], L["children"][0]["5"], L["12"]), (10000, 0, 15000, 15000))
        self.assertEqual(r["gives_lines"]["form_1040.adoption_benefits"], 0)

    def test_employer_benefits_over_limit_taxable(self):
        r = run(magi_part_iii=150000, children=[{**KID, "qualified_expenses": 20000, "w2_box12_t": 20000}])
        self.assertEqual((r["lines"]["29"], r["lines"]["31"]), (17280, 2720))

    def test_special_needs_exclusion_can_exceed_box_12(self):
        r = run(magi_part_iii=150000, children=[{**KID, "special_needs": True, "w2_box12_t": 5000}])
        self.assertEqual((r["lines"]["29"], r["lines"]["31"]), (17280, -12280))

    def test_prior_year_credit_reduces_limit(self):
        r = run(children=[{**KID, "qualified_expenses": 20000, "prior_credit_expenses": 7280}])
        self.assertEqual(r["lines"]["children"][0]["6"], 10000)

    def test_foreign_not_final(self):
        r = run(children=[{**KID, "foreign": True, "final_in_2025": False, "qualified_expenses": 20000}])
        self.assertFalse(r["required"])

    def test_mfs_without_exception(self):
        r = run(filing_status="mfs", children=[{**KID, "qualified_expenses": 20000}])
        self.assertEqual(r["gives_lines"]["schedule_3.adoption_credit"], 0)

    def test_two_children_refundable_each(self):
        r = run(tax_line_18=30000, children=[{**KID, "qualified_expenses": 3000}, {**KID, "name": "B", "qualified_expenses": 9000}])
        self.assertEqual((r["lines"]["11c"], r["lines"]["14"]), (8000, 4000))

    def test_needs_identifying_number(self):
        r = run(magi_part_iii=150000, children=[{**KID, "identifying_number": None, "w2_box12_t": 1000}])
        self.assertFalse(r["ready"])

class TIrsExamples(unittest.TestCase):
    """Worked examples in the 2025 Instructions for Form 8839 (irs.gov/pub/irs-prior/i8839--2025.pdf)."""
    def test_employer_example_1(self):
        # 10,000 of expenses, employer reimbursed 4,000: 4,000 excluded, credit at most 6,000
        r = run(magi_part_iii=150000, children=[{**KID, "qualified_expenses": 10000, "w2_box12_t": 4000}])
        self.assertEqual((r["lines"]["29"], r["lines"]["12"]), (4000, 6000))

    def test_employer_examples_2_and_3(self):
        # 20,000 including 8,000 of legal fees the employer paid or reimbursed: 8,000 excluded, credit at most 12,000
        r = run(magi_part_iii=150000, children=[{**KID, "qualified_expenses": 20000, "w2_box12_t": 8000}])
        self.assertEqual((r["lines"]["29"], r["lines"]["12"]), (8000, 12000))

    def test_employer_example_4_foreign_child(self):
        # foreign child, 36,000 of expenses, 17,280 reimbursed: 17,280 excluded; the other 18,720 is capped at 17,280 for the credit
        r = run(magi_part_iii=150000, children=[{**KID, "foreign": True, "qualified_expenses": 36000, "w2_box12_t": 17280}])
        self.assertEqual((r["lines"]["29"], r["lines"]["31"], r["lines"]["12"]), (17280, 0, 17280))

    def test_credit_refundable_and_carryforward_example(self):
        # 20,000 of expenses, final in 2025: 5,000 refundable (line 13), 10,000 nonrefundable allowed (line 18),
        # 2,280 carried forward, 2,720 never claimable (20,000 - 17,280)
        r = run(tax_line_18=10000, children=[{**KID, "qualified_expenses": 20000}])
        L = r["lines"]
        self.assertEqual((L["12"], L["13"], L["18"], r["carryforward_to_2026"], 20000 - L["12"]), (17280, 5000, 10000, 2280, 2720))

if __name__ == "__main__":
    unittest.main()
