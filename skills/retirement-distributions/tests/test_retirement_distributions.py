import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import retirement_distributions as r
class T(unittest.TestCase):
    def test_ats8(self):
        x = r.run({"forms_1099r": [
            {"payer": "Liberty Trust", "box1_gross": 35800, "box2a_taxable": 0, "box7_codes": "Q"},
            {"payer": "Jubilee Retirement Fund", "box1_gross": 20300, "box2a_taxable": 10300, "box4_withheld": 2555, "box7_codes": "G", "rolled_over": 10000}]}, 2025)
        L = x["lines"]
        self.assertEqual((L["4a"], L["4b"], L["5a"], L["5b"], L["5c"]), (35800, 0, 20300, 10300, ["rollover"]))
        self.assertEqual(x["gives_lines"]["form_1040.withholding_1099r"], 2555); self.assertTrue(x["ready"])
    def test_fully_taxable_leaves_a_blank(self):
        x = r.run({"forms_1099r": [{"payer": "Pension", "box1_gross": 12000, "box2a_taxable": 12000, "box7_codes": "7"},
                                   {"payer": "IRA", "box1_gross": 5000, "box7_codes": "7", "ira_sep_simple": True}]}, 2025)
        self.assertEqual((x["lines"]["5a"], x["lines"]["5b"], x["lines"]["4a"], x["lines"]["4b"]), (None, 12000, None, 5000))
    def test_qcd_and_indirect_rollover(self):
        x = r.run({"forms_1099r": [{"payer": "IRA", "box1_gross": 20000, "box7_codes": "7", "ira_sep_simple": True, "qcd": 5000,
                                    "recipient_dob": "1950-03-01", "distribution_date": "2025-06-01"},
                                   {"payer": "IRA2", "box1_gross": 8000, "box7_codes": "7", "ira_sep_simple": True, "rolled_over": 8000}]}, 2025)
        self.assertEqual((x["lines"]["4a"], x["lines"]["4b"], x["lines"]["4c"]), (28000, 15000, ["qcd", "rollover"]))
    def test_qcd_too_young(self):
        x = r.run({"forms_1099r": [{"payer": "IRA", "box1_gross": 1000, "box7_codes": "7", "ira_sep_simple": True, "qcd": 1000,
                                    "recipient_dob": "1955-09-01", "distribution_date": "2025-06-01"}]}, 2025)
        self.assertFalse(x["ready"])
    def test_rollover_needs_answer_and_refer(self):
        self.assertFalse(r.run({"forms_1099r": [{"box1_gross": 100, "box2a_taxable": 100, "box7_codes": "G"}]}, 2025)["ready"])
        self.assertTrue(r.run({"forms_1099r": [{"box1_gross": 100, "box2a_taxable": 0, "box7_codes": "G"}]}, 2025)["ready"])
        x = r.run({"forms_1099r": [{"box1_gross": 100, "box2a_taxable": 100, "box7_codes": "1"}]}, 2025)
        self.assertTrue(x["ready"]); self.assertEqual(x["early_distributions"]["taxpayer"][0]["amount"], 100)
        self.assertFalse(r.run({"forms_1099r": [{"box1_gross": 100, "box7_codes": "7", "ira_sep_simple": True, "nondeductible_basis": True}]}, 2025)["ready"])
        self.assertFalse(r.run({"forms_1099r": [{"box1_gross": 100, "box2b_not_determined": True, "box7_codes": "7"}]}, 2025)["ready"])
    def test_rollover_to_roth_is_taxable(self):
        x = r.run({"forms_1099r": [{"box1_gross": 9000, "box2a_taxable": 9000, "box7_codes": "G", "rolled_over": 9000, "rolled_to_roth": True}]}, 2025)
        self.assertEqual(x["lines"]["5b"], 9000)
    def test_backdoor_routes_conversion_to_8606(self):
        f = {"forms_1099r": [{"payer": "Brokerage IRA", "box1_gross": 7010, "box2a_taxable": 7010, "box7_codes": "2", "ira_sep_simple": True,
                              "rolled_over": 7010, "rolled_to_roth": True}], "route_8606": ["taxpayer"]}
        x = r.run(f, 2025)
        self.assertEqual(x["form_8606_inputs"], {"taxpayer": {"distributions": 0, "conversions": 7010, "roth_distributions": 0}})
        self.assertFalse(x["ready"]); self.assertEqual(x["form_8606_pending"], ["taxpayer"])
        y = r.run({**f, "form_8606": {"taxpayer": {"15c": 0, "18": 10}}}, 2025)
        self.assertEqual((y["lines"]["4a"], y["lines"]["4b"]), (7010, 10)); self.assertTrue(y["ready"])
    def test_pro_rata_split_across_forms_and_early(self):
        f = {"forms_1099r": [{"payer": "A", "box1_gross": 6000, "box7_codes": "1", "ira_sep_simple": True},
                             {"payer": "B", "box1_gross": 4000, "box7_codes": "7", "ira_sep_simple": True}], "route_8606": ["taxpayer"],
             "form_8606": {"taxpayer": {"7": 10000, "15c": 7501}}}
        y = r.run(f, 2025)
        self.assertEqual([p["taxable"] for p in y["per_form"]], [4501, 3000]); self.assertEqual(y["lines"]["4b"], 7501)
        self.assertEqual(y["early_distributions"]["taxpayer"][0]["amount"], 4501)
    def test_code_j_and_s(self):
        y = r.run({"forms_1099r": [{"payer": "Roth", "box1_gross": 40000, "box7_codes": "J"},
                                   {"payer": "SIMPLE", "box1_gross": 3000, "box7_codes": "S", "ira_sep_simple": True}],
                   "form_8606": {"taxpayer": {"19": 40000, "23": 10000, "24": 0, "25c": 10000}}}, 2025)
        self.assertEqual(y["lines"]["4b"], 13000)
        e = y["early_distributions"]["taxpayer"]
        self.assertEqual([(x["amount"], x["simple_first_two_years"]) for x in e], [(10000, False), (3000, True)])
    def test_code_1_after_59_half_is_exception_12(self):
        y = r.run({"forms_1099r": [{"box1_gross": 5000, "box7_codes": "1", "ira_sep_simple": True, "recipient_dob": "1965-01-01", "distribution_date": "2025-08-01"}]}, 2025)
        self.assertEqual(y["early_distributions"]["taxpayer"][0]["exception_code"], "12")
    def test_roth_recapture_refers_out(self):
        y = r.run({"forms_1099r": [{"box1_gross": 40000, "box7_codes": "J"}], "form_8606": {"taxpayer": {"19": 40000, "23": 10000, "24": 8000, "25c": 2000}}}, 2025)
        self.assertFalse(y["ready"])
if __name__ == "__main__": unittest.main()
