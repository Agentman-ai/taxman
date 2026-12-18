"""A made-up Bronx family through taxman prepare and review: the federal packet plus Form IT-201 and its credit forms,
the New York section of the review, and the check that knows the New York facts. Values worked by hand in
skills/ny-it201/tests/test_ny_it201.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

FACTS = json.load(open(os.path.join(HERE, "..", "..", "..", "skills", "ny-it201", "tests", "data", "bronx_hoh.json")))


class NewYork(unittest.TestCase):
    def test_prepare_and_review(self):
        f = {**FACTS, "main_home_in_us": True}
        self.assertEqual(cli.check(f), [])
        self.assertEqual([s["state"] for s in cli.state_returns(f)], ["NY"])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))
            self.assertNotIn("california", s)
            ny = s["new_york"]
            self.assertEqual(ny["form_it201"], {"new_york_agi": 24000, "taxable_income": 10800, "nys_tax": 363, "nyc_yonkers_tax": 333,
                                                 "total_tax": 696, "payments": 6885, "refund": 6189, "amount_owed": 0})
            self.assertEqual(ny["open_questions"], [])
            self.assertTrue(os.path.exists(ny["packet"]))
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(rv["new_york"]["ready_to_file"])
            self.assertIn("PO BOX 61000", rv["new_york"]["checklist"][4])

    def test_check_flags_an_unknown_new_york_fact(self):
        f = {**FACTS, "new_york": {**FACTS["new_york"], "made_up": 1}}
        self.assertTrue(any("new_york.made_up" in x for x in cli.check(f)))

    def test_estimate_2026_says_new_york_is_not_included(self):
        f = {**FACTS, "tax_year": 2026}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            e = cli.estimate(p, os.path.join(d, "out"))
            self.assertTrue(any(n.startswith("New York: the 2026 estimate is federal only") for n in e["notes"]))


if __name__ == "__main__":
    unittest.main()
