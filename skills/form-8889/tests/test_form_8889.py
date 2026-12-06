import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import form_8889 as m

def run(**kw):
    return m.run({"date_of_birth": "1985-01-01", "coverage": "self", "months_eligible": 12, **kw}, 2025)

class T(unittest.TestCase):
    def test_self_full_year(self):
        r = run(contributions=4300)
        self.assertEqual((r["lines"]["3"], r["lines"]["13"], r["excess_contribution"]), (4300, 4300, 0))

    def test_employer_reduces_room(self):
        # 4,300 - 1,500 employer (box 12 W) = 2,800 room; 3,000 contributed -> 2,800 deducted, 200 excess
        r = run(contributions=3000, employer_contributions=1500)
        self.assertEqual((r["lines"]["12"], r["lines"]["13"], r["excess_contribution"]), (2800, 2800, 200))

    def test_partial_year_family_55_unmarried(self):
        # (8,550 + 1,000) x 7/12 = 5,570.83 -> 5,571
        r = run(date_of_birth="1968-06-01", coverage="family", months_eligible=7, contributions=6000)
        self.assertEqual((r["lines"]["3"], r["lines"]["13"]), (5571, 5571))

    def test_married_family_split_and_catch_up(self):
        # family 8,550 split 50/50 = 4,275, plus own 1,000 catch-up at 55 on line 7
        r = run(date_of_birth="1965-01-01", married=True, coverage="family", spouse_hsa_eligible=True, contributions=6000)
        L = r["lines"]
        self.assertEqual((L["5"], L["6"], L["7"], L["8"], L["13"]), (8550, 4275, 1000, 5275, 5275))

    def test_married_family_agreed_allocation(self):
        r = run(married=True, coverage="family", spouse_hsa_eligible=True, family_share="1", contributions=8550)
        self.assertEqual(r["lines"]["13"], 8550)

    def test_distribution_taxable_with_20_percent(self):
        r = run(distributions=3000, qualified_medical=1000)
        L = r["lines"]
        self.assertEqual((L["14c"], L["16"], L["17a"], L["17b"]), (3000, 2000, False, 400))

    def test_distribution_after_65_no_additional_tax(self):
        r = run(date_of_birth="1955-01-01", distributions=3000, qualified_medical=0)
        self.assertEqual((r["lines"]["16"], r["lines"]["17a"], r["lines"]["17b"]), (3000, True, 0))

    def test_turned_65_in_2025_asks(self):
        r = run(date_of_birth="1960-06-01", distributions=3000)
        self.assertFalse(r["ready"])
        r = run(date_of_birth="1960-06-01", distributions=3000, taxable_after_65=1000)
        self.assertEqual(r["lines"]["17b"], 400)

    def test_rollover_excluded(self):
        r = run(distributions=5000, rolled_or_excess_withdrawn=5000)
        self.assertEqual(r["lines"]["16"], 0)

    def test_needs_coverage(self):
        self.assertFalse(m.run({"date_of_birth": "1985-01-01", "contributions": 100}, 2025)["ready"])

    def test_part_iii_refers_out(self):
        self.assertFalse(run(contributions=4300, testing_period_failure=True)["ready"])

class TPub969(unittest.TestCase):
    """Examples in Pub. 969 (2025)."""
    def test_medicare_mid_year(self):
        # turned 65 in July, self-only, enrolled in Medicare: (4,300 + 1,000) x 6 / 12 = 2,650
        r = run(date_of_birth="1960-07-15", months_eligible=6, contributions=2650)
        self.assertEqual((r["lines"]["3"], r["lines"]["13"]), (2650, 2650))
    def test_last_month_rule_family(self):
        # family HDHP on December 1, 2025, last-month rule: treated as eligible all year, full 8,550 (Examples 1 and 2)
        r = run(date_of_birth="1972-01-01", coverage="family", months_eligible=12, contributions=8550)
        self.assertEqual((r["lines"]["3"], r["lines"]["13"]), (8550, 8550))

if __name__ == "__main__":
    unittest.main()
