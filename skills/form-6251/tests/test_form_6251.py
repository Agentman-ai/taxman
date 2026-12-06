import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_6251 as f
class T(unittest.TestCase):
    def test_typical_none(self):
        r = f.run({"filing_status": "mfj", "agi": 185200, "total_deductions": 43000, "itemized": True, "schedule_a_taxes": 14000,
                   "regular_tax": 20867, "taxable_income": 142200}, 2025)
        self.assertEqual(r["lines"]["4"], 156200); self.assertEqual(r["lines"]["6"], 19200)
        self.assertEqual(r["lines"]["7"], 4992); self.assertEqual(r["lines"]["11"], 0); self.assertFalse(r["required"])
    def test_iso_triggers_amt(self):
        # single, wages 150,000, std deduction, ISO spread 200,000
        r = f.run({"filing_status": "single", "agi": 150000, "total_deductions": 15750, "standard_deduction": 15750,
                   "iso_bargain_element": 200000, "regular_tax": 28761, "taxable_income": 134250}, 2025)
        L = r["lines"]
        self.assertEqual(L["4"], 350000); self.assertEqual(L["5"], 88100); self.assertEqual(L["6"], 261900)
        self.assertEqual(L["7"], 261900 * 28 // 100 - 4782 + (1 if (261900 * 28) % 100 >= 50 else 0))
        self.assertEqual(L["11"], L["7"] - 28761); self.assertTrue(r["required"])
    def test_exemption_phaseout(self):
        r = f.run({"filing_status": "single", "agi": 900000, "total_deductions": 15750, "standard_deduction": 15750, "regular_tax": 0}, 2025)
        self.assertEqual(r["lines"]["5"], 88100 - (900000 - 626350) // 4 - (1 if (900000 - 626350) % 4 >= 2 else 0))
        r = f.run({"filing_status": "single", "agi": 1000000, "total_deductions": 0, "regular_tax": 0}, 2025)
        self.assertEqual(r["lines"]["5"], 0)
    def test_senior_deduction_added_back(self):
        r = f.run({"filing_status": "mfj", "agi": 100000, "total_deductions": 46100, "senior_deduction": 12000, "standard_deduction": 34100, "regular_tax": 0}, 2025)
        self.assertEqual(r["lines"]["1b"], 100000 - 34100); self.assertEqual(r["lines"]["4"], 100000)
    def test_part_iii_capital_gains(self):
        r = f.run({"filing_status": "single", "agi": 820000, "total_deductions": 65000, "itemized": True, "schedule_a_taxes": 40000,
                   "qdcg_line4": 500000, "qdcg_line5": 255000, "taxable_income": 755000, "regular_tax": 208297}, 2025)
        P = r["lines"]["part_iii"]
        self.assertEqual(P[40], min(P[38], P[39])); self.assertEqual(r["lines"]["11"], max(0, P[40] - 208297))
    def test_mfs_addback_and_refer(self):
        r = f.run({"filing_status": "mfs", "agi": 920350, "total_deductions": 0, "regular_tax": 0}, 2025)
        self.assertEqual(r["lines"]["4"], 925350)
        self.assertFalse(f.run({"filing_status": "single", "agi": 1, "passive_activity_adjustment": 500}, 2025)["ready"])
class TScheduleDTaxWorksheet(unittest.TestCase):
    def test_part_iii_with_unrecaptured_1250(self):
        # AMTI 400,000 - 88,100 = 311,900; line 15 = min(98,000 + 60,000, SDTW line 10 158,000); 36 = 60,000 at 25%
        r = f.run({"filing_status": "single", "agi": 400000, "total_deductions": 15750, "standard_deduction": 15750, "taxable_income": 384250,
                    "schedule_d_tax_worksheet": {"10": 158000, "13": 98000, "14": 286250, "21": 226250}, "schedule_d_line_19": 60000,
                    "regular_tax": 79163}, 2025)
        P = r["lines"]["part_iii"]
        self.assertEqual((P[12], P[15], P[17], P[18], P[30], P[35], P[36], P[37], P[40], r["lines"]["11"]), (311900, 158000, 153900, 40014, 98000, 251900, 60000, 15000, 69714, 0))

    def test_foreign_earned_income_worksheet(self):
        # 2025 Instructions, Foreign Earned Income Tax Worksheet line 7: 26% of (line 6 + 2c) less 26% of 2c, here 2c over $239,100 so 28% less $4,782
        import form_6251 as f
        r = f.run({"filing_status": "single", "agi": 120000, "total_deductions": 15750, "standard_deduction": 15750, "taxable_income": 104250,
                   "regular_tax": 1, "form_2555": True, "foreign_earned_income_tax_worksheet": {"2a": 250000}}, 2025)
        W = r["lines"]["feitw"]
        self.assertEqual((W["1"], W["3"], W["4"], W["5"], W["6"]), (r["lines"]["6"], r["lines"]["6"] + 250000,
                         round(W["3"] * 0.28) - 4782, 70000 - 4782, W["4"] - W["5"]))
        self.assertTrue(r["ready"])

    def test_foreign_earned_income_worksheet_part_iii(self):
        # 6251 line 6 60,000 with 20,000 qualified dividends and 130,000 excluded: Part III on line 3 (190,000); lines 20 and 27 take
        # the regular worksheet's line 5 (160,000): 170,000 x 26% = 44,200 + 20,000 x 15% = 47,200 (< 49,400); less 33,800 = 13,400
        r = f.run({"filing_status": "single", "agi": 163850, "total_deductions": 15750, "standard_deduction": 0, "taxable_income": 50000,
                   "qdcg_line4": 20000, "regular_tax": 1, "form_2555": True,
                   "foreign_earned_income_tax_worksheet": {"2a": 130000, "qdcg_line5": 160000}}, 2025)
        W, P = r["lines"]["feitw"], r["lines"]["part_iii"]
        self.assertEqual((r["lines"]["6"], W["3"], P[13], P[17], P[18], P[30], P[31], P[38], P[39], W["4"], W["5"], W["6"]),
                         (60000, 190000, 20000, 170000, 44200, 20000, 3000, 47200, 49400, 47200, 33800, 13400))
        self.assertTrue(r["ready"])

    def test_foreign_earned_income_amt_capital_gain_excess(self):
        # line 6 15,000 with 20,000 of qualified dividends: AMT capital gain excess 5,000 comes off line 13
        r = f.run({"filing_status": "single", "agi": 103100, "total_deductions": 0, "standard_deduction": 0, "taxable_income": 15000,
                   "qdcg_line4": 20000, "regular_tax": 1, "form_2555": True,
                   "foreign_earned_income_tax_worksheet": {"2a": 130000, "qdcg_line5": 125000}}, 2025)
        self.assertEqual((r["lines"]["6"], r["lines"]["feitw"]["amt_capital_gain_excess"], r["lines"]["part_iii"][13]), (15000, 5000, 15000))

    def test_foreign_earned_income_with_schedule_d_tax_worksheet(self):
        # AMT line 6 = 113,100 - 88,100 = 25,000; regular Schedule D Tax Worksheet (on Foreign Earned Income Tax Worksheet line 3): first worksheet lines 6 0, 9 40,000, 10 40,000, Schedule D 19 10,000: AMT excess 15,000 -> line 9 25,000, line 19 0, line 13 25,000;
        # line 12 = 25,000 + 130,000 = 155,000; 15 = min(25,000, 25,000); 17 = 130,000 at 26% = 33,800; line 20 130,000 (regular worksheet 14),
        # 21 = 0; 27 130,000: 29 = 533,400 - 130,000 = 403,400; 30 = 25,000 at 15% = 3,750; 38 = 37,550 < 39 (155,000 x 26% = 40,300)
        r = f.run({"filing_status": "single", "agi": 113100, "total_deductions": 0, "standard_deduction": 0, "taxable_income": 30000,
                   "regular_tax": 1, "form_2555": True,
                   "foreign_earned_income_tax_worksheet": {"2a": 130000, "sdtw_6": 0, "sdtw_9": 40000, "sdtw_10": 40000, "sdtw_sd18": 0,
                                                           "sdtw_sd19": 10000, "sdtw_14": 130000, "sdtw_21": 130000}}, 2025)
        W, P = r["lines"]["feitw"], r["lines"]["part_iii"]
        self.assertEqual(r["lines"]["6"], 25000)
        self.assertEqual((W["amt_capital_gain_excess"], W["amt_sdtw"]["13"], P[12], P[14], P[15], P[18], P[30], P[31], P[38], P[39], W["4"], W["5"], W["6"]),
                         (15000, 25000, 155000, 0, 25000, 33800, 25000, 3750, 37550, 40300, 37550, 33800, 3750))
        self.assertTrue(r["ready"])

class TAdjustments(unittest.TestCase):
    def test_investment_interest_depletion_estate_depreciation(self):
        # single, AGI 300,000, standard deduction: 2c AMT Form 4952 allows 1,000 more (private activity bond interest is AMT
        # investment income) -> -1,000; 2d regular cost depletion 5,000 but AMT adjusted basis 3,000 -> 2,000; 2j 1,500; 2l -1,095
        r = f.run({"filing_status": "single", "agi": 300000, "total_deductions": 15750, "standard_deduction": 15750, "regular_tax": 70000,
                   "private_activity_bond_interest": 2000, "investment_interest": {"regular_line_8": 9000, "amt_line_8": 10000},
                   "depletion": [{"property": "gravel pit", "regular": 5000, "amt_adjusted_basis_end": 3000}],
                   "k1_estate_trust_box12a": 1500, "depreciation_adjustment_2l": -1095}, 2025)
        L = r["lines"]
        self.assertEqual((L["2c"], L["2d"], L["2g"], L["2j"], L["2l"], L["4"]), (-1000, 2000, 2000, 1500, -1095, 300000 - 15750 + 15750 - 1000 + 2000 + 2000 + 1500 - 1095))
        self.assertTrue(r["ready"])
        # percentage depletion by an independent producer isn't capped by basis
        r = f.run({"filing_status": "single", "agi": 100000, "total_deductions": 0, "regular_tax": 0,
                   "depletion": [{"property": "oil royalty", "regular": 5000, "amt_adjusted_basis_end": 0, "independent_producer_percentage": True}]}, 2025)
        self.assertEqual(r["lines"]["2d"], 0)

    def test_nol_and_atnold_90_percent(self):
        # AGI 50,000 after a 30,000 NOL deduction (2e adds it back); ATNOL carryover 100,000: AMTI without it 80,000 -> 2f -72,000
        r = f.run({"filing_status": "single", "agi": 50000, "total_deductions": 0, "regular_tax": 0, "nol_deduction": 30000, "atnol_carryover": 100000}, 2025)
        L = r["lines"]
        self.assertEqual((L["2e"], L["2f"], L["4"]), (30000, -72000, 8000))
        self.assertTrue(any("28,000" in n for n in r["notes"]))
        self.assertFalse(f.run({"filing_status": "single", "agi": 1, "atnol_excepted_losses": 5}, 2025)["ready"])

if __name__ == "__main__": unittest.main()
