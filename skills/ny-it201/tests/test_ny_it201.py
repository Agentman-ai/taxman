"""New York IT-201: every expected amount below was worked by hand from the 2025 IT-201-I, IT-196-I, IT-213, IT-215,
IT-216 and IT-270 instructions (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
import ny_it201 as m
import pipeline

C = m.load_rules(2025)


def fed(facts):
    """The federal result the way taxman prepare builds it (W-2s expanded into wage facts)."""
    sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
    from agentman_taxman.cli import from_w2s
    return pipeline.run({"tax_year": 2025, "facts": from_w2s(facts)})


def case(name):
    f = json.load(open(os.path.join(HERE, "data", name)))
    return f, m.run(f, fed(f), 2025)


class Tables(unittest.TestCase):
    def test_nyc_tax_table_is_the_midpoint_by_the_rate_schedule(self):
        rows = m.load_rules(2025, "nyc_tax_table.json")["rows"]
        self.assertEqual(len(rows), 1302)
        for lo, hi, *taxes in rows:
            if lo == 0:
                continue
            for st, t in zip(("single", "mfj", "hoh"), taxes):
                mid = Decimal(lo + hi) / 2
                self.assertEqual(m.dollars(m.SC.bracket_tax(mid, C["nyc_rate_schedule"]["value"][st])), t, (lo, hi, st))

    def test_nys_tax_table_rows_are_contiguous_and_used_below_65000(self):
        rows = m.load_rules(2025, "nys_tax_table.json")["rows"]
        self.assertEqual(len(rows), 1302)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(rows, rows[1:])))
        self.assertEqual(m.nys_tax(10800, 24000, "hoh", C, 2025)[:2], (433, "tax_table"))     # 10,825 x 4%
        self.assertEqual(m.nys_tax(23625, 24000, "mfj", C, 2025)[0], 978)                     # printed table (976.25 base)
        self.assertEqual(m.nys_tax(65000, 90000, "single", C, 2025)[:2], (3411, "rate_schedule"))   # 600 + 5.5% x 51,100 = 3,410.50

    def test_recapture_worksheets(self):
        # MFJ, NYAGI 165,600, TI 134,100: worksheet 1, AGI over 157,650 -> 5.5% x 134,100 = 7,375.50
        self.assertEqual(m.nys_tax(134100, 165600, "mfj", C, 2025)[0], 7376)
        # MFJ, NYAGI 120,000, TI 100,000: 1,202 + 5.5% x 72,100 = 5,167.5; flat 5,500; 332.5 x 0.2470 = 82.13 -> 5,249.63
        self.assertEqual(m.nys_tax(100000, 120000, "mfj", C, 2025)[0], 5250)
        # single, TI 369,249, NYAGI 400,000: worksheet 8: 12,356 + 6.85% x 153,849 = 22,894.66 + 568 + 1,831 x 1 = 25,293.66
        self.assertEqual(m.nys_tax(369249, 400000, "single", C, 2025)[0], 25294)
        # NYAGI over $25 million: 10.9% of taxable income
        self.assertEqual(m.nys_tax(30000000, 30000000, "single", C, 2025)[0], 3270000)


class BrooklynFamily(unittest.TestCase):
    """MFJ, NYC, W-2s 120,000 + 45,000, itemizing, children 2 and 8."""
    def test_return(self):
        f, r = case("brooklyn_mfj.json")
        L = r["lines"]
        self.assertEqual(L["33"], 165600)                       # 166,000 less 400 Treasury interest
        self.assertEqual(L["34"], 29500)                        # IT-196: 43,600 less 14,100 state income tax
        self.assertEqual(L["38"], 134100)                       # less 2 x 1,000 dependent exemptions
        self.assertEqual(L["39"], 7376)
        self.assertEqual(L["47a"], 4973)                        # 3,264 + 3.876% x 44,100
        self.assertEqual((L["69"], L["69a"]), (125, 294))       # 37 + 0.228% x 112,500 = 293.50
        self.assertEqual(L["63"], 406)                          # 1,000 + 330 less 1.65% x 56,000 = 924
        self.assertEqual(L["59"], 34)                           # chart, FAGI 150,001-200,000
        self.assertEqual((L["72"], L["73"]), (8600, 5400))
        self.assertEqual(r["summary"]["refund"], 2442)
        self.assertEqual(r["open_items"], []); self.assertEqual(r["out_of_scope"], [])


class BronxHeadOfHousehold(unittest.TestCase):
    """HOH, NYC, wages 24,000, children 3 and 9, $4,000 child care ($2,500 for the 3-year-old)."""
    def test_return(self):
        f, r = case("bronx_hoh.json")
        L = r["lines"]
        self.assertEqual(L["38"], 10800)                        # 24,000 - 11,200 - 2,000
        self.assertEqual(L["39"], 433)
        self.assertEqual(L["40"], 70)                           # table 2, 22,000-25,000, 3 people
        self.assertEqual(L["47a"], 333)                         # NYC table: 10,825 x 3.078% = 333.19
        self.assertEqual(L["63"], 1330)
        self.assertEqual(r["it215"]["lines"]["12"], 2103)       # 30% of federal EIC 7,010
        self.assertEqual(L["65"], 2033)                         # less the household credit, 70
        self.assertEqual(L["70"], 1052)                         # 15% of 7,010 = 1,051.50
        self.assertEqual(r["it216"]["lines"]["14"], 1320)       # 4,000 x 0.30 x 1.100
        self.assertEqual(L["64"], 1939)                         # + NYC: 1,320 x 0.6250 x 0.750 = 618.75
        self.assertEqual((L["69"], L["69a"]), (63, 18))
        self.assertIsNone(r["it270"])                           # NYC EIC already exceeds the NYC tax
        self.assertEqual(r["summary"]["refund"], 6189)


class AlbanySingle(unittest.TestCase):
    """Single, upstate, wages 400,000, itemizing: the IT-196 line 40 limit, line 41 ratio, line 46 adjustment."""
    def test_return(self):
        f, r = case("albany_single.json")
        I = r["it196"]["lines"]
        self.assertEqual(r["it196"]["line_40_worksheet"]["9"], 1779)   # 3% x (400,000 - 340,700)
        self.assertEqual(I["40"], 65221)
        self.assertEqual(I["41"], 24220)                        # 25,000 - 25,000 x 0.0312
        self.assertEqual(I["46"], 10250)                        # 25% x 41,001
        self.assertEqual(r["lines"]["34"], 30751)
        self.assertEqual(r["lines"]["39"], 25294)
        self.assertEqual(r["lines"]["47a"], 0)                  # not a city resident
        self.assertEqual(r["lines"]["59"], 70)                  # 0.0175% of 400,000
        self.assertEqual(r["summary"]["amount_owed"], 364)


class YonkersRetirees(unittest.TestCase):
    """MFJ, Yonkers, pension 30,000 (70), IRA 15,000 (65), Social Security, interest 60,000."""
    def test_return(self):
        f, r = case("yonkers_retirees.json")
        L = r["lines"]
        self.assertEqual(L["27"], L["15"])                      # Social Security not taxed
        self.assertEqual(L["29"], 35000)                        # 20,000 + 15,000
        self.assertEqual(L["39"], 2636)                         # table: 1,202 + 5.5% x 26,075
        self.assertEqual(L["55"], 442)                          # 16.75% x 2,636 = 441.53
        self.assertEqual(r["summary"]["amount_owed"], 778)


class Asks(unittest.TestCase):
    def test_missing_answers_become_questions(self):
        f = json.load(open(os.path.join(HERE, "data", "brooklyn_mfj.json")))
        f["new_york"] = {"nyc_resident": True}
        r = m.run(f, fed(f), 2025)
        ids = {x["gap_id"] for x in r["open_items"]}
        self.assertTrue({"ny_use_tax", "ny_school_district", "ny_county"} <= ids)

    def test_other_state_w2_refers_out(self):
        f = json.load(open(os.path.join(HERE, "data", "albany_single.json")))
        f["w2s"][0]["box15_state"] = "NJ"
        r = m.run(f, fed(f), 2025)
        self.assertIn("ny_resident_credit", [x["item"] for x in r["out_of_scope"]])


if __name__ == "__main__":
    unittest.main()
