"""New York Form IT-203: every expected amount below was worked by hand from the 2025 IT-203-I, IT-203-B, IT-215 and
IT-216 instructions and the 2025 NYS tax rate schedule (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
import ny_it203 as m
import pipeline
from agentman_taxman.cli import from_w2s


def case(name, **ny):
    f = json.load(open(os.path.join(HERE, "data", name)))
    f["new_york"] = {**f["new_york"], **ny}
    return f, m.run(f, pipeline.run({"tax_year": 2025, "facts": from_w2s(f)}), 2025)


class ScheduleA(unittest.TestCase):
    def test_days(self):
        S = m.schedule_a({"wages": 130000, "nonworking_days": {"weekends": 104, "holidays": 10, "sick": 5, "vacation": 15},
                          "days_worked_outside_ny": 40, "days_worked_at_home": 30}, m.load_rules(2025))
        self.assertEqual((S["g"], S["h"], S["k"], S["l"]), (134, 231, 10, 221))     # home days count as New York days
        self.assertEqual((S["n"], S["p"]), (Decimal("0.9567"), 124371))             # 221 / 231; 130,000 x 0.9567


class HobokenCommuter(unittest.TestCase):
    """MFJ, New Jersey residents; one spouse works for a New York employer, 40 days outside New York (30 at home)."""
    def test_return(self):
        f, r = case("hoboken_commuter.json")
        L = r["lines"]
        self.assertEqual((L["1"], L["1_ny"], L["19"], L["19_ny"]), (190000, 124371, 192000, 124371))
        self.assertEqual((L["27"], L["27_ny"], L["31"], L["31_ny"]), (500, 0, 191500, 124371))   # Treasury interest isn't New York income
        self.assertEqual((L["33"], L["35"], L["37"]), (16050, 1000, 174450))
        # NYAGI over $107,650: rate schedule 9,326.75 at 174,450 (8,552.75 + 6% x 12,900) -> 9,327; recapture base 333 plus
        # 807 x (191,500 - 161,550) / 50,000 = 0.5990 -> 483.39; 10,143.39 -> 10,143 (IT-201 gives the same)
        self.assertEqual((L["38"], L["39"], L["44"]), (10143, 0, 10143))
        self.assertEqual(L["45"], Decimal("0.6495"))                                   # 124,371 / 191,500
        self.assertEqual((L["46"], L["50"], L["62"], L["68"]), (6588, 6588, 7200, 612))  # 10,143 x 0.6495 = 6,587.88
        self.assertEqual(r["ny_tax_for_other_states"], {"income": 124371, "tax": 6588})
        self.assertEqual((r["open_items"], r["out_of_scope"]), ([], []))


class PartYear(unittest.TestCase):
    """Head of household, moved from Albany to Pennsylvania on June 30; $15,000 New York wages while a resident, $13,000
    Pennsylvania wages after; a son of 5 and $3,000 of child care."""
    def test_return(self):
        f, r = case("partyear_hoh.json")
        L = r["lines"]
        self.assertEqual((L["19"], L["31_ny"], L["37"], L["38"]), (28000, 15000, 15800, 648))  # 28,000 - 11,200 - 1,000; table
        self.assertEqual((L["39"], L["40"], L["41"], L["42"]), (45, 603, 908, 0))       # IT-216: 3,000 x 28% x 1.081 = 908
        self.assertEqual((L["43"], L["44"], L["45"]), (1029, 0, Decimal("0.5357")))     # IT-215: 30% x 3,581 = 1,074 - 45
        e, c = r["it215"]["lines"], r["it216"]["lines"]
        self.assertEqual((e["20"], e["25"], e["26"]), (1029, Decimal("0.5357"), 551))   # (1,029 - 0) x 15,000 / 28,000
        self.assertEqual((c["16"], c["22"]), (305, 163))                                # (908 - 603) x 0.5357
        self.assertEqual((L["61"], L["62"], L["68"]), (714, 420, 1134))
        self.assertEqual(r["open_items"], [])


class StamfordLandlord(unittest.TestCase):
    """Single, Connecticut resident, all work in New York ($250,000), a New York rental ($12,000 net), $5,000 interest."""
    def test_return(self):
        f, r = case("stamford_landlord.json")
        L = r["lines"]
        self.assertEqual((L["11"], L["11_ny"], L["2_ny"], L["31"], L["31_ny"]), (12000, 12000, 0, 267000, 262000))
        # 12,356 + 6.85% x (259,000 - 215,400) = 15,342.60; NYAGI 51,600 past 215,400 -> full recapture 568 + 1,831
        self.assertEqual((L["37"], L["38"], L["45"], L["46"]), (259000, 17742, Decimal("0.9813"), 17410))
        self.assertEqual((L["62"], L["70"]), (15500, 1910))


class Asks(unittest.TestCase):
    def test_statutory_resident_and_allocation(self):
        f, r = case("hoboken_commuter.json", living_quarters_in_ny=True, days_in_ny=200)
        self.assertIn("ny_statutory_resident", [x["item"] for x in r["out_of_scope"]])
        f, r = case("hoboken_commuter.json", wage_allocation=None, living_quarters_in_ny=None)
        ids = {x["gap_id"] for x in r["open_items"]}
        self.assertTrue({"ny_wage_allocation", "ny_living_quarters"} <= ids)
        self.assertEqual(r["lines"]["1_ny"], 0)

    def test_all_work_in_ny(self):
        f, r = case("hoboken_commuter.json", wage_allocation=None, all_work_in_ny=True)
        self.assertEqual(r["lines"]["1_ny"], 130000)


if __name__ == "__main__":
    unittest.main()
