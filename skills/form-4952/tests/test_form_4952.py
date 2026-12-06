"""Worked by hand from the Form 4952 lines; the form and its instructions print no example with figures."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_4952 as m
def run(**k): return m.run(k, 2025)
class T(unittest.TestCase):
    def test_fully_deductible_no_form(self):
        # interest 3,000; interest and nonqualified dividends 5,000: deduct 3,000; form not required
        r = run(investment_interest_paid=3000, investment_income=5000)
        self.assertEqual((r["lines"]["8"], r["lines"]["7"], r["required"]), (3000, 0, False))
    def test_limited_and_carried(self):
        # interest 10,000 + 2,000 carried in; 4a 9,000 of which 4,000 qualified: 4c 5,000; 4d 3,000 all long-term (4e 3,000, 4f 0)
        r = run(investment_interest_paid=10000, prior_carryover=2000, investment_income=9000, qualified_dividends=4000,
                net_gain_investment_property=3000)
        L = r["lines"]
        self.assertEqual((L["3"], L["4c"], L["4e"], L["4f"], L["4h"], L["6"], L["8"], L["7"], r["required"]), (12000, 5000, 3000, 0, 5000, 5000, 5000, 7000, True))
        self.assertIn("could be elected", r["notes"][0])
    def test_election_needed(self):
        # same, electing only what's needed: short 7,000 of room 7,000 -> 4g 7,000; deduct 12,000; nothing carried
        r = run(investment_interest_paid=10000, prior_carryover=2000, investment_income=9000, qualified_dividends=4000,
                net_gain_investment_property=3000, election_4g="needed")
        L = r["lines"]
        self.assertEqual((L["4g"], L["8"], L["7"]), (7000, 12000, 0))
        self.assertEqual(r["gives_lines"]["tax_computation.form_4952"], {"4g": 7000, "4e": 3000})
        r = run(investment_interest_paid=6000, investment_income=5000, qualified_dividends=4000, net_gain_investment_property=3000, election_4g="needed")
        self.assertEqual((r["lines"]["4g"], r["lines"]["8"]), (5000, 6000))    # 4c 1,000; short 5,000
    def test_short_term_gain_counts_without_election(self):
        # 4d 4,000 of which net capital gain 1,000: 4f 3,000 is investment income without any election
        r = run(investment_interest_paid=5000, investment_income=1000, net_gain_investment_property=4000, net_capital_gain_investment_property=1000)
        self.assertEqual((r["lines"]["4e"], r["lines"]["4f"], r["lines"]["8"], r["lines"]["7"]), (1000, 3000, 4000, 1000))
    def test_election_too_big(self):
        with self.assertRaises(ValueError):
            run(investment_interest_paid=1, qualified_dividends=0, investment_income=0, election_4g=100)
if __name__ == "__main__":
    unittest.main()
