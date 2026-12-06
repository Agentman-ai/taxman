"""One made-up 2025 household through all four skills in the order the core
skill will use. Expected values worked by hand (see comments)."""
import importlib.util, os, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "skills")
def load(skill, mod):
    spec = importlib.util.spec_from_file_location(mod, os.path.join(ROOT, skill, "calc", mod + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
main, fsd, sa, tc = load("form-1040", "form_1040"), load("filing-status-dependents", "filing_status_dependents"), load("schedule-a", "schedule_a"), load("tax-computation", "tax_computation")

class Household(unittest.TestCase):
    def test_joint_itemizers(self):
        Y = 2025
        inc = main.income({"wages_w2": 180000, "taxable_interest": 1200, "ordinary_dividends": 3000, "qualified_dividends": 2500, "capital_gain": 1000})
        self.assertEqual(inc["agi"], 185200)
        std = fsd.run({"filing_status": "mfj", "taxpayer_date_of_birth": "1975-06-01", "spouse_date_of_birth": "1977-02-10"}, Y)["gives_lines"]["household.standard_deduction"]
        self.assertEqual(std, 31500)
        a = sa.run({"filing_status": "mfj", "adjusted_gross_income": inc["agi"], "state_income_or_sales_tax": 12000, "real_estate_tax": 9000,
                    "mortgage_interest_1098": 18000, "charitable_cash": 4000}, Y)
        self.assertTrue(a["ready"])
        ded, which = main.choose_deduction(std, a["gives_lines"]["schedule_a.total_itemized_deductions"])
        self.assertEqual((ded, which), (43000, "itemized"))                 # 21,000 + 18,000 + 4,000
        ti = main.taxable_income(inc["agi"], ded)
        self.assertEqual(ti["taxable_income"], 142200)
        tax = tc.run({"filing_status": "mfj", "taxable_income": ti["taxable_income"], "qualified_dividends": 2500, "net_capital_gain": 1000}, Y)
        self.assertEqual(tax["gives_lines"]["form_1040.tax"], 20867)        # 3,500 x 15% + tax on 138,700 (20,342)
        tot = main.totals({"tax": tax["gives_lines"]["form_1040.tax"], "withholding_w2": 22000})
        L = main.to_lines({**inc, **ti, **tot}, Y)
        self.assertEqual((L["9"], L["11a"], L["12e"], L["15"], L["16"], L["24"], L["33"], L["34"], L["35a"], L["37"]),
                         (185200, 185200, 43000, 142200, 20867, 20867, 22000, 1133, 1133, 0))

if __name__ == "__main__":
    unittest.main()
