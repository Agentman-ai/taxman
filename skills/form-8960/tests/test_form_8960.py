import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8960 as f
class T(unittest.TestCase):
    def test_nii_smaller(self):
        # NII 10,000 + 20,000 + 30,000 = 60,000; MAGI 360,000 - 200,000 = 160,000; 3.8% x 60,000 = 2,280
        r = f.run({"filing_status": "single", "agi": 360000, "taxable_interest": 10000, "ordinary_dividends": 20000, "capital_gain": 30000}, 2025); L = r["lines"]
        self.assertEqual((L["8"], L["12"], L["15"], L["16"], L["17"]), (60000, 60000, 160000, 60000, 2280))
    def test_magi_excess_smaller(self):
        r = f.run({"filing_status": "mfj", "agi": 270000, "ordinary_dividends": 50000}, 2025)
        self.assertEqual((r["lines"]["16"], r["lines"]["17"]), (20000, 760))
        r = f.run({"filing_status": "mfs", "agi": 130000, "taxable_interest": 50000}, 2025)
        self.assertEqual(r["lines"]["17"], 190)
        self.assertEqual(f.run({"filing_status": "single", "agi": 190000, "taxable_interest": 50000}, 2025)["lines"]["17"], 0)
    def test_capital_loss_and_business(self):
        r = f.run({"filing_status": "single", "agi": 300000, "taxable_interest": 5000, "capital_gain": -3000,
                   "businesses": [{"name": "Shop", "net": 120000, "materially_participates": True}]}, 2025); L = r["lines"]
        self.assertEqual((L["4a"], L["4b"], L["4c"], L["5d"], L["8"], L["17"]), (120000, -120000, 0, -3000, 2000, 76))
        r = f.run({"filing_status": "single", "agi": 300000, "businesses": [{"net": 1000}]}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "8960_material_participation")
    def test_state_tax_allocation(self):
        # itemizer: 20,000 state income tax deducted x (60,000 / 400,000) = 3,000; NII 57,000
        r = f.run({"filing_status": "single", "agi": 400000, "ordinary_dividends": 60000, "state_income_tax_deducted": 20000}, 2025)
        self.assertEqual((r["lines"]["9b"], r["lines"]["12"], r["lines"]["17"]), (3000, 57000, 2166))
    def test_refer_outs(self):
        for k in ("rental_royalty_farm_k1", "annuities_subject_to_niit", "form_2555"):
            r = f.run({"filing_status": "single", "agi": 300000, "taxable_interest": 1000, k: 1}, 2025)
            self.assertEqual((r["ready"], r["gives_lines"]["schedule_2.net_investment_income_tax"]), (False, 0), k)
    def test_investment_interest_line_9a(self):
        # interest 40,000; Schedule A line 9 deducts 10,000 of investment interest: line 9a 10,000; NII 30,000 x 3.8% = 1,140
        r = f.run({"filing_status": "single", "agi": 300000, "taxable_interest": 40000, "investment_interest_deducted": 10000}, 2025)
        self.assertEqual((r["lines"]["9a"], r["lines"]["12"], r["lines"]["17"], r["ready"]), (10000, 30000, 1140, True))
class TScheduleE(unittest.TestCase):
    def test_rental_and_nonpassive_k1(self):
        # line 4a = 20,000 rent + 20,000 nonpassive K-1; line 4b removes the K-1; NII 20,000 x 3.8% = 760
        r = f.run({"filing_status": "single", "agi": 300000, "schedule_e": 40000, "schedule_e_nonpassive_business": -20000}, 2025)
        self.assertEqual((r["lines"]["4a"], r["lines"]["4b"], r["lines"]["4c"], r["lines"]["17"]), (40000, -20000, 20000, 760))

class TForm4797(unittest.TestCase):
    def test_schedule_1_line_4_in_line_5a(self):
        # rental sold: 158,000 on line 7 plus 1,000 recapture on Schedule 1 line 4; NII 159,000; MAGI excess 150,000 -> 5,700
        r = f.run({"filing_status": "single", "agi": 350000, "capital_gain": 158000, "schedule_1_line_4": 1000}, 2025)
        self.assertEqual((r["lines"]["5a"], r["lines"]["16"], r["lines"]["17"]), (159000, 150000, 5700))

    def test_form_2555_magi(self):
        # Line 13 MAGI Worksheet: AGI plus Form 2555 line 42 less the line 44 deductions allocable to it
        r = f.run({"filing_status": "single", "agi": 120000, "ordinary_dividends": 100000, "form_2555": [{"line_42": 130000, "line_44_allocable": 5000}]}, 2025)
        self.assertEqual((r["lines"]["13"], r["lines"]["15"], r["lines"]["16"], r["lines"]["17"], r["ready"]), (245000, 45000, 45000, 1710, True))

if __name__ == "__main__": unittest.main()
