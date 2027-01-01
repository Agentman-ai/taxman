"""Arizona Form 140: every expected amount below was worked by hand from the 2025 forms and instructions (the arithmetic
is in each comment)."""
import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
import az_140 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, facts=None, others=None, **az):
    f = {**json.load(open(os.path.join(HERE, "data", name + ".json"))), **(facts or {})}
    f["arizona"] = {**f.get("arizona", {}), **az}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    return f, m.run(f, fed, 2025, others or {})


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


def gaps(r):
    return [o["gap_id"] for o in r["open_items"]]


class Rules(unittest.TestCase):
    def test_dependent_credit(self):
        L = {"10a": 2, "10b": 1, "12": 200000}                       # 2 x 100 + 25 = 225
        self.assertEqual(m.dependent_credit(L, "single", C), 225)
        self.assertEqual(m.dependent_credit({**L, "12": 200001}, "single", C), 214)      # 225 x .95 = 213.75
        self.assertEqual(m.dependent_credit({**L, "12": 419000}, "mfj", C), 11)          # 225 x .05 = 11.25
        self.assertEqual(m.dependent_credit({**L, "12": 419001}, "mfj", C), 0)

    def test_family_credit(self):
        L = {"42": 23600, "38": 0, "39": 0, "40": 0, "41": 0, "13": 0}
        self.assertEqual(m.family_credit(L, "mfj", 4, 2, C), 160)    # 4 x 40, limit 23,600 with two dependents
        self.assertEqual(m.family_credit({**L, "42": 23601}, "mfj", 4, 2, C), 0)
        self.assertEqual(m.family_credit({**L, "42": 9000}, "single", 4, 3, C), 120)     # 160 capped at 120


class Households(unittest.TestCase):
    def test_mesa(self):
        _, r = case("mesa_family")
        # 529: min(4000, 5000) + 1200 = 5200; 103000 - 5200 = 97800. Gifts 1800 - 600 - 400 = 800 x .34 = 272.
        # 97800 - 31500 - 272 = 66028 x .025 = 1650.70. Credits 100 + 25, then 987 + 400. 1651 - 125 - 1387 = 139; 1800 withheld.
        self.assertEqual(lines(r, "34a", "42", "44", "45", "46", "49", "51", "52", "63"), (5200, 97800, 272, 66028, 1651, 125, 1387, 139, 1661))
        self.assertEqual(gaps(r), [])

    def test_carryover_is_limited_to_the_tax(self):
        _, r = case("mesa_family", credit_carryovers={"323": {"2023": {"original": 1000, "used": 300}}})
        # 1651 - 125 = 1526 of room; 987 + 400 leave 139 for the 700 carried over
        self.assertEqual(r["form_301"]["used"], {"309": 0, "321": 987, "322": 400, "323": 139})
        self.assertEqual(lines(r, "51", "52"), (1526, 0))
        self.assertTrue(any("$561" in n for n in r["notes"]))

    def test_retirees(self):
        _, r = case("tucson_retirees")
        # gain on the 2015 lot only: 10000 x .25 = 2500; OPM 2500; DFAS 18000; Social Security 34000; Treasury 1500
        # 110200 - 58500 = 51700; senior deduction 12000; 4200 exemptions; 35500 - 31500 - 680 = 3320 x .025 = 83
        self.assertEqual(lines(r, "22", "23", "24", "28", "29a", "29b", "30", "35", "36", "42", "45", "46", "63"), (14000, 10000, 2500, 1500, 2500, 18000, 34000, 51700, 12000, 35500, 3320, 83, 517))

    def test_pension_and_gain_questions(self):
        f, r = case("tucson_retirees", pension_types=None)
        self.assertIn("az_pension_types", gaps(r))
        f["sales"][1]["date_acquired"] = "VARIOUS"; f["sales"][1]["broker_term"] = "long"
        _, r = case("tucson_retirees", {"sales": f["sales"]})
        self.assertIn("az_gain_dates", gaps(r))
        self.assertEqual(r["lines"]["23"], 10000)

    def test_an_ira_is_not_a_pension(self):
        f, _ = case("tucson_retirees")
        f["forms_1099r"].insert(0, {"payer": "Fidelity IRA", "owner": "taxpayer", "box1_gross": 5000, "box2a_taxable": 5000, "box7_codes": "7", "ira_sep_simple": True})
        _, r = case("tucson_retirees", {"forms_1099r": f["forms_1099r"]})
        self.assertEqual(gaps(r), [])                             # no question about the IRA, and the pensions keep their kinds
        self.assertEqual(lines(r, "29a", "29b"), (2500, 18000))

    def test_tips(self):
        _, r = case("phoenix_server")            # 38000 - 9000 - 15750 = 13250 x .025 = 331.25
        self.assertEqual(lines(r, "36", "45", "46", "63"), (9000, 13250, 331, 169))

    def test_low_income(self):
        _, r = case("yuma_low_income")           # income 21,000 is over 20,135 for two dependents, so no family credit; excise 3 x 25
        self.assertEqual(lines(r, "45", "50", "56", "63"), (0, 0, 75, 225))

    def test_property_tax_credit(self):
        _, r = case("prescott_property_tax_credit")      # household income 2,400 alone: 2,351-2,450 = 345; excise 25
        self.assertEqual((r["ptc"]["10"], r["ptc"]["15"], r["lines"]["63"]), (2400, 345, 370))
        _, r = case("prescott_property_tax_credit", property_tax_credit=None)
        self.assertEqual((gaps(r), r["ptc"]), (["az_property_tax_credit"], None))
        _, r = case("prescott_property_tax_credit", property_tax_credit={"own_or_rent": "rent", "rent_property_taxes": 300, "others_income": {"a": 2000}})
        self.assertEqual((r["ptc"]["10"], r["ptc"]["11"], r["ptc"]["15"]), (4400, 212, 212))    # with others 4,301-4,450 = 212

    def test_itemizer(self):
        _, r = case("scottsdale_itemizer")
        # medical 14000 in full + 4200 + 16000 + 5000 gifts - 769 credited = 38431; 111569 x .025 = 2789.23
        # Form 309: (2789 - 769) x 10000/150000 (.0667) = 134.73, less than New Mexico's 300
        self.assertEqual(lines(r, "43", "44", "45", "46", "51", "63"), (38431, 0, 111569, 2789, 904, 1115))
        self.assertEqual((r["form_309"][0]["10"], r["form_309"][0]["17"]), ("0.0667", 135))
        _, r = case("scottsdale_itemizer", other_states=[{"state": "CA", "income": 10000, "tax": 300}])
        self.assertEqual(r["form_309"], [])

    def test_parent(self):
        f, _ = case("mesa_family")
        f["dependents"].append({"first_name": "Elena", "last_name": "Ortega", "relationship": "mother", "date_of_birth": "1950-01-01", "months_lived_with_you": 12, "ssn": "", "gross_income": 0, "you_provided_over_half_support": True})
        _, r = case("mesa_family", {"dependents": f["dependents"]})
        self.assertIn("az_qualifying_parent", gaps(r))
        _, r = case("mesa_family", {"dependents": f["dependents"]}, qualifying_parents=["Elena"])
        self.assertEqual(lines(r, "11a", "41", "49"), (1, 10000, 125))

    def test_refers_out(self):
        _, r = case("phoenix_server", residency="part_year", small_business_income_election=True)
        self.assertEqual([o["item"] for o in r["out_of_scope"]], ["az_form_140py_140nr", "az_small_business_income_election"])


if __name__ == "__main__":
    unittest.main()
