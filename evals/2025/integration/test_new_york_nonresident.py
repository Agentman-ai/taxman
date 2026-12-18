"""A made-up Hoboken couple, one of whom commutes to New York, through taxman prepare and review: the federal packet,
New York Form IT-203 with IT-203-B, and New Jersey Form NJ-1040 whose Schedule NJ-COJ takes New York's figures.
Values worked by hand in skills/ny-it203/tests/test_ny_it203.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

FACTS = json.load(open(os.path.join(HERE, "..", "..", "..", "skills", "ny-it203", "tests", "data", "hoboken_commuter.json")))


class NewYorkNonresident(unittest.TestCase):
    def test_prepare_and_review(self):
        f = {**FACTS, "main_home_in_us": True}
        self.assertEqual(cli.check(f), [])
        self.assertEqual([(s["state"], s["form"]) for s in cli.state_returns(f)], [("NY", "Form IT-203"), ("NJ", "Form NJ-1040")])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))
            self.assertEqual(s["new_york"]["form_it203"], {"federal_agi": 192000, "new_york_source_income": 124371, "income_percentage": "0.6495",
                                                           "base_tax": 10143, "nys_tax": 6588, "total_tax": 6588, "payments": 7200, "refund": 612, "amount_owed": 0})
            # NJ-COJ: 124,371 / 191,500 = 0.6494569; column A tax 7,520 x 0.6494569 = 4,884 (under New York's 6,588); 7,520 - 4,884 = 2,636
            self.assertEqual((s["new_jersey"]["form_nj1040"]["total_tax"], s["new_jersey"]["form_nj1040"]["amount_owed"]), (2636, 736))
            self.assertTrue(os.path.exists(s["new_york"]["packet"]))
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(rv["new_york"]["ready_to_file"] and rv["new_jersey"]["ready_to_file"])

    def test_full_year_resident_still_it201(self):
        f = {**FACTS, "address": {**FACTS["address"], "state": "NY", "city": "Brooklyn"}, "new_york": {}}
        f.pop("new_jersey")
        self.assertEqual([s["form"] for s in cli.state_returns(f)], ["Form IT-201"])


if __name__ == "__main__":
    unittest.main()
