"""Pub. 970 (2025) chapter 2 coordination examples run as full returns: Bill (single, 28) and Jane (head of household, 28, one child of 10).
Every figure the publication prints is checked: AGI, taxable income, tax before credits, the American opportunity credit
(refundable and nonrefundable), additional child tax credit, earned income credit and the refund or amount owed."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid):
    with open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json")) as fh:
        return pipeline.run(json.load(fh))
def key(r):
    v = r["values"]
    return (v["agi"], v["taxable_income"], v["tax"], v["american_opportunity_credit"], r["education_credits"], v["additional_child_credit"], v["earned_income_credit"], v["refund"], v["amount_owed"])
class T(unittest.TestCase):
    def test_bill(self):
        # Ex. 1: AGI 39,250, taxable income 23,500, tax 2,585, credit 2,500, tax after credits 85
        self.assertEqual(key(run("pub970-bill-no-scholarship")), (39250, 23500, 2585, 1000, 1500, 0, 0, 0, 85))
        # Ex. 3: 4,000 of the scholarship included: AGI 43,250, taxable income 27,500, tax 3,065, credit 2,500, tax after credits 565
        self.assertEqual(key(run("pub970-bill-4000-included")), (43250, 27500, 3065, 1000, 1500, 0, 0, 0, 565))
    def test_jane_table(self):
        # scholarship 5,500 against 6,000 of expenses; AOC refundable / nonrefundable, ACTC 1,700, EIC, total refund
        cases = {"excluded": (24125, 500, 51, 200, 51, 1700, 4204, 6104, 0),
                 "all-included": (29625, 6000, 603, 1000, 603, 1700, 3325, 6025, 0),
                 "3500-included": (27625, 4000, 403, 1000, 403, 1700, 3645, 6345, 0),
                 "1500-included": (25625, 2000, 201, 800, 201, 1700, 3964, 6464, 0)}
        for tag, want in cases.items():
            with self.subTest(tag=tag):
                self.assertEqual(key(run(f"pub970-jane-scholarship-{tag}")), want)
if __name__ == "__main__": unittest.main()
