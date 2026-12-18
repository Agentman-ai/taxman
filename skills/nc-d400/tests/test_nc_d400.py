"""North Carolina D-400: every expected amount below was worked by hand from the 2025 D-401 instructions and the
2025 D-400 schedules (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import nc_d400 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, **nc):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["north_carolina"] = {**f.get("north_carolina", {}), **nc}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


class Rules(unittest.TestCase):
    def test_child_deduction_table(self):
        for st, agi, want in (("mfj", 40000, 3000), ("mfj", 111000, 1000), ("mfj", 140001, 0), ("hoh", 30001, 2500),
                              ("hoh", 105000, 500), ("single", 20000, 3000), ("single", 70001, 0), ("qss", 60000, 2500)):
            self.assertEqual(m.child_deduction_each(st, agi, C), want, (st, agi))

    def test_use_tax_table(self):
        # "At least / but less than": 0-2,200 $1; 2,200 is the next row; 45,200 and over, Line 14 x .000675
        for x, want in ((0, 1), (2199, 1), (2200, 2), (45199, 30), (45200, 31), (83100, 56)):
            self.assertEqual(m.use_tax_table(x, C), want, x)


class Households(unittest.TestCase):
    def test_raleigh_family(self):
        f, r = case("raleigh_mfj.json")
        # AGI 111,000; Schedule S deducts Treasury interest 400. Child deduction: joint, AGI over 100,000 up to
        # 120,000 is $1,000 x 2 = 2,000. Standard deduction 25,500. 111,000 - 400 - 2,000 - 25,500 = 83,100;
        # x 4.25% = 3,531.75 -> 3,532. Use tax by table 83,100 x .000675 = 56. Withheld 2,900 + 1,400; refund 712
        self.assertEqual(lines(r, "6", "9", "10a", "10b", "11", "14", "15", "18", "20a", "20b", "34"),
                         (111000, 400, 2, 2000, 25500, 83100, 3532, 56, 2900, 1400, 712))

    def test_charlotte_itemizer(self):
        f, r = case("charlotte_itemizer.json")
        # Schedule A: mortgage interest 18,000 + property tax 5,000 = 23,000, limited to 20,000; charity 4,000;
        # 24,000 beats the 12,750 standard deduction. 95,000 - 24,000 = 71,000 x 4.25% = 3,017.50 -> 3,018; refund 582
        A = r["schedule_a"]
        self.assertEqual((A["3"], A["5"], A["6"], A["10"]), (23000, 20000, 4000, 24000))
        self.assertTrue(r["lines"]["11_itemized"])
        self.assertEqual(lines(r, "11", "14", "15", "34"), (24000, 71000, 3018, 582))

    def test_asheville_retirees(self):
        f, r = case("asheville_retirees.json")
        # AGI 100,200 = interest 2,500 + IRA 20,000 + state pension 42,000 + taxable Social Security 35,700.
        # Schedule S: Social Security 35,700 + Bailey (vested state pension) 42,000 = 77,700. 100,200 - 77,700 -
        # 25,500 = -3,000: negative taxable income, no tax; withholding 1,500 refunded
        self.assertEqual(r["schedule_s"]["41"], 77700)
        self.assertEqual(lines(r, "6", "9", "14", "15", "34"), (100200, 77700, -3000, 0, 1500))

    def test_credit_from_it203(self):
        f, r = case("durham_ny_commuter.json")
        # 140,000 - 12,750 = 127,250 x 4.25% = 5,408.13 -> 5,408. D-400TC: all income taxed by New York, 1.0000;
        # the lesser of 5,408 and New York's 7,719: credit 5,408
        T = r["d400tc"]
        self.assertEqual((T["1"], T["2"], T["3"], T["5"], T["7a"], T["20"]), (140000, 140000, Decimal(1), 5408, 5408, 5408))
        self.assertEqual(lines(r, "15", "16", "19"), (5408, 5408, 0))

    def test_credit_partial(self):
        f, r = case("charlotte_itemizer.json", other_states=[{"state": "SC", "income": 30000, "tax": 1500}])
        # 30,000 / 95,000 = 0.3158; 3,018 x 0.3158 = 953.08 -> 953, less than 1,500
        T = r["d400tc"]
        self.assertEqual((T["3"], T["5"], T["20"]), (Decimal("0.3158"), 953, 953))

    def test_checklist(self):
        f, r = case("charlotte_itemizer.json")
        c = m.review_checklist(r, f)
        self.assertIn("Schedule A", c[1])
        self.assertIn("PO BOX R", c[2])


if __name__ == "__main__":
    unittest.main()
