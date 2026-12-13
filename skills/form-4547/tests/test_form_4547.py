import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_4547 as f

OK = {"us_citizen": True, "has_valid_ssn": True, "qualifying_child": True}

class T(unittest.TestCase):
    def test_pilot_eligible(self):
        r = f.run({"children": [{"name": "Ava", "date_of_birth": "2025-03-01", **OK}, {"name": "Ben", "date_of_birth": "2019-06-01", **OK}]}, 2025)
        a, b = r["children"]
        self.assertEqual((a["pilot_contribution_eligible"], a["account_eligible"]), (True, True))
        self.assertEqual((b["pilot_contribution_eligible"], b["pilot_not_eligible_because"], b["account_eligible"]), (False, "born in 2019, not 2025-2028", True))
        self.assertEqual((r["required"], r["forms_needed"], r["gives_lines"]), (True, 1, {}))
        self.assertIn("$1,000", r["notes"][0])

    def test_missing_answers_and_no_ssn(self):
        r = f.run({"children": [{"name": "Ava", "date_of_birth": "2026-01-10"}]}, 2026)
        self.assertEqual(sorted(g["gap_id"] for g in r["open_items"]), ["4547_Ava_has_valid_ssn", "4547_Ava_qualifying_child", "4547_Ava_us_citizen"])
        r = f.run({"children": [{"name": "Ava", "date_of_birth": "2026-01-10", **OK, "has_valid_ssn": False}]}, 2026)
        self.assertEqual((r["children"][0]["pilot_contribution_eligible"], r["required"]), (False, False))

    def test_age_limit_and_forms(self):
        kids = [{"name": n, "date_of_birth": d, **OK} for n, d in (("A", "2007-05-01"), ("B", "2025-05-01"), ("C", "2026-05-01"), ("D", "2015-01-01"))]
        r = f.run({"children": kids}, 2026)
        self.assertEqual([x["account_eligible"] for x in r["children"]], [False, True, True, True])   # A is 19 at the end of 2026
        self.assertEqual(r["forms_needed"], 2)

if __name__ == "__main__":
    unittest.main()
