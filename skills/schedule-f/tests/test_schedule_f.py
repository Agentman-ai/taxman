import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_f as m


class TLines(unittest.TestCase):
    def test_cash_method(self):
        r = m.run({"name": "Hill Farm", "materially_participates": True,
                   "income": {"1a": 20000, "1b": 12000, "2": 140000, "3a": 1500, "3b": 1500, "4a": 9000, "4b": 9000, "6a": 8000, "6b": 0, "6c": True,
                              "6d": 5000, "7": 3000, "8": 400},
                   "expenses": {"11": 4000, "14": 15000, "16": 30000, "17": 9000, "19": 6000, "22": 25000, "29": 3500, "32a": 1000}}, 2025)
        L = r["lines"]
        self.assertEqual((L["1c"], L["9"], L["33"], L["34"]), (8000, 166900, 93500, 73400))
        self.assertEqual(r["gives_lines"]["schedule_1.line_6"], 73400)
        self.assertTrue(r["ready"])

    def test_accrual_method(self):
        r = m.run({"method": "accrual", "materially_participates": True,
                   "accrual": {"37": 100000, "41": 5000, "45": 30000, "46": 10000, "48": 25000}, "expenses": {"16": 20000}}, 2025)
        L = r["lines"]
        self.assertEqual((L["44"], L["47"], L["49"], L["50"], L["9"], L["34"]), (105000, 40000, 15000, 90000, 90000, 70000))
        r = m.run({"method": "accrual", "materially_participates": True,
                   "accrual": {"37": 100000, "45": 30000, "48": 45000, "unit_or_farm_price": True}}, 2025)
        self.assertEqual((r["lines"]["49"], r["lines"]["50"]), (15000, 115000))      # line 49 footnote: line 48 over line 47, added

    def test_loss_and_crp(self):
        r = m.run({"materially_participates": True, "income": {"2": 1000}, "expenses": {"16": 5000}}, 2025)
        self.assertFalse(r["ready"])                                               # at-risk question
        r = m.run({"materially_participates": True, "income": {"2": 1000}, "expenses": {"16": 5000}, "all_investment_at_risk": True}, 2025)
        self.assertEqual((r["lines"]["34"], r["lines"]["36"], r["ready"]), (-4000, "a", True))
        r = m.run({"materially_participates": True, "income": {"4a": 6000, "4b": 6000}, "crp_payments": 6000, "receives_social_security": True}, 2025)
        self.assertEqual(r["gives_lines"]["schedule_se.line_1b"], 6000)


if __name__ == "__main__":
    unittest.main()
