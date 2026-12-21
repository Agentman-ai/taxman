"""New Jersey NJ-1040: every expected amount below was worked by hand from the 2025 NJ-1040 instructions, Schedule NJ-COJ
and the tax table (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
import nj_1040 as m
import pipeline

C = m.load_rules(2025)


def fed(facts):
    sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
    from agentman_taxman.cli import from_w2s
    return pipeline.run({"tax_year": 2025, "facts": from_w2s(facts)})


def case(name):
    f = json.load(open(os.path.join(HERE, "data", name)))
    return f, m.run(f, fed(f), 2025)


class Tables(unittest.TestCase):
    def test_every_parsed_row_of_the_2025_tax_table(self):
        rows = json.load(open(os.path.join(HERE, "data", "tax_table_2025.json")))["rows"]
        self.assertEqual(len(rows), 1824)
        for lo, hi, single, joint in rows:
            x = lo + 25 if lo else 25
            self.assertEqual(m.tax(x, "single", C)[0] if x >= 1 else 0, single, (lo, hi))
            self.assertEqual(m.tax(x, "mfj", C)[0], joint, (lo, hi))

    def test_rate_schedules(self):
        self.assertEqual(m.tax(181520, "mfj", C), (7520, "tax_rate_schedule"))       # 181,520 x 6.37% - 4,042.50
        self.assertEqual(m.tax(600000, "single", C)[0], 38694)                        # 600,000 x 8.97% - 15,126.25 = 38,693.75
        self.assertEqual(m.tax(1500000, "mfj", C)[0], 126408)                         # 1,500,000 x 10.75% - 34,842.50 = 126,407.50

    def test_joint_35_percent_bracket_uses_the_table_not_the_printed_subtraction(self):
        self.assertEqual(m.tax(70125, "mfj", C)[0], 1299)                             # 1,295 + 3.5% x 125 = 1,299.375 (table)


class Hoboken(unittest.TestCase):
    """MFJ, renters, one W-2 from New York (taxed there), one from New Jersey, a child of 3."""
    def test_return(self):
        f, r = case("hoboken.json")
        L = r["lines"]
        self.assertEqual((L["15"], L["16a"], L["16b"]), (190000, 1500, 500))         # Treasury interest exempt
        self.assertEqual(r["exemptions"]["13"], 3500)                                 # 2 x 1,000 + 1,500
        self.assertEqual(L["40a"], 6480)                                              # 18% of 36,000 rent
        c = r["coj"]
        self.assertEqual(c["3"], Decimal("0.6788512"))                                # 130,000 / 191,500
        self.assertEqual((c["7A"], c["8A"], c["7B"], c["8B"]), (7520, 5105, 7933, 5385))
        self.assertEqual((L["41"], L["56"]), (6480, 0))                               # deduction: 2,548 - 2,415 = 133 >= 50
        self.assertEqual((L["42"], L["43"], L["44"], L["44_code"]), (181520, 7520, 5105, "32"))
        self.assertEqual(L["65"], 0)                                                  # taxable income over $80,000
        self.assertEqual(r["summary"]["amount_owed"], 515)                            # 2,415 - 1,900 withheld


class Newark(unittest.TestCase):
    """Head of household, wages 28,000, a child of 4, child care, renter."""
    def test_return(self):
        f, r = case("newark.json")
        L = r["lines"]
        self.assertEqual((L["39"], L["40a"], L["41"], L["42"]), (25500, 2808, 2808, 22692))   # tax 327 vs 377: deduction
        self.assertEqual(L["43"], 327)                                                # 280 + 1.75% x 2,675 = 326.81
        self.assertEqual(L["51"], 44)                                                 # chart, $15,001-$30,000
        self.assertEqual(L["58"], 1432)                                               # 40% of 3,581
        self.assertEqual(L["64"], 219)                                                # 50% of the federal credit allowed, 438
        self.assertEqual((L["65_count"], L["65"]), (1, 1000))                         # born 2021, taxable income under $30,000
        self.assertEqual(r["summary"]["refund"], 2530)


class Retirees(unittest.TestCase):
    """MFJ, 70 and 68, pension 60,000 and IRA 30,000, Social Security, interest 4,000, a veteran, homeowners."""
    def test_return(self):
        f, r = case("retirees.json")
        L = r["lines"]
        self.assertEqual((L["27"], L["28a"], L["28b"], L["29"]), (94000, 90000, 4000, 0))   # Social Security not income; Worksheet D
        self.assertEqual(r["exemptions"]["13"], 10000)                                # 2,000 + 2,000 senior + 6,000 veteran
        self.assertEqual((L["43"], L["56"]), (0, 50))                                 # under the filing threshold; 65+: the credit
        self.assertEqual(r["summary"]["refund"], 50)


class Princeton(unittest.TestCase):
    """Single, 64, wages 42,000 and a pension of 70,000: the 37.5% exclusion tier and the $15,000 property tax cap."""
    def test_return(self):
        f, r = case("princeton_single.json")
        L = r["lines"]
        self.assertEqual((L["27"], L["28a"], L["28b"]), (112000, 26250, 0))           # 37.5% of 70,000; wages over $3,000
        self.assertEqual((L["40a"], L["41"], L["42"], L["43"]), (16000, 15000, 69750, 2363))
        self.assertEqual(L["51"], 106)
        self.assertEqual(r["summary"]["amount_owed"], 969)


class Asks(unittest.TestCase):
    def test_missing_answers_become_questions(self):
        f = json.load(open(os.path.join(HERE, "data", "hoboken.json")))
        f["new_jersey"] = {}
        r = m.run(f, fed(f), 2025)
        ids = {x["gap_id"] for x in r["open_items"]}
        self.assertTrue({"nj_use_tax", "nj_county_code", "nj_property", "nj_health_coverage", "nj_coj"} <= ids)


class LossesDontCarryOver(unittest.TestCase):
    """2025 NJ-1040 instructions, page 12: losses can't be carried back or forward (Schedule NJ-DOP)."""
    def run_with(self, **k):
        f = {**json.load(open(os.path.join(HERE, "data", "trenton_carryover.json"))), **k}
        f = {a: b for a, b in f.items() if b is not None}
        return f, m.run(f, fed(f), 2025)

    def test_capital_loss_carryover(self):
        # Gains 200,000 + 20,000 = 220,000 whatever the federal carryover. Gross income: bank interest 20,000 (Treasury
        # 10,000 exempt) + dividends 80,000 + 220,000 = 320,000; less 1,000 exemption and 15,000 property tax = 304,000;
        # x 6.37% - 2,126.25 = 17,238.55 -> 17,239 (Table A, $75,000-$500,000)
        for carry in (50000, None):
            f, r = self.run_with(long_term_carryover=carry)
            L = r["lines"]
            self.assertEqual((L["19"], L["29"], L["42"], L["43"]), (220000, 320000, 304000, 17239), carry)
            self.assertEqual(any("carryover ($50,000)" in n for n in r["notes"]), bool(carry))
        f, r = self.run_with(short_term_carryover=30000)
        self.assertEqual(r["lines"]["19"], 220000)

    def test_carryover_bigger_than_the_gain(self):
        # Federal line 7a is a 3,000 loss (220,000 - 400,000); New Jersey still taxes the 220,000
        f, r = self.run_with(long_term_carryover=400000)
        self.assertEqual(r["lines"]["19"], 220000)

    def test_current_year_loss_makes_no_entry(self):
        f = json.load(open(os.path.join(HERE, "data", "trenton_carryover.json")))
        sales = [{**f["sales"][0], "proceeds": 50000}]                    # a 50,000 loss
        f, r = self.run_with(sales=sales, long_term_carryover=None)
        self.assertEqual((r["lines"]["19"], r["dop"]["rows"][0]["gain"], r["dop"]["4"]), (0, -50000, 0))

    def test_no_dispositions(self):
        f, r = self.run_with(sales=None, long_term_carryover=None)
        self.assertIsNone(r["dop"])
        self.assertNotIn("NJ-DOP", " ".join(m.review_checklist(r, f)))

    def test_distributions_without_schedule_d(self):
        f = json.load(open(os.path.join(HERE, "data", "trenton_carryover.json")))
        div = [{**f["dividends"][0], "box2a_cap_gain_dist": 4000}]
        f, r = self.run_with(sales=None, long_term_carryover=None, dividends=div)
        self.assertEqual((r["lines"]["19"], r["dop"]["2"], r["dop"]["rows"]), (4000, 4000, []))

    def test_prior_year_passive_loss(self):
        # Rent 30,000 - repairs 10,000 = 20,000 with or without 8,000 of passive loss carried in on Form 8582
        for prior in (0, 8000):
            p = [{"name": "Duplex", "type": 1, "address": "5 Oak St, Trenton, NJ 08601", "fair_rental_days": 365, "personal_use_days": 0,
                  "active_participation": True, "rents": 30000, "expenses": {"16": 10000}, "prior_unallowed": prior}]
            f, r = self.run_with(sales=None, long_term_carryover=None, properties=p)
            self.assertEqual(r["lines"]["23"], 20000, prior)

    def test_schedule_nj_dop_pdf(self):
        import tempfile, fill_nj
        from pypdf import PdfReader
        f, r = self.run_with()
        with tempfile.TemporaryDirectory() as d:
            o = fill_nj.fill(r, f, 2025, d)
            path = [p for p in o["files"] if p.endswith("njdop.pdf")][0]
            v = {k: x.get("/V") for k, x in PdfReader(path).get_fields().items()}
            self.assertEqual((v["f1"].replace(",", ""), v["f2"].replace(",", ""), v["Date sold mmddyyyy1"]), ("200000", "20000", "06/02/2025"))
            self.assertEqual([x for k, x in v.items() if k.startswith("Net Gains Add")][0].replace(",", ""), "220000")
            many = {**r, "dop": {**r["dop"], "rows": r["dop"]["rows"] * 4}}
            fill_nj.fill(many, f, 2025, d)
            v = {k: x.get("/V") for k, x in PdfReader(path).get_fields().items()}
            self.assertEqual((v["Kind of property and description1"], v["f1"].replace(",", "")), ("8 sales: list enclosed", "880000"))


if __name__ == "__main__":
    unittest.main()
