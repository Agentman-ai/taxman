import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_3800 as m


class TLimit(unittest.TestCase):
    def test_tentative_minimum_tax_limits(self):
        # line 16 = net income tax less the greater of 25% over $25,000 and the tentative minimum tax
        r = m.run({"credits": {"1y": 4500}, "regular_tax": 18000, "other_credits": 2000, "tentative_minimum_tax": 14000}, 2025)
        L = r["lines"]
        self.assertEqual((L["9"], L["11"], L["12"], L["13"], L["15"], L["16"], L["17"], L["38"]), (18000, 16000, 16000, 0, 14000, 2000, 2000, 2000))
        self.assertEqual(r["unused_credit"], 2500)

    def test_high_tax_25_percent(self):
        r = m.run({"credits": {"1y": 3000, "1s": 1000}, "regular_tax": 65000, "tentative_minimum_tax": 30000}, 2025)
        L = r["lines"]
        self.assertEqual((L["12"], L["13"], L["15"], L["16"], L["38"]), (65000, 10000, 30000, 35000, 4000))

    def test_no_tax(self):
        r = m.run({"credits": {"1y": 3000}, "regular_tax": 500, "other_credits": 800}, 2025)
        self.assertEqual((r["lines"]["11"], r["lines"]["16"], r["lines"]["38"], r["unused_credit"]), (0, 0, 0, 3000))


class TCarryovers(unittest.TestCase):
    def test_carryforwards_used_first(self):
        # line 16 = 2,000: the 2023 carryforward (1,500) is used first, then 500 of the 2025 credit; 4,000 of 2025 carries forward
        r = m.run({"credits": {"1y": 4500}, "carryforwards": [{"line": "1y", "year": 2023, "amount": 1500}],
                   "regular_tax": 18000, "other_credits": 2000, "tentative_minimum_tax": 14000}, 2025)
        L = r["lines"]
        self.assertEqual((L["1"], L["4"], L["6"], L["17"], L["IV_g"], L["38"]), (4500, 1500, 6000, 2000, 1500, 2000))
        self.assertEqual(r["carryforward_to_2026"], [{"line": "1y", "year": 2025, "amount": 4000}])

    def test_unused_carryforward_keeps_its_year_and_expiry(self):
        r = m.run({"carryforwards": [{"line": "1s", "year": 2019, "amount": 900}, {"line": "1s", "year": 2004, "amount": 100}],
                   "regular_tax": 1000, "other_credits": 600, "tentative_minimum_tax": 0}, 2025)
        self.assertEqual((r["lines"]["4"], r["lines"]["17"], r["carryforward_to_2026"]), (900, 400, [{"line": "1s", "year": 2019, "amount": 500}]))
        self.assertTrue(any("expired" in n for n in r["notes"]))

    def test_specified_credit_allowed_against_tentative_minimum_tax(self):
        # Form 8835 4-year credit (line 4e): Section C ignores the tentative minimum tax (line 27 = line 11 - line 13)
        r = m.run({"credits": {"4e": 10000}, "regular_tax": 20000, "tentative_minimum_tax": 18000}, 2025)
        L = r["lines"]
        self.assertEqual((L["6"], L["16"], L["17"], L["27"], L["29"], L["30"], L["37"], L["38"]), (0, 2000, 0, 20000, 20000, 10000, 10000, 10000))
        # the same credit outside the 4-year period (line 1f) is limited by the tentative minimum tax
        r = m.run({"credits": {"1f": 10000}, "regular_tax": 20000, "tentative_minimum_tax": 18000}, 2025)
        self.assertEqual(r["lines"]["38"], 2000)

    def test_non_specified_before_specified(self):
        r = m.run({"credits": {"1f": 3000, "4e": 9000}, "carryforwards": [{"line": "4e", "year": 2024, "amount": 2000}],
                   "regular_tax": 10000, "tentative_minimum_tax": 9500}, 2025)
        L = r["lines"]
        # line 17 = min(3,000, 10,000 - 9,500) = 500; line 29 = 10,000 - 500 = 9,500; specified: 2,000 carryforward then 7,500 current
        self.assertEqual((L["17"], L["29"], L["34"], L["36"], L["37"], L["38"]), (500, 9500, 2000, 11000, 9500, 10000))
        self.assertEqual(sorted((x["line"], x["amount"]) for x in r["carryforward_to_2026"]), [("1f", 2500), ("4e", 1500)])

    def test_carryback_room(self):
        r = m.run({"credits": {"1y": 3000}, "regular_tax": 500, "other_credits": 800, "carryback_room_2024": 1200}, 2025)
        self.assertEqual((r["carryback_to_2024"], r["carryforward_to_2026"]), (1200, [{"line": "1y", "year": 2025, "amount": 1800}]))

class TPassive(unittest.TestCase):
    def test_passive_allowed_credits(self):
        # Form 8582-CR allowed 4,394 of a 10,000 passive line 1f credit and 5,000 of a line 4d low-income housing credit
        r = m.run({"credits": {}, "passive": {"line_2": 10000, "line_3": 4394, "line_32": 5000, "line_33": 5000,
                   "allowed_items": [{"line": "1f", "year": 2025, "amount": 4394}, {"line": "4d", "year": 2025, "amount": 5000}]},
                   "regular_tax": 20000, "tentative_minimum_tax": 15000}, 2025)
        L = r["lines"]
        # line 16 = 20,000 - 15,000 = 5,000; line 17 = 4,394; Section C: 27 = 20,000; 29 = 15,606; 37 = 5,000; 38 = 9,394
        self.assertEqual((L["2"], L["3"], L["6"], L["17"], L["32"], L["33"], L["36"], L["37"], L["38"]), (10000, 4394, 4394, 4394, 5000, 5000, 5000, 5000, 9394))
        self.assertTrue(r["ready"])
        self.assertFalse(m.run({"credits": {}, "passive_credits": 1, "regular_tax": 1}, 2025)["ready"])

if __name__ == "__main__":
    unittest.main()
