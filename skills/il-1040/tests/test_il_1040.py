"""Illinois IL-1040: every expected amount below was worked by hand from the 2025 IL-1040 instructions and the 2025
schedule instructions (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import il_1040 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, **il):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["illinois"] = {**f.get("illinois", {}), **il}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


class Rules(unittest.TestCase):
    def test_exemption_chart(self):
        # IL-1040 Line 10a chart: nobody can claim you $2,850 ($5,700 joint); claimable with base income above $2,850, $0
        self.assertEqual(m.exemption_10a("single", 0, 50000, C), 2850)
        self.assertEqual(m.exemption_10a("single", 1, 2850, C), 2850)
        self.assertEqual(m.exemption_10a("single", 1, 2851, C), 0)
        self.assertEqual(m.exemption_10a("mfj", 0, 90000, C), 5700)
        self.assertEqual(m.exemption_10a("mfj", 1, 4000, C), 2850)     # one spouse claimable, base above $2,850
        self.assertEqual(m.exemption_10a("mfj", 2, 5700, C), 5700)
        self.assertEqual(m.exemption_10a("mfj", 2, 5701, C), 0)

    def test_use_tax_table(self):
        # UT Table: $0-$10,000 $3 ... $75,001-$100,000 $44; above $100,000, AGI x 0.05%
        for agi, want in ((0, 3), (10000, 3), (10001, 8), (50000, 23), (50001, 31), (100000, 44), (100001, 50), (152000, 76)):
            self.assertEqual(m.use_tax_table(agi, C), want, agi)


class Households(unittest.TestCase):
    def test_naperville_couple(self):
        f, r = case("naperville_mfj.json")
        # Line 1 AGI 150,000 wages + 2,000 interest = 152,000. Schedule M: Bright Start 6,000 + 6,000 = 12,000 (under the
        # $20,000 joint cap) + Treasury interest 800 = 12,800 (Line 7). Base income 139,200.
        self.assertEqual(lines(r, "1", "7", "9"), (152000, 12800, 139200))
        # Exemptions 2 x 2,850 + 2 dependents x 2,850 = 11,400; net 127,800; tax 127,800 x 4.95% = 6,326.10 -> 6,326
        self.assertEqual(lines(r, "10", "11", "12"), (11400, 127800, 6326))
        # Schedule ICR: property tax 9,600 x 5% = 480; K-12 (650 + 800 - 250) x 25% = 300; credits 780
        I = r["schedule_icr"]
        self.assertEqual((I["4g"], I["5"], I["7c"], I["7d"], I["13"]), (480, 480, 1200, 300, 780))
        # Use tax by table: 152,000 x 0.05% = 76; total tax 5,546 + 76 = 5,622; withheld 4,600 + 2,400 = 7,000; refund 1,378
        self.assertEqual(lines(r, "19", "21", "24", "25", "38", "41"), (5546, 76, 5622, 7000, 1378, 0))

    def test_peoria_single_parent(self):
        f, r = case("peoria_single_parent.json")
        # AGI 24,000; exemptions 2,850 + one dependent 2,850 = 5,700; net 18,300; tax x 4.95% = 905.85 -> 906
        self.assertEqual(lines(r, "9", "10", "11", "14"), (24000, 5700, 18300, 906))
        # Federal EIC 4,220 (one child, head of household); Illinois EITC 20% = 844; child (born 2018) under 12:
        # child tax credit 40% x 844 = 337.60 -> 338. Payments 900 + 844 + 338 = 2,082; refund 2,082 - 906 = 1,176
        self.assertEqual(r["schedule_il_e"]["eitc"]["6"], 4220)
        self.assertEqual(lines(r, "29", "30", "31", "38"), (844, 338, 2082, 1176))

    def test_springfield_retirees(self):
        f, r = case("springfield_retirees.json")
        # AGI 93,700 = interest 3,000 + IRA 15,000 + pension 40,000 + taxable Social Security 35,700 (85% of 42,000).
        # Line 5 subtracts 15,000 + 40,000 + 35,700 = 90,700; base income 3,000
        self.assertEqual(lines(r, "1", "5", "9"), (93700, 90700, 3000))
        # Both born before Jan. 2, 1961: Line 10b 2 x 1,000. Exemptions 5,700 + 2,000 = 7,700 exceed base: no tax.
        self.assertEqual(lines(r, "10b", "10", "11", "14"), (2000, 7700, 0, 0))
        # Property tax credit limited to the tax (0); use tax 25 is owed
        self.assertEqual(r["schedule_icr"]["5"], 0)
        self.assertEqual(lines(r, "21", "41"), (25, 25))

    def test_income_limit(self):
        f, r = case("naperville_mfj.json")
        f2 = json.loads(json.dumps(f)); f2["w2s"][0]["box1"] = f2["w2s"][0]["box3"] = f2["w2s"][0]["box5"] = 450000
        fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f2)})
        r2 = m.run(f2, fed, 2025, {})
        # Federal AGI over $500,000 (joint): no exemptions, no property tax or K-12 credit
        self.assertGreater(r2["lines"]["1"], 500000)
        self.assertEqual(lines(r2, "10", "16"), (0, 0))

    def test_schedule_cr_stated(self):
        f, r = case("chicago_ny_consultant.json")
        # Net 120,000 - 2,850 = 117,150; tax 5,798.93 -> 5,799. Schedule CR: 40,000 / 120,000 = 0.333;
        # 5,799 x 0.333 = 1,931.07 -> 1,931, less than New York's 2,140: credit 1,931
        C_ = r["schedule_cr"]
        self.assertEqual((C_["43"], C_["51"], C_["54"], C_["55"]), (Decimal("0.333"), 2140, 1931, 1931))
        # Use tax 120,000 x 0.05% = 60; 5,799 - 1,931 + 60 = 3,928; withheld 3,000; owes 928
        self.assertEqual(lines(r, "15", "21", "24", "41"), (1931, 60, 3928, 928))

    def test_schedule_cr_from_it203(self):
        f, r = case("chicago_ny_commuter.json")
        ny = r["schedule_cr"]
        # All 140,000 of federal wages earned in New York: Column B = Column A, decimal 1.000; Illinois tax
        # (140,000 - 2,850) x 4.95% = 6,788.93 -> 6,789, less than New York's tax: credit 6,789, Illinois tax 0
        self.assertEqual((ny["43"], ny["52"], ny["54"]), (Decimal(1), 6789, 6789))
        self.assertGreater(ny["51"], 6789)
        self.assertEqual(lines(r, "15", "19"), (6789, 0))

    def test_reciprocal_state(self):
        f, r = case("chicago_ny_consultant.json", other_states=[{"state": "WI", "income_by_line": {"1": 40000}, "tax": 1800}])
        self.assertIsNone(r["schedule_cr"])
        self.assertTrue(any("reciprocal" in n for n in r["notes"]))

    def test_checklist(self):
        f, r = case("chicago_ny_consultant.json")
        c = m.review_checklist(r, f)
        self.assertIn("Schedule CR", c[1])
        self.assertIn("PO BOX 19027", c[2])
        f, r = case("peoria_single_parent.json")
        self.assertIn("PO BOX 19041", m.review_checklist(r, f)[2])


if __name__ == "__main__":
    unittest.main()
