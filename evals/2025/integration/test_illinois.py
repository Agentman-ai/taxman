"""Made-up Illinois residents through taxman prepare and review: the federal packet and Illinois Form IL-1040, one
with Schedule CR fed by a New York nonresident return. Values worked by hand in skills/il-1040/tests/test_il_1040.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "il-1040", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Illinois(unittest.TestCase):
    def test_family(self):
        f, s, rv = run("naperville_mfj.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IL-1040"])
        il = s["illinois"]["form_il1040"]
        self.assertEqual((il["tax"], il["credits"], il["use_tax"], il["refund"]), (6326, 780, 76, 1378))
        self.assertTrue(rv["illinois"]["ready_to_file"])

    def test_new_york_commuter(self):
        f, s, rv = run("chicago_ny_commuter.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form IT-203", "Form IL-1040"])
        il = s["illinois"]["form_il1040"]
        self.assertEqual((il["tax"], il["credits"], il["total_tax"]), (6789, 6789, 0))
        self.assertIn("Schedule CR", rv["illinois"]["checklist"][1])

    def test_parent_credits(self):
        f, s, rv = run("peoria_single_parent.json")
        il = s["illinois"]["form_il1040"]
        self.assertEqual((il["eitc"], il["child_tax_credit"], il["refund"]), (844, 338, 1176))


if __name__ == "__main__":
    unittest.main()
