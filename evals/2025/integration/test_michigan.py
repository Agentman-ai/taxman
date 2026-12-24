"""Made-up Michigan residents through taxman prepare and review. Values worked by hand in
skills/mi-1040/tests/test_mi_1040.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "mi-1040", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Michigan(unittest.TestCase):
    def test_every_household(self):
        for name, refund, owed in (("grand_rapids_family", 1534, 0), ("lansing_renter", 2244, 0), ("ann_arbor_consultant", 0, 448), ("traverse_city_tier3", 600, 0),
                                   ("marquette_state_retiree", 975, 0), ("flint_police_retiree", 171, 0), ("saginaw_born_1944", 0, 0), ("escanaba_senior_renter", 1900, 0)):
            f, s, rv = run(name + ".json")
            self.assertEqual(cli.check(f), [], name)
            self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form MI-1040"])
            mi = s["michigan"]["form_mi1040"]
            self.assertEqual((mi["refund"], mi["amount_owed"]), (refund, owed), name)
            self.assertIn("michigan", rv)


if __name__ == "__main__":
    unittest.main()
