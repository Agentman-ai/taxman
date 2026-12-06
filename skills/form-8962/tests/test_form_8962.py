import os, sys, unittest
from decimal import Decimal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8962 as f
C = f.load_rules(2025)
def P(premium, slcsp, aptc): return [{"annual": {"premium": premium, "slcsp": slcsp, "aptc": aptc}}]
BASE = {"filing_status": "single", "tax_family_size": 1, "other_coverage_eligible": False}
class T(unittest.TestCase):
    def test_table_2_printed_rows(self):
        for k, v in C["applicable_figure"]["printed_rows"].items():
            self.assertEqual(str(f.applicable_figure(int(k), C)), v, k)
        self.assertEqual(str(f.applicable_figure(120, C)), "0.0000")
        self.assertEqual(str(f.applicable_figure(401, C)), "0.0850")
    def test_poverty_line(self):
        self.assertEqual((f.poverty_line(1, "CA", C), f.poverty_line(3, "CA", C), f.poverty_line(2, "AK", C), f.poverty_line(4, "HI", C)), (15060, 25820, 25540, 35880))
    def test_net_credit_annual(self):
        # 40,000 / 15,060 = 265.6 -> 265; figure 0.0460; 8a 1,840; d 7,200 - 1,840 = 5,360; e 5,360; APTC 4,800 -> net 560
        r = f.run({**BASE, "magi": 40000, "policies": P(6000, 7200, 4800)}, 2025); L = r["lines"]
        self.assertEqual((L["5"], L["7"], L["8a"], L["11"]["d"], L["24"], L["26"]), (265, "0.0460", 1840, 5360, 5360, 560))
        self.assertEqual(r["gives_lines"], {"schedule_3.net_premium_tax_credit": 560, "schedule_2.excess_aptc_repayment": 0})
    def test_premium_caps_credit(self):
        r = f.run({**BASE, "magi": 40000, "policies": P(3000, 7200, 3000)}, 2025)
        self.assertEqual((r["lines"]["24"], r["lines"]["26"], r["lines"]["27"]), (3000, 0, 0))
    def test_repayment_limit(self):
        # family of 3, 95,000 / 25,820 = 367.9 -> 367; figure 0.0768; 8a 7,296; e 10,704; APTC 13,500 -> excess 2,796 (limit 3,250)
        r = f.run({**BASE, "filing_status": "mfj", "tax_family_size": 3, "magi": 95000, "policies": P(16000, 18000, 13500)}, 2025); L = r["lines"]
        self.assertEqual((L["5"], L["7"], L["8a"], L["24"], L["27"], L["28"], L["29"]), (367, "0.0768", 7296, 10704, 2796, 3250, 2796))
        r = f.run({**BASE, "magi": 35000, "policies": P(9000, 9000, 9000)}, 2025)
        self.assertEqual((r["lines"]["5"], r["lines"]["28"], r["lines"]["29"]), (232, 975, 975))
        r = f.run({**BASE, "magi": 70000, "policies": P(9000, 9000, 9000)}, 2025)
        self.assertEqual((r["lines"]["5"], r["lines"]["28"], r["lines"]["29"]), (401, None, 9000 - (9000 - 5950)))
    def test_monthly_partial_year(self):
        # 70,000 single: 8a 5,950, 8b 496; 6 months: d = 650 - 496 = 154 each -> 924; APTC 1,800 -> repay 876, no limit
        months = [{"month": m, "premium": 550, "slcsp": 650, "aptc": 300} for m in range(1, 7)]
        r = f.run({**BASE, "magi": 70000, "policies": [{"months": months}]}, 2025); L = r["lines"]
        self.assertEqual((L["10"], L["8b"], L["12"]["e"], L["24"], L["25"], L["29"]), (False, 496, 154, 924, 1800, 876))
        r = f.run({**BASE, "magi": 70000, "policies": [{"months": months, "premiums_unpaid_months": [6]}]}, 2025)
        self.assertEqual(r["lines"]["24"], 770)
    def test_not_applicable(self):
        r = f.run({**BASE, "filing_status": "mfs", "magi": 30000, "policies": P(6000, 7200, 4000)}, 2025)
        self.assertEqual((r["lines"]["24"], r["lines"]["27"], r["lines"]["28"], r["gives_lines"]["schedule_2.excess_aptc_repayment"]), (0, 4000, 750, 750))
        r = f.run({**BASE, "magi": 12000, "policies": P(6000, 7200, 5000)}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "8962_below_100")
        r = f.run({**BASE, "magi": 12000, "marketplace_estimated_at_least_100": True, "policies": P(6000, 7200, 5000)}, 2025)
        self.assertEqual((r["lines"]["7"], r["lines"]["24"], r["lines"]["26"]), ("0.0000", 6000, 1000))
    def test_refer_outs_and_gaps(self):
        r = f.run({"filing_status": "single", "magi": 40000, "policies": P(6000, 7200, 4800)}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "8962_other_coverage")
        r = f.run({**BASE, "magi": 40000, "policies": [{"annual": {"premium": 1, "slcsp": 1, "aptc": 1}, "shared_with_another_taxpayer": True}]}, 2025)
        self.assertFalse(r["ready"])
        self.assertFalse(f.run({**BASE, "magi": 1}, 2025)["required"])
class TInstructions(unittest.TestCase):
    """Examples and table values printed in the 2025 Instructions for Form 8962."""
    def test_line_4_family_of_11(self):
        # "Enter the result of $68,860 on Form 8962, line 4"; Alaska $86,110; Hawaii $79,210
        self.assertEqual((f.poverty_line(11, None, C), f.poverty_line(11, "AK", C), f.poverty_line(11, "HI", C)), (68860, 86110, 79210))
    def test_line_5_examples(self):
        # Worksheet 2: 0.9984 -> 99, 1.8565 -> 185, 3.997 -> 399; over 400% -> 401
        self.assertEqual((f.line_5(9984, 10000, C), f.line_5(18565, 10000, C), f.line_5(39970, 10000, C), f.line_5(41000, 10000, C)), (99, 185, 399, 401))
    def test_table_2_values(self):
        self.assertEqual([str(f.applicable_figure(x, C)) for x in (150, 200, 251, 353, 400)], ["0.0000", "0.0200", "0.0404", "0.0733", "0.0850"])
    def test_table_5(self):
        rows = [(199, 375, 750), (200, 975, 1950), (299, 975, 1950), (300, 1625, 3250), (399, 1625, 3250)]
        for l5, single, other in rows:
            self.assertEqual((f.repayment_limit(l5, True, C), f.repayment_limit(l5, False, C)), (single, other), l5)
        self.assertIsNone(f.repayment_limit(400, True, C))

if __name__ == "__main__": unittest.main()
