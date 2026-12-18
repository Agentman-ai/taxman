"""Ohio IT 1040: every expected amount below was worked by hand from the 2025 Ohio IT 1040 / SD 100 instructions and
the 2025 schedules (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import oh_it1040 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, **oh):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["ohio"] = {**f.get("ohio", {}), **oh}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


class Rules(unittest.TestCase):
    def test_brackets(self):
        # Booklet p. 18 example: $68,050 -> $342 + 2.75% x $42,000 = $1,497. Up to $26,050 no tax; above $100,000,
        # $2,394.32 + 3.125% of the excess
        self.assertEqual(m.bracket_tax(68050, C), 1497)
        self.assertEqual(m.bracket_tax(26050, C), 0)
        self.assertEqual(m.bracket_tax(26051, C), 342)
        self.assertEqual(m.bracket_tax(100000, C), 2376)       # 342 + 2.75% x 73,950 = 2,375.63 (the table's own step)
        self.assertEqual(m.bracket_tax(100001, C), 2394)
        self.assertEqual(m.bracket_tax(121200, C), 3057)       # 2,394.32 + 662.50

    def test_exemption_table(self):
        # Booklet Line 4: $40,000 or less $2,400; $40,001-$80,000 $2,150; $80,001-$749,999 $1,900; $750,000+ $0;
        # example: MAGI $75,000, three exemptions = $6,450
        for magi, want in ((40000, 2400), (40001, 2150), (75000, 2150), (80001, 1900), (749999, 1900), (750000, 0)):
            self.assertEqual(m.table(C["exemption"]["value"], magi), want, magi)
        self.assertEqual(3 * m.table(C["exemption"]["value"], 75000), 6450)


class Households(unittest.TestCase):
    def test_columbus_couple(self):
        f, r = case("columbus_mfj.json")
        # AGI 130,000 + 1,500 interest = 131,500. Deductions: Treasury interest 600 (Line 26), 529 contribution
        # 5,000 capped at 4,000 (Line 37) = 4,600. Ohio AGI 126,900; MAGI over 80,000: 3 x 1,900 = 5,700; base 121,200
        self.assertEqual(lines(r, "1", "2b", "3", "4", "5"), (131500, 4600, 126900, 5700, 121200))
        # Tax 2,394.32 + 3.125% x 21,200 = 3,056.82 -> 3,057. Joint filing credit: MAGI less exemptions 121,200 -> 5%
        # x 3,057 = 152.85 -> 153. Tax 2,904; withheld 2,100 + 1,000 = 3,100; refund 196
        self.assertEqual(r["schedule_credits"]["12"], 153)
        self.assertEqual(lines(r, "8c", "9", "10", "14", "26"), (3057, 153, 2904, 3100, 196))

    def test_dayton_retiree(self):
        f, r = case("dayton_retiree.json")
        # AGI 52,625 = interest 1,500 + pension 36,000 + taxable Social Security 15,125. Deduct Social Security 15,125;
        # medical worksheet: premiums while on Medicare 2,400 + care 3,200 = 5,600 less 7.5% x 52,625 (3,947) = 1,653
        A = r["schedule_adjustments"]
        self.assertEqual((A["16"], A["44"], A["47"]), (15125, 1653, 16778))
        # Ohio AGI 35,847; one exemption 2,400; base 33,447; tax 342 + 2.75% x 7,397 = 545.42 -> 545
        self.assertEqual(lines(r, "3", "4", "5", "8c"), (35847, 2400, 33447, 545))
        # Credits: retirement income 36,000 -> $200; senior citizen $50; exemption credit none (MAGI less exemptions
        # 33,447 is not under 30,000). Tax 295; withheld 600; refund 305
        CR = r["schedule_credits"]
        self.assertEqual((CR["2"], CR["4"], CR["9"], CR["40"]), (200, 50, 0, 250))
        self.assertEqual(lines(r, "10", "26"), (295, 305))

    def test_akron_parent(self):
        f, r = case("akron_parent.json")
        # AGI 31,000; three exemptions x 2,400 = 7,200; base 23,800 is under 26,050: no tax; withheld 250 refunded
        self.assertEqual(lines(r, "3", "4_count", "4", "5", "8c", "26"), (31000, 3, 7200, 23800, 0, 250))
        self.assertIsNone(r["schedule_credits"])

    def test_cincinnati_business_income(self):
        f, r = case("cincinnati_freelancer.json")
        # Schedule C profit 60,000 is all deducted (under $250,000); AGI 95,761 (after half of SE tax, 4,239)
        B = r["schedule_business"]
        self.assertEqual((B["2"], B["11"], B["13"], B["15"]), (60000, 60000, 60000, 0))
        # Ohio AGI 35,761; MAGI adds back the 60,000: 95,761 -> exemption 1,900; base 33,861;
        # tax 342 + 2.75% x 7,811 = 556.80 -> 557; payments 700 withheld + 400 estimated; refund 543
        self.assertEqual(r["magi"], 95761)
        self.assertEqual(lines(r, "3", "4", "5", "8c", "17", "26"), (35761, 1900, 33861, 557, 1100, 543))

    def test_resident_credit_stated(self):
        f, r = case("cleveland_consultant.json")
        # Tax: one exemption 2,150 (MAGI 60,000); base 57,850; 342 + 2.75% x 31,800 = 1,216.50 -> 1,217.
        # IT RC: 20,000 / 60,000 = 0.3333 (four places, not rounded); x 1,217 = 405.63 -> 406; less than 900: 406
        R = r["it_rc"]
        self.assertEqual((R["4"], R["5"], R["6"], R["7"]), (Decimal("0.3333"), 1217, 406, 406))
        # Tax 811 + use tax 40 = 851; withheld 1,100; refund 249
        self.assertEqual(lines(r, "10", "12", "13", "26"), (811, 40, 851, 249))

    def test_resident_credit_from_it203(self):
        f, r = case("toledo_ny_commuter.json")
        # All wages taxed by New York: ratio 1.0000; the credit is the whole Ohio tax after credits
        R = r["it_rc"]
        self.assertEqual(R["4"], Decimal(1))
        self.assertEqual((R["7"], r["lines"]["10"]), (r["schedule_credits"]["37"], 0))

    def test_reciprocal_state(self):
        f, r = case("cleveland_consultant.json", other_states=[{"state": "PA", "income": 20000, "tax": 614}])
        self.assertIsNone(r["it_rc"])
        self.assertTrue(any("reciprocal" in n for n in r["notes"]))

    def test_checklist(self):
        f, r = case("cleveland_consultant.json")
        c = m.review_checklist(r, f)
        self.assertIn("IT RC", c[1])
        self.assertIn("P.O. BOX 2679", c[2])


if __name__ == "__main__":
    unittest.main()
