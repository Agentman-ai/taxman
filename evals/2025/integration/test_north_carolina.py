"""Made-up North Carolina residents through taxman prepare and review. Values worked by hand in
skills/nc-d400/tests/test_nc_d400.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "nc-d400", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class NorthCarolina(unittest.TestCase):
    def test_family(self):
        f, s, rv = run("raleigh_mfj.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form D-400"])
        nc = s["north_carolina"]["form_d400"]
        self.assertEqual((nc["tax"], nc["use_tax"], nc["refund"]), (3532, 56, 712))
        self.assertTrue(rv["north_carolina"]["ready_to_file"])

    def test_new_york_commuter(self):
        f, s, rv = run("durham_ny_commuter.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT-203", "Form D-400"])
        nc = s["north_carolina"]["form_d400"]
        self.assertEqual((nc["tax"], nc["credits"]), (5408, 5408))

    def test_itemizer(self):
        f, s, rv = run("charlotte_itemizer.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual(s["north_carolina"]["form_d400"]["deduction"], 24000)


if __name__ == "__main__":
    unittest.main()
