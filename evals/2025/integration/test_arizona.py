"""Made-up Arizona residents through taxman prepare and review. Values worked by hand in
skills/az-140/tests/test_az_140.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "az-140", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Arizona(unittest.TestCase):
    def test_every_household(self):
        for name, refund, owed in (("mesa_family", 1661, 0), ("tucson_retirees", 517, 0), ("phoenix_server", 169, 0), ("yuma_low_income", 225, 0), ("prescott_property_tax_credit", 370, 0), ("scottsdale_itemizer", 1115, 0)):
            f, s, rv = run(name + ".json")
            self.assertEqual(cli.check(f), [], name)
            self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form 140"])
            mi = s["arizona"]["form_140"]
            self.assertEqual((mi["refund"], mi["amount_owed"]), (refund, owed), name)
            self.assertIn("arizona", rv)


if __name__ == "__main__":
    unittest.main()
