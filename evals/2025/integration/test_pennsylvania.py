"""A made-up Bucks County resident who works in New York City, through taxman prepare and review: the federal packet,
New York Form IT-203, and Pennsylvania Form PA-40 whose Schedule G-L takes New York's figures. Values worked by hand
in skills/pa-40/tests/test_pa_40.py and skills/ny-it203/tests."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "pa-40", "tests", "data")


class Pennsylvania(unittest.TestCase):
    def test_commuter(self):
        f = {**json.load(open(os.path.join(DATA, "bucks_ny_commuter.json"))), "main_home_in_us": True}
        self.assertEqual(cli.check(f), [])
        self.assertEqual([s["form"] for s in cli.state_returns(f)], ["Form IT-203", "Form PA-40"])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))
            self.assertEqual((s["new_york"]["form_it203"]["nys_tax"], s["pennsylvania"]["form_pa40"]["resident_credit"], s["pennsylvania"]["form_pa40"]["amount_owed"]), (7719, 4298, 307))
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(rv["pennsylvania"]["ready_to_file"])
            self.assertIn("Schedule G-L", rv["pennsylvania"]["checklist"][1])

    def test_low_income_parent(self):
        f = {**json.load(open(os.path.join(DATA, "reading_single_parent.json"))), "main_home_in_us": True}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))["pennsylvania"]["form_pa40"]
            self.assertEqual((s["tax"], s["forgiveness"], s["other_credits"], s["refund"], s["wptc_estimate"]), (675, 675, 620, 1295, 715))


if __name__ == "__main__":
    unittest.main()
