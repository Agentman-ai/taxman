"""Made-up Ohio residents through taxman prepare and review: the federal packet and Ohio Form IT 1040, one with the
IT RC fed by a New York nonresident return. Values worked by hand in skills/oh-it1040/tests/test_oh_it1040.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "oh-it1040", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Ohio(unittest.TestCase):
    def test_family(self):
        f, s, rv = run("columbus_mfj.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT 1040"])
        oh = s["ohio"]["form_it1040"]
        self.assertEqual((oh["tax"], oh["credits"], oh["refund"]), (3057, 153, 196))
        self.assertTrue(rv["ohio"]["ready_to_file"])

    def test_new_york_commuter(self):
        f, s, rv = run("toledo_ny_commuter.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT-203", "Form IT 1040"])
        oh = s["ohio"]["form_it1040"]
        self.assertEqual(oh["total_tax"], 0)
        self.assertEqual(oh["credits"], oh["tax"])
        self.assertIn("IT RC", rv["ohio"]["checklist"][1])

    def test_retiree(self):
        f, s, rv = run("dayton_retiree.json")
        self.assertEqual(cli.check(f), [])
        oh = s["ohio"]["form_it1040"]
        self.assertEqual((oh["ohio_agi"], oh["tax"], oh["credits"], oh["refund"]), (35847, 545, 250, 305))

    def test_school_district_return(self):
        f, s, rv = run("sugar_grove_earned.json")
        self.assertEqual(cli.check(f), [])
        oh = s["ohio"]["form_it1040"]
        # SD 100 worked by hand in skills/oh-it1040/tests/test_oh_sd100.py
        self.assertEqual((oh["school_district_tax"], oh["school_district_amount_owed"]), (1822, 522))
        self.assertTrue(any("SD 100" in line for line in rv["ohio"]["checklist"]))

    def test_school_district_mover(self):
        f, s, rv = run("lancaster_mover.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual(s["ohio"]["form_it1040"]["school_district_tax"], 736)


if __name__ == "__main__":
    unittest.main()
