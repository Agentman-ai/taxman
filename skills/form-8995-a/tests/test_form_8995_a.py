"""Worked by hand from the 2025 Form 8995-A lines."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calc"))
from form_8995_a import run

def go(ti, *bs, **k):
    return run({"filing_status": "single", "taxable_income_before_qbi": ti, "businesses": list(bs), **k}, 2025)

class T(unittest.TestCase):
    def test_above_range_wage_limit(self):
        # TI 300,000; QBI 100,000 (20% = 20,000); W-2 wages 30,000 -> 50% 15,000; UBIA 0 -> line 10 15,000; deduction 15,000
        r = go(300000, {"name": "Shop", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 30000, "ubia": 0, "specified_service": False})
        b = r["businesses"][0]
        self.assertEqual((b["3"], b["10"], b["11"], b["13"], r["lines"]["39"]), ("20000.00", "15000.00", "15000.00", "15000.00", "15000.00"))

    def test_ubia_alternative(self):
        # wages 10,000: 50% 5,000; 25% 2,500 + 2.5% x 400,000 = 10,000 -> 12,500 -> line 11 12,500
        r = go(300000, {"name": "Rental co", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 10000, "ubia": 400000, "specified_service": False})
        self.assertEqual(r["businesses"][0]["10"], "12500.00")

    def test_phase_in_reduction(self):
        # TI 222,300 (25,000 over, 50% of the range); line 3 20,000, line 10 0 -> 19 20,000; 25 10,000; 26 10,000 -> line 13 10,000
        r = go(222300, {"name": "Shop", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 0, "ubia": 0, "specified_service": False})
        b = r["businesses"][0]
        self.assertEqual((b["part_iii"]["24"], b["12"], b["13"]), ("0.5", "10000.00", "10000.00"))

    def test_sstb_applicable_percentage(self):
        # SSTB, TI 222,300: applicable 50%: QBI 50,000 (line 3 10,000), wages 0; phase-in: 10,000 - 50% x 10,000 = 5,000
        r = go(222300, {"name": "Consulting", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 0, "ubia": 0, "specified_service": True})
        self.assertEqual((r["applicable_percentage"], r["businesses"][0]["2"], r["businesses"][0]["13"]), ("0.5", "50000.00", "5000.00"))
        r = go(260000, {"name": "Consulting", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 50000, "ubia": 0, "specified_service": True})
        self.assertEqual(r["lines"]["39"], "0.00")

    def test_loss_netting_and_income_limit(self):
        # A 60,000 and B 20,000 QBI, C loss 16,000: apportioned 12,000 and 4,000 -> 48,000 and 16,000; wages ample
        r = go(400000, {"name": "A", "net_profit": 60000, "deductible_se_tax": 0, "w2_wages": 100000, "ubia": 0, "specified_service": False},
               {"name": "B", "net_profit": 20000, "deductible_se_tax": 0, "w2_wages": 100000, "ubia": 0, "specified_service": False},
               {"name": "C", "net_profit": -16000, "deductible_se_tax": 0, "w2_wages": 0, "ubia": 0, "specified_service": False})
        self.assertEqual(([b["2"] for b in r["businesses"]], r["lines"]["27"]), (["48000.00", "16000.00"], "12800.00"))
        # income limit: TI 210,000 with 150,000 of gains -> 20% x 60,000 = 12,000
        r = go(210000, {"name": "A", "net_profit": 100000, "deductible_se_tax": 0, "w2_wages": 100000, "ubia": 0, "specified_service": False},
               net_capital_gain_plus_qualified_dividends=150000)
        self.assertEqual((r["lines"]["36"], r["lines"]["39"]), ("12000.00", "12000.00"))

    def test_asks_for_wages(self):
        r = go(300000, {"name": "Shop", "net_profit": 100000})
        self.assertEqual({g["gap_id"] for g in r["open_items"]}, {"8995a_Shop_wages", "8995a_Shop_sstb"})

if __name__ == "__main__":
    unittest.main()
