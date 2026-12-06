import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import tax_computation as t

C = t.load_rules(2025)

class T(unittest.TestCase):
    def test_rows_printed_in_the_2025_tax_table(self):
        # (at least, single, joint, separate, head of household), read from the IRS table
        rows = [(0, 0, 0, 0, 0), (5, 1, 1, 1, 1), (15, 2, 2, 2, 2), (25, 4, 4, 4, 4), (50, 6, 6, 6, 6), (75, 9, 9, 9, 9),
                (2975, 299, 299, 299, 299), (3000, 303, 303, 303, 303), (3050, 308, 308, 308, 308),
                (49950, 5909, 5520, 5909, 5657), (50000, 5920, 5526, 5920, 5663), (50050, 5931, 5532, 5931, 5669)]
        for lo, s, j, m, h in rows:
            self.assertEqual((t.tax_on(lo, "single", C), t.tax_on(lo, "mfj", C), t.tax_on(lo, "mfs", C), t.tax_on(lo, "hoh", C)), (s, j, m, h), lo)
    def test_any_amount_in_a_band_gives_the_band_tax(self):
        self.assertEqual(t.tax_on(50049, "single", C), 5920)
    def test_schedule_continuity(self):
        # base amounts in the schedule equal the tax computed up to each threshold
        for st, rows in C["rate_schedule"]["by_filing_status"].items():
            for prev, row in zip(rows, rows[1:]):
                self.assertEqual(t.D(prev[1]) + (t.D(row[0]) - t.D(prev[0])) * t.D(prev[2]), t.D(row[1]), (st, row[0]))
    def test_at_and_above_table_limit(self):
        self.assertEqual(t.tax_on(120000, "mfj", C), 16228)      # 11,157 + 22% x 23,050
        self.assertEqual(t.tax_on(500000, "single", C), 144547)  # 57,231 + 35% x 249,475 = 144,547.25
        self.assertEqual(t.tax_on(700000, "single", C), 216020)  # 188,769.75 + 37% x 73,650
        self.assertEqual(t.tax_on(100000, "qss", C), 11828)      # joint column: 11,157 + 22% x 3,050
    def test_gains_all_at_15(self):
        L = t.gains_worksheet(150000, 10000, 20000, "mfj", C)
        self.assertEqual((L[5], L[9], L[17], L[18], L[21], L[22], L[23], L[24], L[25]), (120000, 0, 30000, 4500, 0, 16228, 20728, 22828, 20728))
    def test_gains_in_zero_band(self):
        L = t.gains_worksheet(40000, 5000, 0, "single", C)
        self.assertEqual((L[9], L[17], L[22], L[24], L[25]), (5000, 0, 3965, 4565, 3965))
    def test_gains_reach_20(self):
        L = t.gains_worksheet(700000, 0, 200000, "single", C)
        self.assertEqual((L[17], L[18], L[20], L[21], L[22], L[25]), (33400, 5010, 166600, 33320, 144547, 182877))
    def test_run(self):
        self.assertEqual(t.run({"filing_status": "single", "taxable_income": 50000}, 2025)["values"], {"tax": 5920, "method": "tax_table"})
        r = t.run({"filing_status": "mfj", "taxable_income": 142200, "qualified_dividends": 2500, "net_capital_gain": 1000}, 2025)
        self.assertEqual(r["gives_lines"]["form_1040.tax"], 20867)
        self.assertFalse(t.run({"filing_status": "single", "taxable_income": 1, "child_with_investment_income": True}, 2025)["ready"])

class TScheduleDTaxWorksheet(unittest.TestCase):
    def test_unrecaptured_1250_below_25_percent_bracket(self):
        # TI 200,000, gain 158,000 of which 60,000 unrecaptured: 98,000 at 15% = 14,700; line 21 102,000 at ordinary rates
        # (5,578.50 + 53,525 x 0.22 = 17,354); 14,700 + 17,354 = 32,054 < 41,063 regular
        r = t.run({"filing_status": "single", "taxable_income": 200000, "net_capital_gain": 158000,
                   "schedule_d": {"15": 158000, "16": 158000, "18": 0, "19": 60000}}, 2025)
        ws = r["worksheets"]["schedule_d_tax_worksheet"]
        self.assertEqual((ws[13], ws[21], ws[31], ws[40], ws[44], ws[46], ws[47], r["values"]["method"]), (98000, 102000, 14700, 0, 17354, 41063, 32054, "schedule_d_tax_worksheet"))

    def test_unrecaptured_1250_at_25_percent(self):
        # TI 400,000: ordinary 242,000 (54,503), 60,000 at 25% (15,000), 98,000 at 15% (14,700) = 84,203
        r = t.run({"filing_status": "single", "taxable_income": 400000, "net_capital_gain": 158000,
                   "schedule_d": {"15": 158000, "16": 158000, "18": 0, "19": 60000}}, 2025)
        ws = r["worksheets"]["schedule_d_tax_worksheet"]
        self.assertEqual((ws[39], ws[40], ws[44], ws[47]), (60000, 15000, 54503, 84203))

    def test_same_as_gains_worksheet_without_line_19(self):
        a = t.run({"filing_status": "mfj", "taxable_income": 150000, "qualified_dividends": 5000, "net_capital_gain": 20000}, 2025)
        b = t.schedule_d_tax_worksheet(150000, 5000, 20000, 20000, 0, 0, "mfj", C)
        self.assertEqual(a["values"]["tax"], b[47])


class TForeignEarnedIncome(unittest.TestCase):
    def test_stacking(self):
        # Foreign Earned Income Tax Worksheet: tax on 20,000 + 130,000 excluded (Tax Computation Worksheet: 150,000 x 24% - 7,153 = 28,847)
        # less tax on 130,000 (31,200 - 7,153 = 24,047) = 4,800
        import tax_computation as t
        r = t.run({"filing_status": "single", "taxable_income": 20000, "foreign_earned_income_tax_worksheet": {"2a": 130000}}, 2025)
        W = r["worksheets"]["foreign_earned_income_tax_worksheet"]
        self.assertEqual((W["3"], W["4"], W["5"], W["6"], r["gives_lines"]["form_1040.tax"]), (150000, 28847, 24047, 4800, 4800))

    def test_capital_gain_excess(self):
        # qualified dividends 30,000 over taxable income 20,000: a 10,000 capital gain excess comes off line 2 of the gains worksheet
        import tax_computation as t
        r = t.run({"filing_status": "single", "taxable_income": 20000, "qualified_dividends": 30000, "foreign_earned_income_tax_worksheet": {"2a": 130000}}, 2025)
        W = r["worksheets"]["foreign_earned_income_tax_worksheet"]
        self.assertEqual(W["capital_gain_excess"], 10000)
        self.assertEqual(W["6"], 3000)                                           # 20,000 of dividends at 15% on top of 130,000



class TFeitwSdtw(unittest.TestCase):
    def test_capital_gain_excess_with_schedule_d_tax_worksheet(self):
        # line 15 30,000 with 40,000 of long-term gain (10,000 unrecaptured section 1250) and 130,000 excluded: line 3 160,000;
        # first worksheet line 10 40,000, capital gain excess 10,000; the second takes it off line 9 (30,000) and line 19 (0):
        # 30,000 at 15% = 4,500 + tax on 130,000 (24,047) = 28,547 < 31,247; less 24,047 on line 2c = 4,500
        import tax_computation as t
        r = t.run({"filing_status": "single", "taxable_income": 30000, "net_capital_gain": 40000,
                   "schedule_d": {"15": 40000, "16": 40000, "18": 0, "19": 10000},
                   "foreign_earned_income_exclusion": True, "foreign_earned_income_tax_worksheet": {"2a": 130000}}, 2025)
        W = r["worksheets"]["foreign_earned_income_tax_worksheet"]; S = r["worksheets"]["schedule_d_tax_worksheet_feitw"]
        self.assertEqual((W["3"], W["capital_gain_excess"], S[9], S[13], S[31], S[44], S[47], W["5"], W["6"]),
                         (160000, 10000, 30000, 30000, 4500, 24047, 28547, 24047, 4500))
        self.assertEqual((W["sdtw_10"], W["sdtw_14"], W["sdtw_21"]), (40000, 130000, 130000))
        self.assertTrue(r["ready"]); self.assertEqual(r["values"]["tax"], 4500)

if __name__ == "__main__":
    unittest.main()
