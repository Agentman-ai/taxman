"""Made-up Indiana residents through taxman prepare and review. Values worked by hand in
skills/in-it40/tests/test_in_it40.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "in-it40", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Indiana(unittest.TestCase):
    def test_every_household(self):
        for name, refund, owed in (("indianapolis_family", 1141, 0), ("sam_and_molly", 16, 0), ("hammond_illinois_worker", 0, 315), ("fort_wayne_retirees", 29, 0), ("gary_lake_county_credit", 0, 443), ("muncie_elderly_credit", 50, 0)):
            f, s, rv = run(name + ".json")
            self.assertEqual(cli.check(f), [], name)
            self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT-40"])
            mi = s["indiana"]["form_it40"]
            self.assertEqual((mi["refund"], mi["amount_owed"]), (refund, owed), name)
            self.assertIn("indiana", rv)


if __name__ == "__main__":
    unittest.main()
