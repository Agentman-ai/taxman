import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8862 as f
class T(unittest.TestCase):
    def test_not_needed(self):
        r = f.run({"filing_status": "single", "prior_disallowance": [{"credit": "eic", "year": 2023, "reason": "math_error"}]}, 2025)
        self.assertEqual((r["status"]["eic"], r["required"]), ("not_needed", False))
        r = f.run({"filing_status": "single", "prior_disallowance": [{"credit": "eic", "year": 2022, "reason": "other", "allowed_since_after_8862": True}]}, 2025)
        self.assertEqual(r["status"]["eic"], "not_needed")
        r = f.run({"filing_status": "single", "prior_disallowance": [{"credit": "eic", "year": 2023, "reason": "other", "only_child_not_qualifying": True}],
                   "days_main_home_in_us_taxpayer": 365, "taxpayer_age": 30}, 2025)
        self.assertEqual(r["status"]["eic"], "not_needed")
    def test_bans(self):
        rec = {"credit": "eic", "year": 2023, "reason": "other", "ban": "reckless", "ban_determination_year": 2023}
        self.assertEqual(f.run({"filing_status": "single", "prior_disallowance": [rec]}, 2025)["status"]["eic"], "banned")
        self.assertEqual(f.run({"filing_status": "single", "prior_disallowance": [{**rec, "ban_determination_year": 2022}]}, 2025)["status"]["eic"], "file_8862")
        self.assertEqual(f.run({"filing_status": "single", "prior_disallowance": [{**rec, "ban": "fraud", "ban_determination_year": 2016}]}, 2025)["status"]["eic"], "banned")
        r = f.run({"filing_status": "single", "prior_disallowance": [{**rec, "appealing_ban": True}]}, 2025)
        self.assertEqual((r["status"]["eic"], r["ready"]), ("ban_appeal", False))
    def test_eic_with_children(self):
        base = {"filing_status": "hoh", "prior_disallowance": [{"credit": "eic", "year": 2024, "reason": "other"}], "taxpayer_qualifying_child_of_another": False}
        r = f.run({**base, "eic_children": [{"name": "A", "days_lived_in_us": 365}, {"name": "B", "days_lived_in_us": 182}, {"name": "C", "days_lived_in_us": 90, "born_or_died": "09-30"}]}, 2025)
        self.assertEqual((r["lines"]["2"], r["lines"]["6"], r["blocked_eic_children"], r["allowed"]["eic"]), (["eic"], True, ["B"], True))
        r = f.run({**base, "taxpayer_qualifying_child_of_another": True, "eic_children": [{"name": "A", "days_lived_in_us": 365}]}, 2025)
        self.assertFalse(r["allowed"]["eic"])
        r = f.run({**base, "eic_only_income_misreported": True}, 2025)
        self.assertEqual((r["lines"]["3"], r["allowed"]["eic"], r["open_items"]), (True, True, []))
    def test_eic_childless(self):
        base = {"filing_status": "single", "prior_disallowance": [{"credit": "eic", "year": 2024, "reason": "other"}], "taxpayer_qualifying_child_of_another": False,
                "days_main_home_in_us_taxpayer": 365, "taxpayer_age": 30}
        self.assertTrue(f.run(base, 2025)["allowed"]["eic"])
        self.assertFalse(f.run({**base, "taxpayer_age": 65}, 2025)["allowed"]["eic"])
        self.assertFalse(f.run({**base, "days_main_home_in_us_taxpayer": 182}, 2025)["allowed"]["eic"])
        self.assertFalse(f.run({**base, "taxpayer_claimable_as_dependent": True}, 2025)["allowed"]["eic"])
    def test_ctc_and_aotc(self):
        r = f.run({"filing_status": "mfj", "prior_disallowance": [{"credit": "ctc", "year": 2024, "reason": "other"}, {"credit": "aotc", "year": 2024, "reason": "other"}],
                   "ctc_children": [{"name": "K", "lived_with_over_half_year": True, "qualifying_child_tests_met": True, "is_dependent": True, "us_citizen_national_resident": True},
                                    {"name": "L", "lived_with_over_half_year": False, "qualifying_child_tests_met": True, "is_dependent": True, "us_citizen_national_resident": True}],
                   "aotc_students": [{"name": "S", "eligible_student": True, "aotc_claimed_4_prior_years": True}]}, 2025)
        self.assertEqual((r["lines"]["2"], r["blocked_ctc_dependents"], r["blocked_students"]), (["aotc", "ctc"], ["L"], ["S"]))
        r = f.run({"filing_status": "mfj", "prior_disallowance": [{"credit": "ctc", "year": 2024, "reason": "other"}], "ctc_children": [{"name": "K"}]}, 2025)
        self.assertEqual(len(r["open_items"]), 4)
if __name__ == "__main__": unittest.main()
