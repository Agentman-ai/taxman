"""A made-up California couple through taxman prepare and review: the federal packet plus Form 540 and Schedule CA,
the California section of the review, and the check that knows the California facts. Values worked by hand in
skills/ca-540/tests/test_ca_pdf.py."""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "ca-540", "tests"))
from agentman_taxman import cli
from test_ca_pdf import FACTS


class California(unittest.TestCase):
    def test_prepare_and_review(self):
        f = {**FACTS, "tax_year": 2025, "digital_assets": False, "main_home_in_us": True}
        self.assertEqual(cli.check(f), [])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            s = cli.prepare(p, os.path.join(d, "out"))
            ca = s["california"]
            self.assertEqual(ca["form_540"], {"california_agi": 201800, "taxable_income": 173300, "total_tax": 8213, "payments": 10700, "refund": 2462, "amount_owed": 0})
            self.assertEqual(ca["open_questions"], [])
            self.assertTrue(os.path.exists(ca["packet"]))
            self.assertEqual(json.load(open(ca["result"]))["lines"]["115"], 2462)
            rv = cli.review_return(p, os.path.join(d, "out"))
            self.assertTrue(rv["california"]["ready_to_file"])
            self.assertIn("PO BOX 942840", rv["california"]["checklist"][3])

    def test_estimate_2026_says_california_is_not_included(self):
        f = {**FACTS, "tax_year": 2026, "digital_assets": False}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "facts.json")
            json.dump(f, open(p, "w"))
            e = cli.estimate(p, os.path.join(d, "out"))
            self.assertTrue(any(n.startswith("California: the 2026 estimate is federal only") for n in e["notes"]))


if __name__ == "__main__":
    unittest.main()
