import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calc"))
from form_7203 import run

class T(unittest.TestCase):
    def test_income_distribution_and_ending_basis(self):
        r = run({"beginning_stock_basis": 10000, "income": {"3a": 20000, "3d": 500}, "distributions": 15000, "nondeductible": {"8a": 1000}})
        L = r["lines"]
        self.assertEqual((L["4"], L["5"], L["7"], L["10"], L["15"]), (20500, 30500, 15500, 14500, 14500))

    def test_distribution_over_basis_is_capital_gain(self):
        r = run({"beginning_stock_basis": 5000, "distributions": 8000})
        self.assertEqual((r["lines"]["7"], r["gives_lines"]["form_8949.distribution_gain"]), (0, 3000))

    def test_loss_limited_by_stock_then_debt_then_carried(self):
        # stock basis 6,000, debt basis 4,000; ordinary loss 15,000: 6,000 against stock, 4,000 against debt, 5,000 carried
        r = run({"beginning_stock_basis": 6000, "losses": {"35": 15000}, "loan": {"beginning_balance": 4000, "beginning_debt_basis": 4000}})
        p = r["part_iii"]["35"]
        self.assertEqual((p["c"], p["d"], p["e"], r["lines"]["15"], r["lines"]["31"]), (6000, 4000, 5000, 0, 0))
        self.assertEqual(r["gives_lines"]["schedule_e.allowed_losses"]["ordinary"], 10000)

    def test_pro_rata_between_loss_items(self):
        # basis 6,000; ordinary loss 9,000 and section 179 3,000: 3/4 and 1/4 of 6,000
        r = run({"beginning_stock_basis": 6000, "losses": {"35": 9000, "41": 3000}})
        self.assertEqual((r["part_iii"]["35"]["c"], r["part_iii"]["41"]["c"], r["part_iii"]["35"]["e"], r["part_iii"]["41"]["e"]), (4500, 1500, 4500, 1500))

    def test_prior_carryover_and_debt_restoration(self):
        # loan 10,000 with debt basis reduced to 4,000; 2025 income 8,000 (net increase) restores 6,000 of debt basis first
        r = run({"beginning_stock_basis": 0, "income": {"3a": 8000}, "loan": {"beginning_balance": 10000, "beginning_debt_basis": 4000}})
        L = r["lines"]
        self.assertEqual((L["23"], L["24"], L["12"], L["15"]), (6000, 10000, 6000, 2000))

    def test_repayment_of_reduced_basis_loan(self):
        # loan 10,000, debt basis 5,000, repaid 4,000: 2,000 nontaxable, 2,000 gain (formal note: capital)
        r = run({"beginning_stock_basis": 0, "loan": {"beginning_balance": 10000, "beginning_debt_basis": 5000, "repayment": 4000, "kind": "formal"}})
        L = r["lines"]
        self.assertEqual((L["26"], L["34"], L["31"]), (2000, 2000, 3000))
        self.assertEqual(r["gives_lines"]["loan_repayment_gain"]["character"], "capital (Form 8949)")

    def test_nondeductible_in_excess_of_stock_reduces_debt(self):
        r = run({"beginning_stock_basis": 1000, "nondeductible": {"8a": 3000}, "loan": {"beginning_balance": 5000}})
        self.assertEqual((r["lines"]["10"], r["lines"]["28"], r["lines"]["29"]), (0, 2000, 3000))

if __name__ == "__main__":
    unittest.main()
