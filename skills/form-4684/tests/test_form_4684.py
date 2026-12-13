import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calc"))
from form_4684 import run

def P(**k):
    return {"description": "house", "basis": 300000, "reimbursement": 0, "fmv_before": 400000, "fmv_after": 350000, **k}

class T(unittest.TestCase):
    def test_federal_disaster_100_and_10_percent(self):
        # decrease 50,000 (< basis), insurance 20,000: line 9 30,000; -100 = 29,900; AGI 80,000: -8,000 = 21,900
        r = run({"agi": 80000, "casualties": [{"description": "flood", "kind": "federal_disaster", "properties": [P(reimbursement=20000)]}]})
        L = r["lines"]
        self.assertEqual((r["forms"][0]["lines"]["12"], L["16"], L["17"], L["18"], r["gives_lines"]["schedule_a.line_16_net_qualified_disaster_loss"]), (29900, 29900, 8000, 21900, 0))

    def test_qualified_disaster_500_no_agi_floor(self):
        r = run({"agi": 80000, "casualties": [{"description": "wildfire", "kind": "qualified_disaster", "properties": [P()]}]})
        g = r["gives_lines"]
        self.assertEqual((r["lines"]["15"], r["lines"]["18"], g["schedule_a.line_16_net_qualified_disaster_loss"], g["form_1040.standard_deduction_increase"]), (49500, 0, 49500, 49500))

    def test_loss_limited_to_basis(self):
        r = run({"agi": 0, "casualties": [{"description": "storm", "kind": "federal_disaster", "properties": [P(basis=10000)]}]})
        self.assertEqual(r["forms"][0]["lines"]["cols"][0]["8"], 10000)

    def test_non_disaster_loss_only_offsets_gains(self):
        # theft (not a disaster) of 5,000 basis; a gain of 3,000 elsewhere (insurance 13,000 on 10,000 basis): loss counts to 3,000
        r = run({"agi": 50000, "casualties": [
            {"description": "theft", "kind": "other", "properties": [{"description": "ring", "basis": 5000, "theft": True}]},
            {"description": "fire", "kind": "federal_disaster", "properties": [P(basis=10000, reimbursement=13000)]}]})
        L = r["lines"]
        self.assertEqual((L["13"], L["14"], L["16"], L["18"]), (3000, 3000, 0, 0))

    def test_net_gain_refers_to_schedule_d(self):
        r = run({"agi": 0, "casualties": [{"description": "fire", "kind": "federal_disaster", "properties": [P(basis=10000, reimbursement=13000)]}]})
        self.assertEqual((r["lines"]["15"], r["ready"]), (3000, False))

    def test_unknown_kind_is_a_question(self):
        r = run({"agi": 0, "casualties": [{"description": "hail", "properties": [P()]}]})
        self.assertEqual(r["open_items"][0]["item"], "hail.kind")

class Y2026(unittest.TestCase):
    def test_state_declared_disaster(self):
        # 2026: a state-declared disaster qualifies. Decrease 80,000 (< basis), insurance 20,000: 60,000 - 100 = 59,900; AGI 100,000: -10,000 = 49,900
        ev = [{"description": "wildfire", "kind": "state_disaster", "properties": [P(fmv_before=500000, fmv_after=420000, reimbursement=20000)]}]
        r = run({"agi": 100000, "casualties": ev}, 2026)
        self.assertEqual((r["rules_status"], r["lines"]["14"], r["lines"]["18"]), ("draft", 59900, 49900))
        r = run({"agi": 100000, "casualties": ev}, 2025)   # 2025: not a federally declared disaster, no gains to offset
        self.assertEqual((r["forms"][0]["kind"], r["lines"]["18"]), ("other", 0))

if __name__ == "__main__":
    unittest.main()
