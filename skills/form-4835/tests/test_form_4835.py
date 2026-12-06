import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "schedule-e", "calc"))
import form_4835 as m
import schedule_e as se

BASE = {"name": "North 80", "active_participation": True, "income": {"1": 40000, "3a": 6000, "3b": 6000, "6": 500},
        "expenses": {"12": 5000, "15": 3000, "18": 1200, "27": 2800, "30a": 500}}

class T(unittest.TestCase):
    def test_income(self):
        # line 7 = 40,000 + 6,000 + 500 = 46,500; line 31 = 12,500; line 32 = 34,000 to Schedule E line 40
        r = m.run(BASE, 2025)
        L = r["lines"]
        self.assertEqual((L["7"], L["31"], L["32"], r["activity"], r["ready"]), (46500, 12500, 34000, None, True))
        self.assertEqual(r["gives_lines"]["schedule_e.line_42"], 46500)

    def test_capitalized_263a_and_conservation_limit(self):
        # line 30g (2,000) reduces line 31; conservation 15,000 limited to 25% of 46,500 = 11,625, 3,375 carried
        r = m.run({**BASE, "capitalized_263a": 2000, "expenses": {**BASE["expenses"], "10": 15000}}, 2025)
        L = r["lines"]
        self.assertEqual((L["10"], L["10_carryover"], L["30g"], L["31"], L["32"]), (11625, 3375, -2000, 22125, 24375))

    def test_loss_is_passive_activity(self):
        r = m.run({**BASE, "income": {"1": 5000}, "all_investment_at_risk": True}, 2025)
        self.assertEqual((r["lines"]["32"], r["lines"]["34"], r["activity"]["net"], r["activity"]["part"]), (None, "a", -7500, "IV"))
        r = m.run({**BASE, "income": {"1": 5000}, "active_participation": False, "all_investment_at_risk": True}, 2025)
        self.assertEqual(r["activity"]["part"], "V")
        r = m.run({**BASE, "income": {"1": 5000}, "interest_share": "0.05", "all_investment_at_risk": True}, 2025)
        self.assertEqual(r["lines"]["A"], "No")
        r = m.run({**BASE, "income": {"1": 5000}}, 2025)
        self.assertFalse(r["ready"])
        r = m.run({**BASE, "income": {"1": 5000}, "all_investment_at_risk": False}, 2025)
        self.assertFalse(r["ready"])

    def test_refer_out(self):
        self.assertFalse(m.run({**BASE, "materially_participates": True}, 2025)["ready"])

class TScheduleE(unittest.TestCase):
    def test_line_40_income_and_loss(self):
        inc = m.run(BASE, 2025)
        r = se.run({"filing_status": "single", "farm_rentals": [inc]}, 2025)
        self.assertEqual((r["lines"]["40"], r["lines"]["41"], r["lines"]["42"]), (34000, 34000, 46500))
        loss = m.run({**BASE, "income": {"1": 5000}, "all_investment_at_risk": True}, 2025)
        acts = se.activities({"filing_status": "single", "farm_rentals": [loss]}, 2025)
        self.assertEqual([a["id"] for a in acts], ["4835:North 80"])
        r = se.run({"filing_status": "single", "farm_rentals": [loss], "passive_allowed": {"4835:North 80": 7500}}, 2025)
        self.assertEqual(r["lines"]["40"], -7500)
        r = se.run({"filing_status": "single", "farm_rentals": [loss], "passive_allowed": {"4835:North 80": 2000}}, 2025)
        self.assertEqual((r["lines"]["40"], r["unallowed_carryforward"]), (-2000, {"4835:North 80": 5500}))

    def test_prior_unallowed_against_income(self):
        # net income 34,000 and a 10,000 prior unallowed loss, all allowed: line 32 shows 24,000 ("PAL")
        r0 = m.run({**BASE, "prior_unallowed": 10000}, 2025)
        r = se.run({"filing_status": "single", "farm_rentals": [r0], "passive_allowed": {"4835:North 80": 10000}}, 2025)
        self.assertEqual(r["lines"]["40"], 24000)

if __name__ == "__main__": unittest.main()
