import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8915_f as m


def run(**k):
    return m.run({"person": "taxpayer", "disaster_year": 2025, "confirmed_qualified": True, **k}, 2025)


class TInstructions(unittest.TestCase):
    def test_line_1_examples(self):
        # Instructions, Examples 1 and 3 for lines 1a-1e: $22,000 less $10,000 earlier -> 1e $12,000; Example 4: $5,000 + $2,000 earlier -> $15,000
        r = run(disaster_year=2024, disasters=[{"fema": "DR-4000", "reported_on_prior_form": True}], prior_distributions=10000, distributions={"plan": 9000})
        L = r["lines"]
        self.assertEqual((L["1a"], L["1b"], L["1c"], L["1d"], L["1e"], L["6"]), (22000, 10000, 12000, 0, 12000, 9000))
        r = run(disaster_year=2024, disasters=[{"reported_on_prior_form": True}], prior_distributions=7000, distributions={"plan": 20000})
        self.assertEqual((r["lines"]["1e"], r["lines"]["6"], r["lines"]["7"]), (15000, 15000, 5000))

    def test_worksheet_2_tables(self):
        # Worksheet 2 Supplemental Information: 2023 disasters on a 2025 form take 2024 line 11 (line 1) and 2023 line 11 (line 2);
        # 2021 disasters on a 2025 form take only 2023 line 11; 2024 disasters only 2024 line 11
        self.assertEqual(m.prior_spread(2023, 2025, {"2024": 100, "2023": 200}), (100, 200))
        self.assertEqual(m.prior_spread(2021, 2025, {"2024": 100, "2023": 200}), (0, 200))
        self.assertEqual(m.prior_spread(2024, 2025, {"2024": 100, "2023": 200}), (100, 0))
        self.assertEqual(m.prior_spread(2022, 2026, {"2025": 5, "2024": 7}), (0, 7))


class TLines(unittest.TestCase):
    def test_three_year_spread_ira_and_plan(self):
        r = run(disasters=[{"fema": "DR-4800"}], distributions={"plan": 6000, "traditional_ira": 12000})
        L = r["lines"]
        self.assertEqual((L["1e"], L["6"], L["11"], L["15"], L["22"], L["26"]), (22000, 18000, 2000, 2000, 4000, 4000))

    def test_limit_and_election(self):
        r = run(disasters=[{}], distributions={"traditional_ira": 30000}, elect_all_this_year=True)
        L = r["lines"]
        self.assertEqual((L["3b"], L["7"], L["22"], L["26"]), (22000, 8000, 22000, 22000))
        self.assertEqual(r["gives_lines"]["nonqualified_part"]["traditional_ira"], 8000)

    def test_later_year_repayment(self):
        # a 2025 return for a 2024 disaster with no new distributions: one third from 2024, less a repayment; excess carries forward
        r = run(disaster_year=2024, prior_line_22={"2024": 5000}, repayments={"ira": {"this_year": 8000}})
        L = r["lines"]
        self.assertEqual((L["23"], L["24"], L["25"], L["26"]), (5000, 5000, 8000, 0))
        self.assertEqual(r["excess_repayment_carryforward"]["ira"], 3000)

    def test_unconfirmed_is_asked(self):
        self.assertFalse(m.run({"distributions": {"plan": 1000}}, 2025)["ready"])


if __name__ == "__main__":
    unittest.main()
