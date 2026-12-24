"""Michigan MI-1040: every expected amount below was worked by hand from the 2025 MI-1040 book and forms (the arithmetic
is in each comment)."""
import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
import mi_1040 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, others=None, **mi):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["michigan"] = {**f.get("michigan", {}), **mi}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    return f, m.run(f, fed, 2025, others or {})


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


def gaps(r):
    return [o["gap_id"] for o in r["open_items"]]


def senior(born, spouse=None, pens=(), line11=0, active=0, ss=0, personal=5800, investment=0, **mi):
    facts = {"taxpayer_date_of_birth": born, "spouse_date_of_birth": spouse}
    rows = [{"payer": t, "ein": "", "code": "7", "amount": a, "type": t, "owner": "taxpayer"} for t, a in pens]
    return m.senior_deduction(facts, mi, C, spouse is not None, rows, line11, active, ss, personal, investment)


class Rules(unittest.TestCase):
    def test_use_tax(self):
        # table: 60,400 is in 50,001-75,000 = 25; 100,001 x .0004 = 40; an item of $2,000 adds 120
        self.assertEqual(m.use_tax({"use_tax": "table"}, 60400, C), 25)
        self.assertEqual(m.use_tax({"use_tax": "table"}, 100001, C), 40)
        self.assertEqual(m.use_tax({"use_tax": "table", "untaxed_purchases": {"large": 2000}}, 10000, C), 122)
        self.assertEqual(m.use_tax({"untaxed_purchases": {"small": 300}}, 60400, C), 18)
        self.assertIsNone(m.use_tax({}, 60400, C))

    def test_school_districts(self):
        self.assertEqual(m.school_district({"school_district": "ann arbor"}, 2025), ("81010", "Ann Arbor"))
        self.assertEqual(m.school_district({"school_district_code": 1010}, 2025), ("01010", "Alcona"))
        self.assertEqual(m.school_district({"school_district_code": "99999"}, 2025), (None, None))

    def test_standard_deduction_tiers(self):
        self.assertEqual(senior("1946-01-01")["25"], 20000)
        self.assertEqual(senior("1952-12-31", spouse="1960-01-01")["25"], 40000)
        # Tier 2 less military retirement 5,000 and active duty pay 1,000, plus 15,000 for an SSA-exempt pension
        self.assertEqual(senior("1950-05-05", line11=5000, active=1000, ssa_exempt_pension={"taxpayer": True})["25"], 29000)
        # Tier 3: 20,000 - Social Security 8,000 - exemption 5,800
        self.assertEqual(senior("1953-01-01", ss=8000)["26"], 6200)
        self.assertEqual(senior("1959-01-01")["26"], 14200)
        self.assertEqual(senior("1959-01-02")["26"], 0)

    def test_section_a(self):
        # born before 1946: public in full (70,000 > 65,897), so nothing is left for private
        self.assertEqual(senior("1940-01-01", pens=[("public", 70000), ("private", 9000)])["27"], 70000)
        # 65,897 - 40,000 public = 25,897 room, private 30,000 -> 65,897
        self.assertEqual(senior("1940-01-01", pens=[("public", 40000), ("private", 30000)])["27"], 65897)
        # investment income: 14,688 - 4,000 pension = 10,688
        r = senior("1940-01-01", pens=[("private", 4000)], investment=20000)
        self.assertEqual((r["27"], r["28"]), (4000, 10688))

    def test_section_d(self):
        # 65,897 x 75% = 49,422.75 -> 49,423; joint 131,794 x 75% = 98,845.5 -> 98,846
        self.assertEqual(senior("1966-12-31", pens=[("private", 60000)])["27"], 49423)
        self.assertEqual(senior("1960-01-01", spouse="1970-01-01", pens=[("private", 120000)])["27"], 98846)
        self.assertEqual(senior("1967-01-01", pens=[("private", 60000)])["27"], 0)
        # Tier 2 20,000 beats a 12,000 pension
        r = senior("1950-05-05", pens=[("private", 12000)])
        self.assertEqual((r["25"], r["27"], r["options"]), (20000, 0, {"25": 20000, "D": 12000}))

    def test_sections_b_and_c(self):
        ex, ret = {"taxpayer": True}, {"taxpayer": True}
        # born 1970, retired by 2013 from an SSA-exempt job: public 40,000 capped at 20,000 + 15,000
        r = senior("1970-01-01", pens=[("public", 40000)], ssa_exempt_pension=ex, retired_by_2013=ret)
        self.assertEqual((r["27"], r["form_4884"]["section"], r["form_4884"]["box_6b"]), (35000, "B", True))
        # born 1963, SSA exempt, not retired by 2013: Section C 15,000, but Section D (75%) gives all 40,000
        r = senior("1963-01-01", pens=[("public", 40000)], ssa_exempt_pension=ex)
        self.assertEqual((r["options"], r["27"]), ({"D": 40000, "C": 15000}, 40000))


class Returns(unittest.TestCase):
    def test_book_example(self):
        # The book's Hunter: 53,000 - 5,800 = 47,200 x 4.25% = 2,006; 10,000 / 53,000 = 19%; 2,006 x 19% = 381
        _, r = case("hunter_other_state.json")
        self.assertEqual(lines(r, "14", "16", "17", "18a", "18b", "21", "39"), (53000, 47200, 2006, 400, 381, 1625, 75))
        _, r = case("hunter_other_state.json", other_states=[{"state": "OH", "income": 10000, "tax": 400}])
        self.assertEqual(r["lines"]["18b"], 0)
        self.assertIn("reciprocal", " ".join(r["notes"]))
        _, r = case("hunter_other_state.json", other_states=[], others={"NY": {"ny_tax_for_other_states": {"income": 10000, "tax": 300}}})
        self.assertEqual(lines(r, "18a", "18b"), (300, 300))

    def test_family(self):
        # 60,400 - 4 x 5,800 = 37,200 x 4.25% = 1,581; use tax 300 x 6% = 18; federal EITC 843 x 30% = 252.9 -> 253
        # CR: 60,400 x 3.2% = 1,932.8 -> 1,933; 3,400 - 1,933 = 1,467 x 60% = 880.2; 880 + 253 + 2,000 - 1,599 = 1,534
        _, r = case("grand_rapids_family.json")
        self.assertEqual(lines(r, "9a_n", "16", "17", "24", "26", "28b", "31", "39"), (4, 37200, 1581, 18, 880, 253, 2000, 1534))
        self.assertEqual(gaps(r), [])
        _, r = case("grand_rapids_family.json", homestead={"taxable_value": 165401, "property_taxes": 9000})
        self.assertEqual(r["lines"]["26"], 0)
        # 9,000 - 1,933 = 7,067 x 60% = 4,240, limited to 1,900
        _, r = case("grand_rapids_family.json", homestead={"taxable_value": 165400, "property_taxes": 9000})
        self.assertEqual(r["lines"]["26"], 1900)

    def test_phase_out(self):
        # resources 60,400 + 5,000 child support = 65,400 -> 70%; 65,400 x 3.2% = 2,093; 3,400 - 2,093 = 1,307 x 60% = 784 x 70% = 549
        _, r = case("grand_rapids_family.json", household={"child_support_and_foster_care": 5000})
        self.assertEqual((r["cr"]["33"], r["cr"]["43"], r["lines"]["26"]), (65400, 70, 549))
        _, r = case("grand_rapids_family.json", household={"child_support_and_foster_care": 11101})
        self.assertIsNone(r["cr"])

    def test_renter(self):
        # rent 11,400 x 23% = 2,622; (28,000 + 3,600) x 3.2% = 1,011; 1,611 x 60% = 967; EITC 3,581 x 30% = 1,074
        _, r = case("lansing_renter.json")
        self.assertEqual(lines(r, "17", "26", "28b", "39"), (697, 967, 1074, 2244))
        # state assistance 3,160 of 31,600 + 3,160 = 34,760 -> 3.2% = 1,112; 1,510 x 60% = 906 x 90.91% = 824
        _, r = case("lansing_renter.json", household={"child_support_and_foster_care": 3600, "mdhhs_benefits": 3160})
        self.assertEqual((r["cr"]["41"], r["cr"]["42"]), (906, 824))

    def test_senior_renter(self):
        # Louise, 76: rent 9,360; resources 16,980 + 300 = 17,280 x 3.2% = 553; 2,153 - 553 = 1,600 x 100%
        # Worksheet 5: 9,360 - 40% x 17,280 (6,912) = 2,448, limited to 1,900
        _, r = case("escanaba_senior_renter.json")
        self.assertEqual((r["cr"]["34"], r["cr"]["38"], r["cr"]["44"], r["lines"]["39"]), (553, 1600, 1900, 1900))

    def test_consultant(self):
        # Schedule 1: 1,500 - 400 = 1,100 other states' interest + 6,358 SE tax deduction; - 900 Treasury - 5,000 MESP
        # 84,542 + 7,458 - 5,900 = 86,100 - 5,800 = 80,300 x 4.25% = 3,412.75; table use tax 35; paid 3,000
        _, r = case("ann_arbor_consultant.json")
        self.assertEqual(lines(r, "11", "13", "14", "17", "24", "36"), (7458, 5900, 86100, 3413, 35, 448))

    def test_retirees(self):
        # Robert (1955) and Helen: Tier 3 is 40,000 - 28,525 - 11,600 = 0 at least; Section D covers all 48,000
        _, r = case("traverse_city_tier3.json")
        self.assertEqual((r["schedule_1"]["14"], r["schedule_1"]["27"], r["lines"]["14"], r["lines"]["39"]), (28525, 48000, 1500, 600))
        # Joan (1961): 48,000 + 10,000, limited to 49,423; 8,577 - 5,800 = 2,777 x 4.25% = 118
        # CR: 58,000 - 2,400 = 55,600 x 3.2% = 1,779; 1,821 x 60% = 1,093
        _, r = case("marquette_state_retiree.json")
        self.assertEqual(lines(r, "13", "17", "26", "39"), (49423, 118, 1093, 975))
        # Carl, 55, police pension: Section A at any age
        _, r = case("flint_police_retiree.json")
        self.assertEqual((r["form_4884"]["16"], r["lines"]["17"], r["lines"]["39"]), (62000, 1029, 171))
        # Edwin (1944): 15,000 Army retirement + 21,300 Social Security + 24,000 GM pension
        _, r = case("saginaw_born_1944.json")
        self.assertEqual(lines(r, "13", "14", "17"), (60300, 6000, 0))

    def test_dependent_filer(self):
        f = json.load(open(os.path.join(HERE, "data", "hunter_other_state.json")))
        f["taxpayer_claimed_as_dependent"] = True
        fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
        r = m.run(f, fed, 2025, {})
        self.assertEqual(lines(r, "9a", "9e", "15"), (0, 1500, 1500))

    def test_asks(self):
        _, r = case("marquette_state_retiree.json", pension_types={}, ssa_exempt_pension=None, school_district_code=None, use_tax=None, homestead=None)
        for g in ("mi_pension_types", "mi_school_district", "mi_use_tax", "mi_homestead"):
            self.assertIn(g, gaps(r))
        _, r = case("grand_rapids_family.json", homestead={"moved": True})
        self.assertEqual([o["item"] for o in r["out_of_scope"]], ["mi_property_tax_credit_moved"])


if __name__ == "__main__":
    unittest.main()
