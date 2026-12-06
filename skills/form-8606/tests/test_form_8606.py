import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import form_8606 as m

class T(unittest.TestCase):
    def test_backdoor_clean(self):
        r = m.run({"nondeductible_contributions": 7000, "basis_prior": 0, "traditional_value_dec31": 0, "conversions": 7010}, 2025)
        L = r["lines"]
        # 7,000/7,010 = 0.99857; 0.99857 x 7,010 = 6,999.98 -> 7,000; the $10 of earnings is taxable
        self.assertEqual((L["3"], L["9"], L["10"], L["11"], L["14"], L["18"]), (7000, 7010, "0.99857", 7000, 0, 10))

    def test_backdoor_pro_rata(self):
        # 7,000 basis; 63,000 pre-tax left at year end; 7,000 converted -> 7,000/70,000 = 0.100
        r = m.run({"nondeductible_contributions": 7000, "basis_prior": 0, "traditional_value_dec31": 63000, "conversions": 7000}, 2025)
        L = r["lines"]
        self.assertEqual((L["9"], L["10"], L["11"], L["14"], L["18"]), (70000, "0.10000", 700, 6300, 6300))
        self.assertEqual(r["gives_lines"]["form_1040.ira_taxable_from_8606"], 6300)

    def test_contribution_only(self):
        r = m.run({"nondeductible_contributions": 7000, "basis_prior": 14000}, 2025)
        self.assertEqual(r["lines"], {"1": 7000, "2": 14000, "3": 21000, "14": 21000}); self.assertEqual(r["basis_carryforward"], 21000)

    def test_distribution_with_basis(self):
        # basis 20,000; value 80,000; distribution 20,000 -> 20,000/100,000 = 0.200
        r = m.run({"basis_prior": 20000, "traditional_value_dec31": 80000, "distributions": 20000}, 2025)
        L = r["lines"]
        self.assertEqual((L["10"], L["12"], L["14"], L["15c"]), ("0.20000", 4000, 16000, 16000))

    def test_line_10_caps_at_one(self):
        r = m.run({"nondeductible_contributions": 7000, "basis_prior": 0, "traditional_value_dec31": 0, "conversions": 6900}, 2025)
        self.assertEqual(r["lines"]["10"], "1.00000"); self.assertEqual(r["lines"]["18"], 0)

    def test_rounding_never_overstates_basis(self):
        # 1,000/3,001 = 0.33322 (half-up); 0.33322 x 3,001 = 999.99 -> 1,000, exactly the basis
        r = m.run({"nondeductible_contributions": 1000, "basis_prior": 0, "traditional_value_dec31": 0, "conversions": 1500, "distributions": 1501}, 2025)
        L = r["lines"]
        self.assertLessEqual(L["13"], L["5"]); self.assertGreaterEqual(L["14"], 0)

    def test_roth_nonqualified(self):
        r = m.run({"roth_distributions": 40000, "roth_basis_contributions": 30000, "roth_basis_conversions": 0}, 2025)
        L = r["lines"]
        self.assertEqual((L["21"], L["23"], L["24"], L["25c"]), (40000, 10000, 0, 10000))

    def test_roth_within_basis_stops(self):
        r = m.run({"roth_distributions": 5000, "roth_basis_contributions": 30000}, 2025)
        self.assertEqual(r["lines"]["23"], 0); self.assertNotIn("25c", r["lines"])

    def test_first_home_limit(self):
        r = m.run({"roth_distributions": 40000, "first_home_expenses": 15000, "prior_first_home": 2000, "roth_basis_contributions": 0}, 2025)
        self.assertEqual(r["lines"]["20"], 8000)

    def test_asks_for_value(self):
        r = m.run({"basis_prior": 1000, "distributions": 5000}, 2025)
        self.assertIn("taxpayer_ira_value", [g["gap_id"] for g in r["open_items"]])

class TWorksheet11(unittest.TestCase):
    def test_pub_590b_rose_green(self):
        # Pub. 590-B (2025), Worksheet 1-1 example (Rose Green): basis 300, 2,000 contributed for 2025 (500 nondeductible),
        # 5,000 converted to a Roth IRA, year-end value 20,000. Worksheet line 8 460, line 9 4,540, line 10 4,540, line 11 0.
        # Form 8606: line 1 500, 2 300, 3 800, 13 460, 14 340, 15c 0, 16 5,000, 17 460, 18 4,540.
        ws = {1: 300, 2: 2000, 3: 2300, 4: 20000, 5: 5000, 6: 25000, 7: "0.09200", 8: 460, 9: 4540, 10: 4540, 11: 0}
        r = m.run({"nondeductible_contributions": 500, "basis_prior": 300, "traditional_value_dec31": 20000, "conversions": 5000, "worksheet_1_1": ws}, 2025)
        L = r["lines"]
        self.assertEqual((L["1"], L["2"], L["3"], L["13"], L["14"], L["15c"], L["16"], L["17"], L["18"]), (500, 300, 800, 460, 340, 0, 5000, 460, 4540))
        self.assertEqual((r["basis_carryforward"], r["gives_lines"]["form_1040.ira_taxable_from_8606"], r["ready"]), (340, 4540, True))

    def test_basis_below_worksheet_line_8_uses_lines_6_to_15(self):
        # Form 8606 line 5 (100) less than worksheet line 8: complete lines 6-15c the usual way
        ws = {8: 460, 9: 4540, 10: 4540, 11: 0}
        r = m.run({"nondeductible_contributions": 0, "basis_prior": 100, "traditional_value_dec31": 20000, "conversions": 5000, "worksheet_1_1": ws}, 2025)
        self.assertEqual((r["lines"]["9"], r["lines"]["11"], r["lines"]["18"]), (25000, 20, 4980))

class TPub590BRoth(unittest.TestCase):
    """Roth IRA examples in Pub. 590-B (2025), chapter 2."""
    def test_ishmael_first_home(self):
        # conversions 10,000 (2005) and 20,000 (2016); regular contributions 55,500; 85,500 taken for a first home in 2025.
        # Chart: line 19 85,500, line 20 10,000, line 22 55,500 -> line 21 75,500, line 23 20,000, line 24 30,000, line 25c 0
        r = m.run({"roth_distributions": 85500, "first_home_expenses": 85500, "prior_first_home": 0,
                   "roth_basis_contributions": 55500, "roth_basis_conversions": 30000}, 2025)
        L = r["lines"]
        self.assertEqual((L["19"], L["20"], L["21"], L["22"], L["23"], L["24"], L["25c"]), (85500, 10000, 75500, 55500, 20000, 30000, 0))

    def test_amelia_ordering(self):
        # 5,000 regular contribution then 7,000 out; 80,000 converted in 2021: first 5,000 is the contribution, the next 2,000 conversion; none taxable
        r = m.run({"roth_distributions": 7000, "roth_basis_contributions": 5000, "roth_basis_conversions": 80000}, 2025)
        L = r["lines"]
        self.assertEqual((L["22"], L["23"], L["24"], L["25c"]), (5000, 2000, 80000, 0))

    def test_hibbard_child(self):
        # each child's 4,000: 1,000 regular contributions, 2,500 conversion, 500 earnings -> 500 taxable
        r = m.run({"roth_distributions": 4000, "roth_basis_contributions": 1000, "roth_basis_conversions": 2500}, 2025)
        self.assertEqual((r["lines"]["23"], r["lines"]["25c"]), (3000, 500))

if __name__ == "__main__":
    unittest.main()
