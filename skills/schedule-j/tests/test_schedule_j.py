import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tax-computation", "calc"))
import schedule_j as j
import tax_computation as tc

TC = tc.load_rules(2025)
C = j.load_rules(2025)
taxfn = lambda ti: tc.tax_on(ti, "single", TC)
BASE = {2022: {"filing_status": "single", "taxable_income": 10000, "tax": 1000},
        2023: {"filing_status": "single", "taxable_income": 12000, "tax": 1220},
        2024: {"filing_status": "single", "taxable_income": 15000, "tax": 1568}}

class T(unittest.TestCase):
    def test_rate_schedules(self):
        # base-year tax from the printed Tax Rate Schedules (Schedule J instructions)
        self.assertEqual(j.schedule_tax(30000, 2022, "single", C), 3395)       # 1,027.50 + 12% x 19,725 = 3,394.50
        self.assertEqual(j.schedule_tax(32000, 2023, "single", C), 3620)
        self.assertEqual(j.schedule_tax(35000, 2024, "single", C), 3968)
        self.assertEqual(j.schedule_tax(200000, 2023, "mfj", C), 34800)       # 32,580 + 24% x 9,250 (Rev. Proc. 2022-38)
        self.assertEqual(j.schedule_tax(100000, 2024, "qss", C), 12106)       # joint column: 10,852 + 22% x 5,700
        self.assertEqual(j.schedule_tax(-500, 2024, "single", C), 0)

    def test_averaging(self):
        # TI 120,000, elected farm income 60,000: a third (20,000) added to each base year
        r = j.run({"taxable_income": 120000, "elected_farm_income": 60000, "base_years": BASE}, 2025, taxfn)
        L = r["lines"]
        self.assertEqual((L["3"], L["6"], L["7"], L["8"], L["11"], L["12"], L["15"], L["16"], L["22"]), (60000, 20000, 30000, 3395, 32000, 3620, 35000, 3968, 3788))
        self.assertEqual(L["4"], taxfn(60000))
        self.assertEqual(L["23"], L["4"] + 3395 + 3620 + 3968 - 3788)
        self.assertTrue(r["use_schedule_j"]); self.assertLess(L["23"], taxfn(120000))
        self.assertEqual(r["gives_lines"]["form_6251.line_10_tax"], taxfn(120000))
        self.assertEqual(r["for_2026_schedule_j"]["line_5_from_line_11"], 32000)

    def test_negative_base_year_and_cap(self):
        # 2022 taxable income -25,000 (Taxable Income Worksheet): line 7 = max(0, -25,000 + 20,000) = 0
        b = {**BASE, 2022: {"filing_status": "single", "taxable_income": -25000, "tax": 0}}
        r = j.run({"taxable_income": 120000, "elected_farm_income": 60000, "base_years": b}, 2025, taxfn)
        self.assertEqual((r["lines"]["7"], r["lines"]["8"]), (0, 0))
        r = j.run({"taxable_income": 50000, "elected_farm_income": 80000, "farm_taxable_income": 45000, "base_years": BASE}, 2025, taxfn)
        self.assertEqual(r["lines"]["2a"], 45000)

    def test_base_year_qdcg(self):
        # 2024 base year had 10,000 of qualified dividends: line 15 35,000 is all under the 47,025 0% limit, so 25,000 ordinary
        b = {**BASE, 2024: {"filing_status": "single", "taxable_income": 15000, "tax": 568, "qualified_dividends": 10000}}
        r = j.run({"taxable_income": 120000, "elected_farm_income": 60000, "base_years": b}, 2025, taxfn)
        self.assertEqual((r["lines"]["16"], r["worksheets"]["2024"][9]), (2768, 10000))     # 1,160 + 12% x 13,400 = 2,768

    def test_not_better_and_refer_out(self):
        hi = {y: {"filing_status": "single", "taxable_income": 300000, "tax": j.schedule_tax(300000, y, "single", C)} for y in (2022, 2023, 2024)}
        r = j.run({"taxable_income": 60000, "elected_farm_income": 30000, "base_years": hi}, 2025, taxfn)
        self.assertFalse(r["use_schedule_j"]); self.assertEqual(r["gives_lines"]["form_1040.tax"], taxfn(60000))
        self.assertFalse(j.run({"taxable_income": 1, "elected_farm_income": 1, "base_years": {}}, 2025, taxfn)["ready"])

class TCapitalGain(unittest.TestCase):
    # 2025: TI 150,000 with a 30,000 farm net capital gain (6,000 unrecaptured section 1250); elected farm income 90,000 (2b 30,000, 2c 6,000)
    @staticmethod
    def taxfn_g(ti, gain_reduction=0, unrecaptured_1250_reduction=0):
        g = 30000 - gain_reduction
        if g <= 0:
            return tc.tax_on(ti, "single", TC)
        return tc.schedule_d_tax_worksheet(ti, 0, g, g, 0, 6000 - unrecaptured_1250_reduction, "single", TC)[47]

    def test_elected_capital_gain(self):
        r = j.run({"taxable_income": 150000, "elected_farm_income": 90000, "elected_net_capital_gain": 30000, "elected_unrecaptured_1250": 6000,
                   "total_net_capital_gain": 30000, "base_years": BASE}, 2025, self.taxfn_g)
        L, W = r["lines"], r["worksheets"]
        # line 4: the gain is all elected, so 60,000 is ordinary
        self.assertEqual((L["2b"], L["2c"], L["3"], L["4"]), (30000, 6000, 60000, tc.tax_on(60000, "single", TC)))
        # 2022: line 7 40,000 with 10,000 of gain (2,000 section 1250) on Schedule D Tax Worksheet lines 7 and 11:
        # line 21 32,000 ordinary (2022 schedules: 1,027.50 + 12% x 21,725 = 3,634.50), 8,000 at 0%
        self.assertEqual((W["2022"][9], W["2022"][12], W["2022"][21], W["2022"][22], W["2022"][44], L["8"]), (10000, 2000, 32000, 8000, 3635, 3635))
        # 2023: line 11 42,000; 34,000 ordinary = 1,100 + 12% x 23,000 = 3,860; 2024: line 15 45,000; 37,000 = 1,160 + 12% x 25,400 = 4,208
        self.assertEqual((L["11"], L["12"], L["15"], L["16"]), (42000, 3860, 45000, 4208))
        self.assertEqual(L["23"], L["4"] + 3635 + 3860 + 4208 - 3788)
        self.assertTrue(r["use_schedule_j"]); self.assertTrue(r["ready"])

    def test_2b_limits(self):
        r = j.run({"taxable_income": 150000, "elected_farm_income": 20000, "elected_net_capital_gain": 30000, "elected_unrecaptured_1250": 25000,
                   "total_net_capital_gain": 30000, "base_years": BASE}, 2025, self.taxfn_g)
        self.assertEqual((r["lines"]["2b"], r["lines"]["2c"]), (20000, 20000))

    def test_base_year_capital_loss_not_netted(self):
        # 2024 had a net capital loss (Schedule D lines 15 and 16 negative): the third of 2b isn't reduced by it
        b = {**BASE, 2024: {"filing_status": "single", "taxable_income": 15000, "tax": 1568, "schedule_d": {"15": -3000, "16": -3000}}}
        r = j.run({"taxable_income": 150000, "elected_farm_income": 90000, "elected_net_capital_gain": 30000, "total_net_capital_gain": 30000,
                   "base_years": b}, 2025, self.taxfn_g)
        self.assertEqual(r["worksheets"]["2024"][7], 10000)

    def test_base_year_sdtw_without_election(self):
        # a 2024 base year that itself had unrecaptured section 1250 gain uses its Schedule D Tax Worksheet
        b = {**BASE, 2024: {"filing_status": "single", "taxable_income": 15000, "tax": 1568, "schedule_d": {"15": 4000, "16": 4000, "19": 4000}}}
        r = j.run({"taxable_income": 120000, "elected_farm_income": 60000, "base_years": b}, 2025, taxfn)
        self.assertEqual(r["worksheets"]["2024"][47], r["lines"]["16"])
        self.assertIn(40, r["worksheets"]["2024"])

class Y2026(unittest.TestCase):
    def test_base_years_2023_2025(self):
        C6 = j.load_rules(2026)
        self.assertEqual(C6["base_years"]["value"], [2023, 2024, 2025])
        self.assertEqual(j.schedule_tax(60000, 2025, "single", C6), 8114)   # 5,578.50 + 22% x 11,525 (Rev. Proc. 2024-40)
        b = {2023: {"filing_status": "single", "taxable_income": 12000, "tax": 1220}, 2024: {"filing_status": "single", "taxable_income": 15000, "tax": 1568},
             2025: {"filing_status": "single", "taxable_income": 40000, "tax": 4561}}
        r = j.run({"taxable_income": 120000, "elected_farm_income": 60000, "base_years": b}, 2026, taxfn)
        L = r["lines"]
        self.assertEqual((L["8"], L["12"], L["15"], L["16"]), (3620, 3968, 60000, 8114))
        self.assertEqual(sorted(r["worksheets"]), ["2023", "2024", "2025"])

if __name__ == "__main__": unittest.main()
