"""Pennsylvania PA-40: every expected amount below was worked by hand from the 2025 PA-40 instructions (PA-40 IN) and
the 2025 schedule instructions (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import pa_40 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, **pa):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["pennsylvania"] = {**f["pennsylvania"], **pa}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


class Rules(unittest.TestCase):
    def test_class_netting_booklet_example(self):
        # PA-40 IN, Lines 4-6 examples: Mary's net gain $6,000 and Ben's net loss $6,000 report a $6,000 gain;
        # rents where both lost ($2,000 and $5,000) report a $7,000 loss
        self.assertEqual(m.class_total({"taxpayer": 6000, "spouse": -6000}), 6000)
        self.assertEqual(m.class_total({"taxpayer": -2000, "spouse": -5000}), -7000)

    def test_forgiveness_table_rows(self):
        L = {"9": 0, "12": 100, "22": 0}
        facts = {"pennsylvania": {"eligibility_income": {"x": 0}}, "dependents": [{"relationship": "son"}] * 2}
        fed = {"lines": {}, "dependents": [{"dependent": True}] * 2}
        # Table 1, 2 children: $25,500 100%, $25,750 90%, $26,000 80%, ... $27,750 10%; one dollar more, none
        for ei, pct in ((25500, "1"), (25750, "0.90"), (26000, "0.80"), (27750, "0.10"), (27751, "0")):
            S = m.forgiveness(facts, fed, facts["pennsylvania"], C, {**L, "9": ei}, "single", False, [])
            self.assertEqual(S["15"], Decimal(pct), ei)
        # Table 2, no children: $13,000 100%; $15,250 10%
        f0 = {"pennsylvania": {"eligibility_income": {"x": 0}}, "dependents": []}
        for ei, pct in ((13000, "1"), (13001, "0.90"), (15250, "0.10")):
            S = m.forgiveness(f0, {"lines": {}, "dependents": []}, f0["pennsylvania"], C, {**L, "9": ei}, "mfj", False, [])
            self.assertEqual(S["15"], Decimal(pct), ei)

    def test_use_tax_chart(self):
        self.assertEqual(m.use_tax_chart(146200, "allegheny", C), 52)
        self.assertEqual(m.use_tax_chart(63500, "philadelphia", C), 30)
        self.assertEqual(m.use_tax_chart(400000, "other", C), 75)      # 0.03% of 400,000 = 120, capped at $75


class Pittsburgh(unittest.TestCase):
    """MFJ, Allegheny County: two PA W-2s, Treasury and Pennsylvania bond interest, a mutual fund's capital gain
    distribution, a gain for one spouse and a loss for the other, an IRA payout at 65, 529 contributions."""
    def test_return(self):
        f, r = case("pittsburgh_mfj.json")
        L = r["lines"]
        self.assertEqual(L["1a"], 136000)                                 # box 16: 96,000 + 40,000; IRA at 65 not taxed
        self.assertEqual(r["schedule_a"]["16"], 2100)                     # 2,200 + 1,000 exempt - 700 PA bonds - 400 Treasury
        self.assertEqual(r["schedule_b"]["12"], 3100)                     # 2,500 + 600 capital gain distributions
        self.assertEqual((L["5"], L["9"]), (5000, 146200))                # the spouse's 3,000 loss doesn't reduce the gain
        O = r["schedule_o"]["cols"]
        self.assertEqual((O["taxpayer"]["10"], O["spouse"]["10"], L["10"], L["10_code"]), (20200, 5000, 25200, "C"))   # 529 capped at 19,000 + 1,200 student loan
        self.assertEqual((L["11"], L["12"]), (121000, 3715))              # 121,000 x 3.07% = 3,714.70
        self.assertEqual((L["13"], L["25"], L["29"]), (4175, 52, 408))
        self.assertIsNone(r["schedule_sp"])


class Reading(unittest.TestCase):
    """Head of household (Single for PA), two children, $22,000 of wages, $2,000 of child care."""
    def test_return(self):
        f, r = case("reading_single_parent.json")
        L = r["lines"]
        self.assertEqual((L["12"], L["19a"], L["19b"], L["20"], L["21"]), (675, "U", 2, 22000, 675))   # 22,000 <= 6,500 + 2 x 9,500: 100%
        self.assertEqual(L["23"], 620)                                    # federal Form 2441 line 9a, under the $1,050 cap
        self.assertEqual(L["30"], 1295)                                   # 675 withheld + 675 forgiven + 620 - 675
        self.assertEqual(r["wptc_estimate"], 715)                         # 10% of the $7,152 federal EIC

    def test_partial_forgiveness(self):
        f, r = case("reading_single_parent.json", eligibility_income={"gifts_awards_prizes": 4000})
        self.assertEqual((r["schedule_sp"]["11"], r["schedule_sp"]["15"], r["lines"]["21"]), (26000, Decimal("0.80"), 540))


class Philadelphia(unittest.TestCase):
    """Single, $60,000 PA wages, a $5,000 early IRA payout with $3,000 of contributions, a rental losing $3,200,
    $2,000 of casino winnings with $500 of wagers."""
    def test_return(self):
        f, r = case("philly_landlord.json")
        L = r["lines"]
        self.assertEqual((L["1a"], L["6"], L["8"], L["9"]), (62000, -3200, 1500, 63500))   # 60,000 + 5,000 - 3,000; loss not added
        self.assertEqual((L["12"], L["25"], L["28"]), (1949, 30, 137))    # 63,500 x 3.07% = 1,949.45; Philadelphia chart $30


class BucksCommuter(unittest.TestCase):
    """Single PA resident working in New York City: the New York IT-203 feeds Schedule G-L."""
    def test_return(self):
        f, r = case("bucks_ny_commuter.json")
        L = r["lines"]; G = r["schedule_gl"][0]
        self.assertEqual((G["A"]["2c"], G["B"]["2c"], G["3"]), (150000, 140000, 140000))
        self.assertEqual((G["4c"], G["5"], G["6"]), (7719, 4298, 4298))   # 140,000 x 3.07% = 4,298 < New York's 7,719
        self.assertEqual((L["12"], L["22"], L["28"]), (4605, 4298, 307))


class Asks(unittest.TestCase):
    def test_questions(self):
        f, r = case("pittsburgh_mfj.json", use_tax=None, tax_exempt_interest_from_pennsylvania=None)
        ids = {x["gap_id"] for x in r["open_items"]}
        self.assertTrue({"pa_use_tax", "pa_exempt_interest"} <= ids)

    def test_early_ira_needs_contributions(self):
        f, r = case("philly_landlord.json", retirement_contributions=None)
        self.assertIn("pa_contributions_0", {x["gap_id"] for x in r["open_items"]})


if __name__ == "__main__":
    unittest.main()
