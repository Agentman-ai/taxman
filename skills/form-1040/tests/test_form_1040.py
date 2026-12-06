import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_1040 as m

class T(unittest.TestCase):
    def test_income(self):
        v = m.income({"wages_w2": 180000, "taxable_interest": 1200, "ordinary_dividends": 3000, "qualified_dividends": 2500,
                      "capital_gain": 1000, "tax_exempt_interest": 400, "schedule_1_adjustments": 0})
        self.assertEqual((v["wages_total"], v["total_income"], v["agi"]), (180000, 185200, 185200))   # exempt interest and qualified dividends are not added again
    def test_adjustments_and_loss(self):
        v = m.income({"wages_w2": 60000, "capital_gain": -3000, "schedule_1_adjustments": 2500})
        self.assertEqual(v["agi"], 54500)
    def test_choose_deduction(self):
        self.assertEqual(m.choose_deduction(31500, 43000), (43000, "itemized"))
        self.assertEqual(m.choose_deduction(31500, 20000), (31500, "standard"))
        self.assertEqual(m.choose_deduction(0, 9000, must_itemize=True), (9000, "itemized"))
        self.assertEqual(m.choose_deduction(15750, 9000, elect_to_itemize=True), (9000, "itemized"))
        self.assertEqual(m.choose_deduction(15750), (15750, "standard"))
    def test_taxable_income_floor(self):
        self.assertEqual(m.taxable_income(20000, 31500)["taxable_income"], 0)
        self.assertEqual(m.taxable_income(185200, 43000, 500, 1000)["taxable_income"], 140700)
    def test_totals_refund(self):
        v = m.totals({"tax": 20867, "withholding_w2": 22000})
        self.assertEqual((v["total_tax"], v["payments_total"], v["refund"], v["amount_owed"]), (20867, 22000, 1133, 0))
    def test_totals_owed_and_credits(self):
        v = m.totals({"tax": 9000, "schedule_2_additional_tax": 500, "child_credits": 4000, "other_taxes": 1200,
                      "withholding_w2": 5000, "estimated_payments": 1000, "estimated_tax_penalty": 40})
        self.assertEqual((v["tax_after_credits"], v["total_tax"], v["amount_owed"], v["refund"]), (5500, 6700, 740, 0))
        self.assertEqual(m.totals({"tax": 1000, "child_credits": 4000})["tax_after_credits"], 0)
    def test_apply_to_next_year(self):
        v = m.totals({"tax": 1000, "withholding_w2": 3000, "applied_to_next_year": 500})
        self.assertEqual((v["overpaid"], v["refund"]), (2000, 1500))
    def test_penalty_with_overpayment(self):
        # 2025 Instructions for Form 1040, line 38: with an overpayment, lines 35a + 36 + 38 = line 34
        v = m.totals({"tax": 1000, "withholding_w2": 3000, "applied_to_next_year": 1900, "estimated_tax_penalty": 300})
        self.assertEqual((v["overpaid"], v["applied_to_next_year"], v["refund"], v["amount_owed"]), (2000, 1700, 0, 0))
        # penalty more than the overpayment: 35a and 36 are 0, line 37 = 38 - 34
        v = m.totals({"tax": 1000, "withholding_w2": 1200, "estimated_tax_penalty": 300})
        self.assertEqual((v["overpaid"], v["refund"], v["amount_owed"]), (200, 0, 100))
    def test_lines_2025(self):
        L = m.to_lines({**m.income({"wages_w2": 100}), **m.taxable_income(100, 50, 7, 9)}, 2025)
        self.assertEqual((L["1a"], L["11a"], L["11b"], L["13a"], L["13b"], L["15"]), (100, 100, 100, 7, 9, 34))

if __name__ == "__main__":
    unittest.main()
