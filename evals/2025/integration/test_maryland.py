"""Made-up Maryland residents through taxman prepare and review. Values worked by hand in
skills/md-502/tests/test_md_502.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "md-502", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Maryland(unittest.TestCase):
    def test_every_household(self):
        for name, refund, owed in (("rockville_family", 589, 0), ("annapolis_server", 498, 0), ("baltimore_low_income", 4175, 0), ("salisbury_retirees", 509, 0), ("bethesda_high_income", 0, 3976), ("frederick_teacher", 2096, 0)):
            f, s, rv = run(name + ".json")
            self.assertEqual(cli.check(f), [], name)
            self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form 502"])
            mi = s["maryland"]["form_502"]
            self.assertEqual((mi["refund"], mi["amount_owed"]), (refund, owed), name)
            self.assertIn("maryland", rv)


if __name__ == "__main__":
    unittest.main()
