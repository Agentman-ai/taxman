"""Made-up Georgia residents through taxman prepare and review: the federal packet and Georgia Form 500, one with the
other states' tax credit fed by a New York nonresident return. Values worked by hand in skills/ga-500/tests/test_ga_500.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "ga-500", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Georgia(unittest.TestCase):
    def test_itemizers(self):
        f, s, rv = run("atlanta_mfj.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form 500"])
        ga = s["georgia"]["form_500"]
        self.assertEqual((ga["georgia_agi"], ga["tax"], ga["credits"], ga["refund"]), (200000, 7749, 600, 2551))
        self.assertTrue(rv["georgia"]["ready_to_file"])

    def test_new_york_commuter(self):
        f, s, rv = run("atlanta_ny_commuter.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT-203", "Form 500"])
        ga = s["georgia"]["form_500"]
        self.assertEqual((ga["tax"], ga["credits"]), (6643, 6643))

    def test_retirees(self):
        f, s, rv = run("savannah_retirees.json")
        self.assertEqual(cli.check(f), [])
        ga = s["georgia"]["form_500"]
        self.assertEqual((ga["georgia_agi"], ga["tax"], ga["refund"]), (0, 0, 1200))


if __name__ == "__main__":
    unittest.main()
