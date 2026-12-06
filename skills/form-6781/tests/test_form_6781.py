import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_6781 as m


class TPartI(unittest.TestCase):
    def test_sixty_forty(self):
        # Form 6781 lines 8 and 9: 40% short term, 60% long term, regardless of how long the contracts were held
        r = m.run({"contracts": [{"account": "Broker A", "amount": 12000}, {"account": "Broker B", "amount": -2000}]}, 2025)
        L = r["lines"]
        self.assertEqual((L["2b"], L["2c"], L["3"], L["7"], L["8"], L["9"]), (-2000, 12000, 10000, 10000, 4000, 6000))
        self.assertEqual(r["gives_lines"], {"schedule_d.line_4_form_6781": 4000, "schedule_d.line_11_form_6781": 6000})

    def test_loss_and_carryback(self):
        r = m.run({"contracts": [{"account": "A", "amount": -9001}], "carryback_loss": 5000}, 2025)
        L = r["lines"]
        self.assertEqual((L["5"], L["6"], L["7"], L["8"], L["9"]), (-9001, 5000, -4001, -1600, -2401))

    def test_carryback_needs_loss(self):
        self.assertEqual(m.run({"contracts": [{"amount": 100}], "carryback_loss": 50}, 2025)["lines"]["6"], 0)


class TPartII(unittest.TestCase):
    def test_straddle_loss_limited_by_unrecognized_gain(self):
        # column (h): loss (f) in excess of the unrecognized gain on offsetting positions (g)
        r = m.run({"straddle_losses": [{"description": "100 sh XYZ long", "short_term": True, "sales_price": 7000, "basis": 10000, "unrecognized_gain": 1800}],
                   "straddle_gains": [{"description": "call", "short_term": False, "sales_price": 900, "basis": 400}]}, 2025)
        L = r["lines"]
        self.assertEqual((L["11a"], L["11b"], L["13a"], L["13b"]), (-1200, 0, 0, 500))
        self.assertEqual(r["deferred_straddle_loss"], 1800)

    def test_elections_refer_out(self):
        self.assertFalse(m.run({"contracts": [{"amount": 1}], "elections": {"mixed_straddle": True}}, 2025)["ready"])


if __name__ == "__main__":
    unittest.main()
