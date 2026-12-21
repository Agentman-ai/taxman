"""A made-up Hoboken couple (one works in New York) through taxman prepare and review: the federal packet plus Form
NJ-1040, Schedule NJ-COJ and NJ-HCC. Values worked by hand in skills/nj-1040/tests/test_nj_1040.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

FACTS = json.load(open(os.path.join(HERE, "..", "..", "..", "skills", "nj-1040", "tests", "data", "hoboken.json")))


class NewJersey(unittest.TestCase):
    def test_prepare_and_review(self):
        f = {**FACTS, "main_home_in_us": True}
        self.assertEqual(cli.check(f), [])
        self.assertEqual([s["state"] for s in cli.state_returns(f)], ["NJ"])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))
            nj = s["new_jersey"]
            self.assertEqual(nj["form_nj1040"], {"new_jersey_gross_income": 191500, "taxable_income": 181520, "total_tax": 2415,
                                                  "payments": 1900, "refund": 0, "amount_owed": 515})
            self.assertEqual(nj["open_questions"], [])
            self.assertTrue(os.path.exists(nj["packet"]))
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(rv["new_jersey"]["ready_to_file"])
            self.assertIn("PO Box 111", rv["new_jersey"]["checklist"][3])

    def test_capital_loss_carryover_not_allowed(self):
        # A user's report: New Jersey allows no carryover, so tax is 17,239 with it, not 14,054 (worked in test_nj_1040.py)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(os.path.dirname(HERE), "..", "..", "skills", "nj-1040", "tests", "data", "trenton_carryover.json")
            s = cli.prepare(p, os.path.join(d, "out"))
            self.assertEqual(s["new_jersey"]["form_nj1040"]["total_tax"], 17239)
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(any("Schedule NJ-DOP" in line for line in rv["new_jersey"]["checklist"]))


if __name__ == "__main__":
    unittest.main()
