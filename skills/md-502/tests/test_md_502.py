"""Maryland Form 502: every expected amount below was worked by hand from the 2025 forms and booklet (the arithmetic is in
each comment) or is printed in the booklet."""
import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
import md_502 as m
import pipeline
from agentman_taxman.cli import from_w2s

C, LOCAL = m.load_rules(2025), m.load_local(2025)
CTY = {c["name"]: c for c in LOCAL["counties"]}


def case(name, facts=None, others=None, **md):
    f = {**json.load(open(os.path.join(HERE, "data", name + ".json"))), **(facts or {})}
    f["maryland"] = {**f.get("maryland", {}), **md}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    return f, m.run(f, fed, 2025, others or {})


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


def gaps(r):
    return [o["gap_id"] for o in r["open_items"]]


class Rules(unittest.TestCase):
    def test_tax_table_rows(self):           # rows printed in the 2025 Maryland Tax Table
        for x, t in ((0, 0), (49, 0), (50, 1), (75, 2), (100, 3), (2999, 89), (3000, 91), (9000, 376), (14550, 640), (99950, 4696)):
            self.assertEqual(m.state_tax(x, "single", C), t, x)

    def test_computation_schedules(self):    # Schedules I and II
        self.assertEqual(m.state_tax(150000, "single", C), 7260)
        self.assertEqual(m.state_tax(1100000, "mfs", C), 64885)          # 58,385 + 100,000 x .065
        self.assertEqual(m.state_tax(250000, "mfj", C), 12323)           # 10,947.50 + 25,000 x .055 = 12,322.50
        self.assertEqual(m.state_tax(1300000, "hoh", C), 76323)          # 69,822.50 + 6,500 = 76,322.50

    def test_anne_arundel(self):             # rows printed in the county's own table, then Schedule 19D
        aa = CTY["Anne Arundel County"]
        for x, s, t in ((49950, "single", 1349), (52000, "single", 1410), (52000, "mfj", 1405), (58250, "single", 1593), (58250, "mfj", 1573)):
            self.assertEqual(m.local_tax(x, s, aa, C), t)
        self.assertEqual(m.local_tax(500000, "mfj", aa, C), 14572)       # 13,932 + 20,000 x .032

    def test_frederick_rate_covers_the_whole_amount(self):
        fr = CTY["Frederick County"]
        self.assertEqual([m.local_rate(x, "single", fr) for x in (25000, 25001, 50001, 150001)], ["0.0225", "0.0275", "0.0296", "0.0320"])
        self.assertEqual([m.local_rate(x, "hoh", fr) for x in (100000, 100001, 250001)], ["0.0275", "0.0296", "0.0320"])
        self.assertEqual(m.local_tax(50001, "single", fr, C), 1480)      # 50,001 x .0296

    def test_counties_and_towns(self):
        self.assertEqual(len(LOCAL["counties"]), 24)
        self.assertEqual(sum(len(c["towns"]) for c in LOCAL["counties"]), 171)
        self.assertIsNone(m.find_county("Baltimore", LOCAL))
        self.assertEqual([m.find_county(n, LOCAL)["code"] for n in ("Baltimore City", "Baltimore County", "Prince George’s", "St. Mary's County")], ["0400", "0300", "1700", "1900"])
        self.assertEqual(m.find_town(CTY["Montgomery County"], "rockville"), ("1609", "City of Rockville"))
        self.assertEqual([CTY[n]["rate"] for n in ("Dorchester County", "Talbot County", "Worcester County")], ["0.0330", "0.0240", "0.0225"])

    def test_exemptions(self):
        self.assertEqual([m.exemption_each(a, "single", C) for a in (100000, 100001, 125001, 150001)], [3200, 1600, 800, 0])
        self.assertEqual([m.exemption_each(a, "mfj", C) for a in (150000, 150001, 175001, 200001)], [3200, 1600, 800, 0])


class Households(unittest.TestCase):
    def test_family(self):
        _, r = case("rockville_family")
        # 130,000 + 5,040 pickup = 135,040. Child care 6,000; 529: 2,500 + 1,500 + 1,000; dues 900; two-income 1,200. MD AGI 121,940.
        # - 6,700 - 4 x 3,200 = 102,440. Tax 90 + 99,440 x .0475 = 4,813.40; county x .032 = 3,278.08.
        # Child care credit: federal 6,000 x 20% = 1,200 x .2336 = 280.32. 4,813 - 280 + 3,278 = 7,811; withheld 8,400.
        self.assertEqual(lines(r, "3", "9", "13", "14", "16", "20", "21", "24", "28", "34", "50"), (5040, 6000, 5900, 1200, 121940, 102440, 4813, 280, 3278, 7811, 589))
        self.assertEqual((r["form_502su"], r["place"]["code"], gaps(r)), ({"xb": 5000, "yc": 900}, "1609", []))

    def test_under_25_gets_the_earned_income_credit(self):
        _, r = case("annapolis_server")
        # 13,500 - 3,350 - 3,200 = 6,950: 90 + 3,975 x .0475 = 278.81; county 6,975 x .027 = 188.33
        # Federal credit but for age: 649 - (13,525 - 10,620) x .0765 = 426.77; 427 - 279 refunded. County: 427 x .27 = 115.29; 13,500 x .027 = 364.50
        self.assertEqual(lines(r, "20", "21", "22", "23", "28", "29", "30", "44", "50"), (6950, 279, 427, 0, 188, 115, 365, 148, 498))
        self.assertTrue(r["lines"]["eic_not_federal"])
        _, r = case("annapolis_server", {"taxpayer_date_of_birth": "1958-02-18"})          # 67: too old, and Maryland doesn't waive that
        self.assertEqual(lines(r, "22", "44", "B"), (0, 0, 1000))

    def test_low_income_parent(self):
        _, r = case("baltimore_low_income")
        # 18,600 - 6,700 - 9,600 = 2,300: 50 + 325 x .04 = 63. Federal EIC 7,152: half is 3,576; 45% is 3,218 - 63 = 3,155 refunded.
        # Child tax credit: 3,600 over 15,000 is 4 steps: 500 - 200 = 300 x 2 (Zoe is 3; Jay, 8, has a disability).
        self.assertEqual(lines(r, "20", "21", "22", "44", "45", "28", "29", "30", "50"), (2300, 63, 3576, 3155, 600, 74, 2289, 595, 4175))
        _, r = case("baltimore_low_income", children_with_disability=[])
        self.assertEqual((r["lines"]["45"], gaps(r)), (300, []))
        f, _ = case("baltimore_low_income"); f["maryland"].pop("children_with_disability")
        r = m.run(f, pipeline.run({"tax_year": 2025, "facts": from_w2s(f)}), 2025)
        self.assertEqual(gaps(r), ["md_child_disability"])

    def test_poverty_level_credit(self):
        _, r = case("annapolis_server", {"taxpayer_date_of_birth": "1958-02-18"})
        # 13,500 - 3,350 - 4,200 = 5,950: 90 + 2,975 x .0475 = 231.31. No earned income credit, so 5% of 13,500 = 675; senior credit 1,000
        self.assertEqual(lines(r, "21", "23", "24", "27", "30", "33"), (231, 675, 1000, 0, 365, 0))

    def test_retirees(self):
        _, r = case("salisbury_retirees")
        # Frank (72): min(42,000, 41,200 - 24,000) = 17,200; Joan (64): 20,000 of military pay. Social Security 20,400; Treasury 2,000; two-income 1,200
        # 100,600 - 60,800 = 39,800 - 6,700 - 7,400 = 25,700: 90 + 22,725 x .0475 = 1,169.44; county 822.40; senior credit 1,000
        self.assertEqual(lines(r, "10a", "11", "13", "14", "16", "20", "21", "24", "28", "34", "50"), (17200, 20400, 22000, 1200, 39800, 25700, 1169, 1000, 822, 991, 509))
        self.assertEqual((r["form_502r"]["rows"]["1"], r["form_502r"]["rows"]["2"], r["form_502r"]["8"]), ({"taxpayer": 42000, "spouse": 26000}, {"taxpayer": 9000, "spouse": 0}, 77000))
        self.assertEqual(gaps(r), [])

    def test_a_disabled_spouse_opens_the_exclusion(self):
        _, r = case("salisbury_retirees", totally_disabled={"taxpayer": True})
        # Joan now qualifies at 64: 26,000 - 20,000 already taken off under code u = 6,000
        self.assertEqual(r["form_502r"]["exclusion"], {"taxpayer": 17200, "spouse": 6000})

    def test_pension_questions(self):
        _, r = case("salisbury_retirees", pension_types={})
        self.assertEqual((gaps(r), r["lines"]["10a"]), (["md_pension_types"], 0))

    def test_public_safety_pension(self):
        _, r = case("salisbury_retirees", pension_types={"Maryland State Retirement": "public_safety", "DFAS": "qualified"})
        # 15,000 under code v; the other 27,000 is still over 17,200; Joan is under 65
        self.assertEqual((r["form_502su"]["v"], r["lines"]["10a"]), (15000, 17200))

    def test_us_interest_restores_exemptions(self):
        # The booklet's Jones family: $180,000 of income, $40,000 of it U.S. interest, three exemptions: 9,600 - 2,400 = 7,200 on line hh
        f = json.load(open(os.path.join(HERE, "data", "rockville_family.json")))
        f["w2s"][0].update(box1=90000, box3=90000, box5=90000); f["w2s"][1].update(box1=50000, box3=50000, box5=50000)
        _, r = case("rockville_family", {"w2s": f["w2s"], "dependents": f["dependents"][1:], "child_care": {}, "interest": [{"payer": "Treasury Direct", "box3_treasury_interest": 40000}]})
        self.assertEqual((lines(r, "1", "19"), r["form_502su"]["hh"]), ((180000, 2400), 7200))

    def test_high_income(self):
        _, r = case("bethesda_high_income")
        # Schedule A: 46,000 of tax limited to 40,000 - 30% x 20,000 = 34,000; + 21,000 + 10,000 = 65,000. 17b: 34,000 - 14,000 property tax = 20,000
        # 17c: 320,000 x .075 = 24,000. 520,000 - 1,200 - 21,000 = 497,800: 15,072.50 + 197,800 x .0575 = 26,446; 80,000 x .02 = 1,600; county 15,929.60
        self.assertEqual(lines(r, "17a", "17b", "17c", "17", "19", "20", "20a", "21", "21b", "28", "47"), (65000, 20000, 24000, 21000, 0, 497800, 80000, 26446, 1600, 15930, 3976))
        _, r = case("bethesda_high_income", capital_gain_exclusions=None)
        self.assertEqual(gaps(r), ["md_capital_gain"])

    def test_teacher_and_new_jersey(self):
        _, r = case("frederick_teacher")
        # tt is capped at 250. 73,750 - (19,050 - 4,450) - 3,200 = 55,950: 90 + 52,975 x .0475 = 2,606.31; county x .0296 = 1,656.12
        # Part A: 50,350: 90 + 47,375 x .0475 = 2,340.31, so 266 state + 166 county; New Jersey's 78 is less. Teacher 1,500; long-term care 480
        self.assertEqual(lines(r, "13", "17", "20", "21", "24", "28", "31", "34", "50"), (250, 14600, 55950, 2606, 2058, 1656, 0, 2204, 2096))
        self.assertEqual([r["part_a"][0][k] for k in ("A10", "A13", "A16", "A17", "A18")], [266, 166, 78, 78, 0])
        _, r = case("frederick_teacher", other_states=[{"state": "NJ", "income": 5600, "tax": 400}])
        self.assertEqual([r["part_a"][0][k] for k in ("A16", "A17", "A18")], [400, 266, 134])
        self.assertEqual(r["lines"]["31"], 134)

    def test_reciprocal_states(self):
        _, r = case("frederick_teacher", other_states=[{"state": "VA", "income": 5600, "tax": 200}])
        self.assertEqual(r["part_a"], []); self.assertTrue(any(n.startswith("VA and Maryland") for n in r["notes"]))
        _, r = case("frederick_teacher", other_states=[{"state": "PA", "income": 5600, "tax": 200, "not_wages": True}])
        self.assertEqual(len(r["part_a"]), 1)

    def test_new_york_return_feeds_part_a(self):
        ny = {"NY": {"ny_tax_for_other_states": {"income": 20000, "tax": 900}, "lines": {"36": 66000, "45": "0.2500"}}}
        _, r = case("frederick_teacher", others=ny, other_states=[])
        self.assertEqual((r["part_a"][0]["state"], r["part_a"][0]["A2"], r["part_a"][0]["A15"]), ("NY", 16500, 900))

    def test_dependent_filer(self):
        _, r = case("annapolis_server", {"taxpayer_claimed_as_dependent": True})
        self.assertEqual((r["filing_status"], lines(r, "A", "17", "22", "23", "30")), ("dependent", (0, 3350, 0, 0, 0)))

    def test_itemizing_needs_the_federal_return_to(self):
        it = {"real_estate_tax": 5000, "state_income_or_sales_tax": 6000, "mortgage_interest_1098": 12000, "charitable_cash": 3000}
        _, r = case("rockville_family", {"itemized_facts": it})
        # 26,000 is under the federal 31,500. For Maryland 20,000 is 13,300 more than 6,700: 631.75 of state and 425.60 of county tax
        self.assertFalse(r["itemized"])
        self.assertTrue(any("about $1,0" in n and "$5,500 below" in n for n in r["notes"]), r["notes"])
        _, r = case("rockville_family", {"itemized_facts": it, "elect_to_itemize": True})
        self.assertEqual((r["itemized"], lines(r, "17a", "17b", "17")), (True, (26000, 6000, 20000)))

    def test_county_questions(self):
        _, r = case("rockville_family", county="Baltimore", town=None)
        self.assertEqual(gaps(r), ["md_county"])
        _, r = case("rockville_family", town=None)
        self.assertEqual(gaps(r), ["md_town"])
        _, r = case("rockville_family", town="none", spouse_county="Howard County")
        self.assertEqual((r["place"]["code"], r["out_of_scope"][0]["item"]), ("1600", "md_two_counties"))

    def test_refers_out(self):
        _, r = case("annapolis_server", residency="part_year", business_credits=True)
        self.assertEqual([o["item"] for o in r["out_of_scope"]], ["md_part_year_or_nonresident", "md_business_credits"])


if __name__ == "__main__":
    unittest.main()
