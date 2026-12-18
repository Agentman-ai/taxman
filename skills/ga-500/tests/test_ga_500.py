"""Georgia Form 500: every expected amount below was worked by hand from the 2025 IT-511 booklet and the 2025
Form 500 and Schedule 1 (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import ga_500 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, **ga):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["georgia"] = {**f.get("georgia", {}), **ga}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


class Households(unittest.TestCase):
    def test_atlanta_itemizers(self):
        f, r = case("atlanta_mfj.json")
        # Schedule 1: Path2College 10,000 for Jada capped at 8,000 (joint) + 3,000 for Eli = 11,000; Treasury interest
        # 500; net -11,500. Georgia AGI 211,500 - 11,500 = 200,000
        self.assertEqual(r["schedule_1"]["9"], 11000)
        self.assertEqual(lines(r, "8", "9", "10"), (211500, -11500, 200000))
        # Itemized like the federal return: Schedule A 42,700 (all state tax paid to Georgia, no Line 12b);
        # 200,000 - 42,700 = 157,300; two dependents 8,000; 149,300 x 5.19% = 7,748.67 -> 7,749
        self.assertEqual(lines(r, "12a", "12b", "12c", "13", "14", "15c", "16"), (42700, 0, 42700, 157300, 8000, 149300, 7749))
        # Eligible itemizer credit $300 for each of the two taxpayers; tax 7,149; withheld 9,700; refund 2,551
        self.assertEqual(lines(r, "19", "23", "24", "46"), (600, 7149, 9700, 2551))

    def test_standard_deduction(self):
        f, r = case("atlanta_mfj.json")
        f2 = {**f, "itemized_facts": {}}
        fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f2)})
        r2 = m.run(f2, fed, 2025, {})
        # Joint standard deduction 24,000: 200,000 - 24,000 - 8,000 = 168,000 x 5.19% = 8,719.20 -> 8,719; no itemizer credit
        self.assertEqual(lines(r2, "11", "15c", "16", "19"), (24000, 168000, 8719, 0))

    def test_savannah_retirees(self):
        f, r = case("savannah_retirees.json")
        # Walter (68): interest half 2,000 + pension 48,000 = 50,000, under the $65,000 cap. June (63): interest half
        # 2,000 + IRA 30,000 = 32,000, under the $35,000 cap. Taxable Social Security 22,100 subtracted too:
        # 50,000 + 32,000 + 22,100 = 104,100, all of federal AGI; no Georgia tax; withholding 1,200 refunded
        RE = r["retirement_exclusion"]
        self.assertEqual((RE["taxpayer"]["16"], RE["taxpayer"]["17"], RE["spouse"]["16"], RE["spouse"]["17"]), (65000, 50000, 35000, 32000))
        self.assertEqual(lines(r, "8", "9", "10", "16", "46"), (104100, -104100, 0, 0, 1200))

    def test_low_income_credit(self):
        f, r = case("macon_low_income.json")
        # 18,500 - 12,000 - 4,000 = 2,500 x 5.19% = 129.75 -> 130. Low income credit: AGI $15,000-$19,999 is $5 for
        # each of 2 exemptions (Dana, Kai) = 10. Tax 120; withheld 150; refund 30
        self.assertEqual(lines(r, "15c", "16", "17a", "17b", "17c", "23", "46"), (2500, 130, 2, 5, 10, 120, 30))

    def test_other_state_credit_from_it203(self):
        f, r = case("atlanta_ny_commuter.json")
        # Worksheet: other state AGI 140,000 / Georgia AGI 140,000 = 100%; deductions 12,000 x 100% = 12,000;
        # 128,000 x 5.19% = 6,643.20 -> 6,643, less than New York's tax: credit 6,643, the whole Georgia tax
        W = r["other_state_credit"]
        self.assertEqual((W["3"], W["7"], W["8"], W["9"]), (Decimal(1), 12000, 128000, 6643))
        self.assertGreater(W["10"], 6643)
        self.assertEqual(lines(r, "16", "18", "23"), (6643, 6643, 0))

    def test_other_state_partial(self):
        f, r = case("atlanta_mfj.json", other_states=[{"state": "AL", "income": 50000, "tax": 2000}], other_state_income_taxes_on_schedule_a=0)
        # 50,000 / 200,000 = 25%; (42,700 + 8,000) x 25% = 12,675; 50,000 - 12,675 = 37,325 x 5.19% = 1,937.17 -> 1,937
        W = r["other_state_credit"]
        self.assertEqual((W["6"], W["7"], W["8"], W["9"], W["11"]), (50700, 12675, 37325, 1937, 1937))

    def test_checklist(self):
        f, r = case("savannah_retirees.json")
        c = m.review_checklist(r, f)
        self.assertIn("retirement income exclusion", c[1])
        self.assertIn("PO BOX 740392", c[2])


if __name__ == "__main__":
    unittest.main()
