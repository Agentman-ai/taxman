"""Pipeline regression for Form 8862 wiring (no independent model covers Form 8862)."""
import copy, json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
BASE = json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", "hoh-two-kids-eic-child-care.json")))
YES = {"lived_with_over_half_year": True, "qualifying_child_tests_met": True, "is_dependent": True, "us_citizen_national_resident": True}
def run(prior, answers):
    fx = copy.deepcopy(BASE); fx["facts"]["prior_disallowance"] = prior; fx["facts"]["form_8862_answers"] = answers
    return pipeline.run(fx)["values"]
class T(unittest.TestCase):
    def test_eic_child_short_residency(self):
        v = run([{"credit": "eic", "year": 2024, "reason": "other"}], {"taxpayer_qualifying_child_of_another": False,
                "eic_children": [{"name": "Example child A", "days_lived_in_us": 365}, {"name": "Example child B", "days_lived_in_us": 150}]})
        self.assertEqual(v["earned_income_credit"], 4328)
    def test_eic_ban(self):
        v = run([{"credit": "eic", "year": 2024, "reason": "other", "ban": "reckless", "ban_determination_year": 2024}], {})
        self.assertEqual(v["earned_income_credit"], 0)
    def test_ctc_child_fails_line_14(self):
        v = run([{"credit": "ctc", "year": 2024, "reason": "other"}], {"ctc_children": [{"name": "Example child A", **YES},
                {"name": "Example child B", **YES, "lived_with_over_half_year": False}]})
        self.assertEqual((v["additional_child_credit"], v["earned_income_credit"]), (1700, 7152))
    def test_all_yes_matches_no_disallowance(self):
        v = run([{"credit": "eic", "year": 2024, "reason": "other"}, {"credit": "ctc", "year": 2024, "reason": "other"}],
                {"taxpayer_qualifying_child_of_another": False, "eic_children": [{"name": "Example child A", "days_lived_in_us": 365}, {"name": "Example child B", "days_lived_in_us": 365}],
                 "ctc_children": [{"name": "Example child A", **YES}, {"name": "Example child B", **YES}]})
        self.assertEqual((v["earned_income_credit"], v["additional_child_credit"]), (7152, 2925))
if __name__ == "__main__": unittest.main()
