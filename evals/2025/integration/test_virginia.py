"""Made-up Virginia residents through taxman prepare and review. Values worked by hand in
skills/va-760/tests/test_va_760.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli

DATA = os.path.join(HERE, "..", "..", "..", "skills", "va-760", "tests", "data")


def run(name):
    f = {**json.load(open(os.path.join(DATA, name))), "main_home_in_us": True}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "facts.json")
    json.dump(f, open(p, "w"))
    return f, cli.prepare(p, os.path.join(d, "out")), cli.review_return(p, os.path.join(d, "out"))


class Virginia(unittest.TestCase):
    def test_couple(self):
        f, s, rv = run("arlington_mfj.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual([x["form"] for x in cli.state_returns(f)], ["Form 760"])
        va = s["virginia"]["form_760"]
        self.assertEqual((va["tax"], va["spouse_tax_adjustment"], va["amount_owed"]), (7419, 259, 160))
        self.assertTrue(rv["virginia"]["ready_to_file"])

    def test_itemizer_with_osc(self):
        f, s, rv = run("alexandria_itemizer.json")
        self.assertEqual(cli.check(f), [])
        va = s["virginia"]["form_760"]
        self.assertEqual((va["deductions"], va["credits"], va["refund"]), (35000, 600, 2348))

    def test_retirees(self):
        f, s, rv = run("roanoke_retirees.json")
        self.assertEqual(cli.check(f), [])
        self.assertEqual(s["virginia"]["form_760"]["refund"], 1030)


if __name__ == "__main__":
    unittest.main()
