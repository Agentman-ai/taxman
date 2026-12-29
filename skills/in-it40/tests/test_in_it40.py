"""Indiana Form IT-40: every expected amount below was worked by hand from the 2025 IT-40 booklet and schedules (the
arithmetic is in each comment). Sam and Molly, Ryan and the civil service annuity are the booklet's own examples."""
import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
import in_it40 as m
import pipeline
from agentman_taxman.cli import from_w2s

T = m.counties(2025)


def case(name, facts=None, others=None, **ind):
    f = {**json.load(open(os.path.join(HERE, "data", name + ".json"))), **(facts or {})}
    f["indiana"] = {**f.get("indiana", {}), **ind}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    return f, m.run(f, fed, 2025, others or {})


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


def gaps(r):
    return [o["gap_id"] for o in r["open_items"]]


class Rules(unittest.TestCase):
    def test_counties(self):
        self.assertEqual(len(T["counties"]), 92)
        self.assertEqual(m.county("marion county", T), ("49", "Marion", "0.0202"))
        self.assertEqual(m.county("Saint Joseph", T)[0], "71")
        self.assertEqual(m.county("La Porte", T)[0], "46")
        self.assertEqual(m.county(3, T)[1], "Bartholomew")
        self.assertEqual(m.county("OH", T), ("97", "OH", None))
        self.assertIsNone(m.county("Cook", T))


class Households(unittest.TestCase):
    def test_indianapolis(self):
        _, r = case("indianapolis_family")
        # 94300 - 2500 property tax - 1000 private school = 90800; exemptions 2000 + 2000 + 3 x 1500 (the baby counts twice) = 8500
        # 82300 x .03 = 2469; x .0202 = 1662.46; use tax 400 x .07 = 28. Credits: half of 300 = 150; 3000 x .20 = 600. Withheld 4550
        self.assertEqual(lines(r, "4", "6", "7", "8", "9", "10", "13", "21"), (3500, 8500, 82300, 2469, 1662, 28, 750, 1141))
        self.assertEqual(gaps(r), [])

    def test_sam_and_molly(self):
        _, r = case("sam_and_molly")             # the booklet's split; 46750 x .01 = 467.50, 40250 x .025 = 1006.25
        self.assertEqual([r["ct40"][k] for k in ("1A", "1B", "3A", "3B", "7")], [46750, 40250, 468, 1006, 1474])
        self.assertEqual(lines(r, "7", "8", "21"), (87000, 2610, 16))

    def test_ryan(self):
        _, r = case("hammond_illinois_worker")   # least of 300, 10000 x .03 = 300 and 37000 x .03 = 1110
        self.assertEqual((r["other_state_credits"][0]["credit"], *lines(r, "8", "9", "26")), (300, 1110, 555, 315))
        self.assertEqual(r["out_of_state_wages"], {"taxpayer": {"state": "94", "income": 10000}})
        _, r = case("hammond_illinois_worker", other_states=[{"state": "OH", "income": 10000, "tax": 300}])
        self.assertEqual(r["other_state_credits"], [])

    def test_retirees(self):
        _, r = case("fort_wayne_retirees")
        # civil service: 16000 - 6300 = 9700. 36275 - 1400 - 800 - 4475 - 9700 - 9000 = 10900; exemptions 2000 + 2000 + 1000
        self.assertEqual(lines(r, "4", "5", "6", "7", "8", "9", "21"), (25375, 10900, 5000, 5900, 177, 94, 29))
        # the booklet's example: a 6,000 annuity and 1,200 of Social Security leave 4,800
        f, _ = case("fort_wayne_retirees")
        f["forms_1099r"][0].update(box1_gross=6000, box2a_taxable=6000)
        _, r = case("fort_wayne_retirees", {"forms_1099r": f["forms_1099r"], "social_security_benefits": [1200, 0]})
        self.assertEqual(r["schedule_2"]["other"][0]["amount"], 4800)

    def test_unemployment_and_eic(self):
        _, r = case("bloomington_renter_eic")
        # 29000 - 3000 rent - 6000 exemptions = 20000 x .03 and x .0214. Unemployment: half of 29000 - 12000 = 8500, so all 5000 is taxed
        self.assertEqual(lines(r, "4", "7", "8", "9"), (3000, 20000, 600, 428))
        self.assertEqual(r["in_eic"]["A3"], m.dollars(m.D(r["in_eic"]["A1"]) / 10))
        self.assertEqual((r["in_eic"]["A2"], [k["B1"] + k["B2"] + k["B3"] for k in r["in_eic"]["children"]]), (24000, ["AAA", "AAA"]))
        f, _ = case("bloomington_renter_eic")
        f["w2s"][0].update(box1=10000)
        _, r = case("bloomington_renter_eic", {"w2s": f["w2s"]})          # half of 15000 - 12000 = 1500 taxed, 3500 not
        self.assertEqual(r["schedule_2"]["10"], 3500)

    def test_lake_county(self):
        _, r = case("gary_lake_county_credit")   # 300 beats 800 x (.03 + .015) = 36; 19000 - 2500 = 16500 x .03 = 495, x .015 = 247.50
        self.assertEqual((r["schedule_2"], *lines(r, "7", "8", "9", "12", "26")), (None, 16500, 495, 248, 300, 443))
        f, _ = case("gary_lake_county_credit")
        f["forms_1099r"][0].update(box1_gross=20900, box2a_taxable=20900)
        _, r = case("gary_lake_county_credit", {"forms_1099r": f["forms_1099r"]})        # half of 18600 - 18400 = 100
        self.assertEqual(r["schedule_5"]["7"], 100)

    def test_elderly(self):
        _, r = case("muncie_elderly_credit")     # one person 65, income 1,000-2,999: 50
        self.assertEqual(lines(r, "7", "12", "21"), (0, 50, 50))

    def test_children(self):
        f, _ = case("indianapolis_family")
        f["dependents"][0].update(relationship="grandson")
        _, r = case("indianapolis_family", {"dependents": f["dependents"]})
        self.assertEqual((r["schedule_3"]["box5"], r["schedule_3"]["box6"]), (2, 2))     # a grandson gets no child exemption
        _, r = case("indianapolis_family", adopted_children=["Miles"])
        self.assertEqual(r["schedule_3"]["6"], 3000)

    def test_asks_and_refers_out(self):
        _, r = case("indianapolis_family", county=None, homeowner=None, untaxed_purchases=None, residency="part_year")
        self.assertEqual(gaps(r), ["in_home", "in_county", "in_use_tax"])
        self.assertEqual([o["item"] for o in r["out_of_scope"]], ["in_form_it40pnr"])


if __name__ == "__main__":
    unittest.main()
