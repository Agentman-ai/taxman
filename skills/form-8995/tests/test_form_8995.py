import os, sys, unittest
from decimal import Decimal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8995 as f
class T(unittest.TestCase):
    def test_ats12_corrected(self):
        r = f.run({"filing_status": "single", "taxable_income_before_qbi": 106695, "deductible_se_tax": 1719,
                   "businesses": [{"name": "Energy Build", "net_profit": 24328, "self_employed_health_insurance": 1000}]}, 2025)
        self.assertEqual(r["line_1"][0]["qbi"], "21609.00")
        self.assertEqual((r["lines"]["5"], r["lines"]["14"], r["lines"]["15"]), ("4321.80", "21339.00", "4321.80"))
    def test_ats12_as_printed_by_irs(self):
        # The IRS test return uses QBI = Schedule C line 31 with no reductions; reproduce its numbers to show the gap.
        r = f.run({"filing_status": "single", "taxable_income_before_qbi": 106695, "businesses": [{"name": "Energy Build", "net_profit": 24328}]}, 2025)
        self.assertEqual(r["lines"]["15"], "4865.60")
    def test_income_limit_and_carryforward(self):
        r = f.run({"filing_status": "mfj", "taxable_income_before_qbi": 50000, "net_capital_gain_plus_qualified_dividends": 20000,
                   "businesses": [{"name": "A", "net_profit": 200000}], "reit_dividends": 1000}, 2025)
        self.assertEqual(r["lines"]["15"], "6000.00")      # 20% of (50,000 - 20,000)
        r = f.run({"filing_status": "single", "taxable_income_before_qbi": 50000, "qbi_loss_carryforward": 3000,
                   "businesses": [{"name": "A", "net_profit": 1000}]}, 2025)
        self.assertEqual((r["lines"]["15"], r["gives_lines"]["carryforward.qbi_loss"]), ("0.00", "2000.00"))
    def test_two_businesses_se_split(self):
        r = f.run({"filing_status": "single", "taxable_income_before_qbi": 90000, "deductible_se_tax": 3000,
                   "businesses": [{"name": "A", "net_profit": 30000}, {"name": "B", "net_profit": 10000}, {"name": "C", "net_profit": -5000}]}, 2025)
        self.assertEqual([x["less_se_tax"] for x in r["line_1"]], ["2250.00", "750.00", "0.00"])
    def test_over_threshold(self):
        self.assertFalse(f.run({"filing_status": "single", "taxable_income_before_qbi": 197301, "businesses": []}, 2025)["ready"])
class TRowShares(unittest.TestCase):
    def test_rows_carry_their_own_se_share(self):
        import form_8995 as q
        r = q.run({"filing_status": "single", "taxable_income_before_qbi": 80000, "net_capital_gain_plus_qualified_dividends": 0,
                   "businesses": [{"name": "Sch C", "net_profit": 20000, "deductible_se_tax": 1413}, {"name": "S corp K-1", "net_profit": 30000, "deductible_se_tax": 0}],
                   "deductible_se_tax": 1413}, 2025)
        self.assertEqual([x["qbi"] for x in r["line_1"]], ["18587.00", "30000.00"])

if __name__ == "__main__": unittest.main()
