"""Hand-worked cases for both years. Run: python3 -m unittest discover -s tests"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_a as s

C25, _ = s.load_rules(2025)
C26, _ = s.load_rules(2026)

class Y2025(unittest.TestCase):
    def test_household(self):
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 185200, "state_income_or_sales_tax": 12000,
                   "real_estate_tax": 9000, "mortgage_interest_1098": 18000, "charitable_cash": 4000}, 2025)
        L = r["lines"]
        self.assertEqual((L["5e"], L["10"], L["14"], L["17"]), (21000, 18000, 4000, 43000))   # no charity floor in 2025
        self.assertNotIn("8d", L)
        self.assertTrue(r["ready"])
    def test_medical(self):
        self.assertEqual(s.medical(20000, 200000, C25)["medical_allowed"], 5000)
    def test_salt(self):
        self.assertEqual(s.salt(40000, 20000, 0, 550000, "mfj", C25)["salt_allowed"], 25000)   # 40,000 - 30% x 50,000
        self.assertEqual(s.salt(40000, 20000, 0, 600000, "mfj", C25)["salt_allowed"], 10000)   # floor
        self.assertEqual(s.salt(30000, 25000, 0, 300000, "single", C25)["salt_allowed"], 40000)
        self.assertEqual(s.salt(5000, 3000, 0, 900000, "mfj", C25)["salt_allowed"], 8000)
        self.assertEqual(s.salt(20000, 10000, 0, 300000, "mfs", C25)["salt_allowed"], 12500)  # half of (40,000 - 30% x 50,000)
    def test_no_2026_rules_leak(self):
        r = s.run({"filing_status": "single", "adjusted_gross_income": 1000000, "state_income_or_sales_tax": 80000,
                   "mortgage_interest_1098": 30000, "charitable_cash": 60000, "mortgage_insurance_premiums": 1500}, 2025)
        self.assertEqual(r["values"]["mortgage_insurance"], 0)
        self.assertEqual(r["values"]["gifts_total"], 60000)
        self.assertEqual(r["worksheets"]["overall_limit_reduction"], 0)
        self.assertEqual(r["lines"]["17"], 100000)                                               # 10,000 + 30,000 + 60,000
    def test_gambling_up_to_winnings(self):
        r = s.run({"filing_status": "single", "adjusted_gross_income": 90000, "gambling_losses": 5000, "gambling_winnings": 3000}, 2025)
        self.assertEqual(r["lines"]["16"], 3000)
    def test_medical_miles(self):
        r = s.run({"filing_status": "single", "adjusted_gross_income": 40000, "medical_expense": 4000, "medical_miles": 1000}, 2025)
        self.assertEqual(r["lines"]["1"], 4210)                                                  # 1,000 miles x 21 cents
        self.assertEqual(r["lines"]["4"], 1210)

class Y2026(unittest.TestCase):
    def test_household(self):
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 200000, "medical_expense": 20000,
                   "state_income_or_sales_tax": 18000, "real_estate_tax": 14000,
                   "mortgage_interest_1098": 22000, "charitable_cash": 6000}, 2026)
        L = r["lines"]
        self.assertEqual((L["4"], L["5e"], L["10"], L["15"], L["18"]), (5000, 32000, 22000, 5000, 64000))
    def test_salt(self):
        self.assertEqual(s.salt(40000, 20000, 0, 600000, "mfj", C26)["salt_allowed"], 11900)
        self.assertEqual(s.salt(40000, 20000, 0, 700000, "single", C26)["salt_allowed"], 10000)
        self.assertEqual(s.salt(30000, 25000, 0, 300000, "hoh", C26)["salt_allowed"], 40400)
        self.assertEqual(s.salt(20000, 10000, 0, 300000, "mfs", C26)["salt_allowed"], 13075)
        self.assertEqual(s.salt(40000, 20000, 0, 500000, "mfj", C26, excluded_foreign_income=100000)["salt_allowed"], 11900)
    def test_mortgage_insurance(self):
        self.assertEqual(s.mortgage_insurance(1500, 100000, "mfj", C26), 1500)
        self.assertEqual(s.mortgage_insurance(1500, 104000, "mfj", C26), 900)
        self.assertEqual(s.mortgage_insurance(1500, 104200, "mfj", C26), 750)
        self.assertEqual(s.mortgage_insurance(1500, 109001, "mfj", C26), 0)
        self.assertEqual(s.mortgage_insurance(1500, 52000, "mfs", C26), 900)
    def test_overall_limit(self):
        r = s.run({"filing_status": "single", "adjusted_gross_income": 1000000, "state_income_or_sales_tax": 80000,
                   "mortgage_interest_1098": 30000, "charitable_cash": 60000}, 2026)
        # 2026 Itemized Deduction Worksheet line 8: 5.4% of the smaller of 95,000 or 359,400 = 5,130 (the statute's 2/37 would give 5,135)
        self.assertEqual((r["worksheets"]["total_before_overall_limit"], r["worksheets"]["overall_limit_reduction"], r["lines"]["18"]), (95000, 5130, 89870))
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 800000, "state_income_or_sales_tax": 30000,
                   "mortgage_interest_1098": 40000, "charitable_cash": 54000}, 2026)
        self.assertEqual((r["worksheets"]["overall_limit_reduction"], r["lines"]["18"]), (1690, 98310))   # 5.4% of 31,300
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 500000, "mortgage_interest_1098": 40000}, 2026)
        self.assertEqual(r["worksheets"]["overall_limit_reduction"], 0)
    def test_refers_out(self):
        r = s.run({"filing_status": "single", "adjusted_gross_income": 150000, "charitable_cash": 2000, "charity_carryover": 4000}, 2026)
        self.assertFalse(r["ready"])
        # 2026 uses the full Pub. 526 limits, then the 0.5% floor: a carryover is handled, but its year and kind are asked for
        self.assertIn("charity_carryover_detail", [x.get("gap_id") for x in r["open_items"]])
    def test_gambling_2026(self):
        # 2026 Schedule A line 17a: the lesser of 90% of losses or winnings
        r = s.run({"filing_status": "single", "adjusted_gross_income": 90000, "gambling_losses": 5000, "gambling_winnings": 9000}, 2026)
        self.assertEqual(r["values"]["other_total"], 4500)
        r = s.run({"filing_status": "single", "adjusted_gross_income": 90000, "gambling_losses": 12000, "gambling_winnings": 9000}, 2026)
        self.assertEqual(r["values"]["other_total"], 9000)
    def test_medical_mileage_2026(self):
        # Notice 2026-10: 20.5 cents through June 30; Announcement 2026-11: 23.5 cents from July 1
        r = s.run({"filing_status": "single", "adjusted_gross_income": 10000, "medical_expense": 1000, "medical_miles": 1000, "medical_miles_after_june_30": 1000}, 2026)
        self.assertEqual(r["values"]["medical_expenses"], 1000 + 205 + 235)

class Years(unittest.TestCase):
    def test_unknown_year(self):
        with self.assertRaises(ValueError):
            s.run({"filing_status": "single", "adjusted_gross_income": 1}, 2024)

class TForm8283(unittest.TestCase):
    def test_noncash_over_500_uses_form_8283(self):
        f = {"filing_status": "single", "adjusted_gross_income": 80000, "charitable_noncash": 2900}
        self.assertIn("noncash_over_500", [x["gap_id"] for x in s.run(f, 2025)["open_items"]])
        r = s.run({**f, "form_8283_completed": True}, 2025)
        self.assertEqual((r["lines"]["12"], r["open_items"]), (2900, []))

class TPub936(unittest.TestCase):
    """Pub. 936 (2025): Table 1 (qualified loan limit and deductible home mortgage interest) and the average balance method."""
    def test_average_balance_from_interest(self):
        # Pub. 936 example: 2,500 of interest at 9% -> average balance 27,778
        self.assertEqual(s.average_balance_from_interest(2500, "0.09"), 27778)
    def test_table_1_post_2017_over_limit(self):
        # worked by hand from the Table 1 lines: one 2020 loan averaging 900,000, 54,000 of interest, joint.
        # Line 6 = 0 (no older debt); 7 900,000; 8 750,000; 9 750,000; 10 900,000; 11 750,000; 12 900,000; 14 0.833; 15 44,982; 16 9,018
        L = s.table_1(0, 0, 900000, 54000, "mfj", C25)
        self.assertEqual((L[6], L[9], L[10], L[11], L[12], L[14], L[15], L[16]), (0, 750000, 900000, 750000, 900000, "0.833", 44982, 9018))
    def test_table_1_mixed_older_and_newer_debt(self):
        # 2015 loan averaging 600,000 and a 2021 loan averaging 400,000: line 6 600,000 (under 750,000, so on to line 7);
        # 9 = larger of 600,000 and 750,000 = 750,000; 10 = 1,000,000; 11 = 750,000; 14 = 0.750; 60,000 interest -> 45,000
        L = s.table_1(0, 600000, 400000, 60000, "mfj", C25)
        self.assertEqual((L[6], L[11], L[12], L[14], L[15]), (600000, 750000, 1000000, "0.750", 45000))
    def test_table_1_older_debt_keeps_1_million_limit(self):
        # a 2016 loan averaging 950,000 alone: line 6 = 950,000 >= 750,000, so it is the limit; all interest deductible
        L = s.table_1(0, 950000, 0, 47500, "mfj", C25)
        self.assertEqual((L[6], L[11], L["deductible"]), (950000, 950000, 47500))
        self.assertEqual(s.table_1(0, 600000, 0, 30000, "mfs", C25)[14], "0.833")   # separate: 500,000 / 600,000
    def test_run_applies_table_1(self):
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 400000, "state_income_or_sales_tax": 20000, "real_estate_tax": 10000,
                   "mortgage_interest_1098": 54000, "mortgage_avg_after_2017_12_15": 900000}, 2025)
        self.assertEqual((r["values"]["mortgage_total"], r["worksheets"]["pub_936_table_1"][15], r["ready"]), (44982, 44982, True))
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 400000, "mortgage_interest_1098": 54000, "mortgage_average_balance": 900000}, 2025)
        self.assertFalse(r["ready"])

class TPub526Limits(unittest.TestCase):
    """Pub. 526 (2025): the AGI limits (Worksheet 2) and carryovers, with the publication's own examples."""
    def go(self, **k): return s.run({"filing_status": "single", **k}, 2025)
    def test_land_and_private_foundation(self):
        # AGI 50,000: 2,000 cash to the church, land worth 28,000 (basis 22,000), 5,000 cash to a private nonoperating foundation.
        # Cash in full; land limited to 15,000 (30%), 13,000 carried; foundation gift none (2,000 + 28,000 > 25,000). Total 17,000.
        r = self.go(adjusted_gross_income=50000, charitable_cash=2000, charitable_capital_gain_50=28000, charitable_cash_other_orgs=5000)
        self.assertEqual((r["lines"]["14"], r["lines"]["11"], r["lines"]["12"]), (17000, 2000, 15000))
        self.assertEqual(sorted((x["category"], x["amount"]) for x in r["worksheets"]["charity_carryover_to_next_year"]), [("cg30", 13000), ("other30", 5000)])
        self.assertTrue(r["ready"])
    def test_land_with_50_percent_election(self):
        # electing the 50% limit reduces the land to its 22,000 basis: 2,000 + 22,000 = 24,000, 1,000 of the foundation gift; 25,000; 4,000 carried
        r = self.go(adjusted_gross_income=50000, charitable_cash=2000, charitable_capital_gain_50=28000, charitable_capital_gain_50_basis=22000,
                     charity_elect_50_percent_limit=True, charitable_cash_other_orgs=5000)
        self.assertEqual((r["lines"]["14"], r["worksheets"]["charity_carryover_to_next_year"]), (25000, [{"category": "other30", "year": 2025, "amount": 4000}]))
    def test_separate_30_percent_limits(self):
        # AGI 50,000: 15,000 of capital gain property to a 50% organization and 10,000 cash to a second-category organization: both, 25,000
        r = self.go(adjusted_gross_income=50000, charitable_capital_gain_50=15000, charitable_cash_other_orgs=10000)
        self.assertEqual((r["lines"]["14"], r["worksheets"]["pub_526_worksheet_2"]["24"], r["worksheets"]["pub_526_worksheet_2"]["30"]), (25000, 10000, 15000))
    def test_example_2_with_capital_gain_carryover(self):
        # AGI 24,000: 6,000 cash (60%); 3,000 subject to 30% -> 1,000; 5,000 capital gain carryover -> 5,000. Total 12,000; 2,000 carried
        r = self.go(adjusted_gross_income=24000, charitable_cash=6000, charitable_cash_other_orgs=3000,
                     charity_carryovers=[{"category": "cg30", "year": 2024, "amount": 5000}])
        self.assertEqual((r["lines"]["11"], r["lines"]["13"], r["lines"]["14"]), (7000, 5000, 12000))
        self.assertEqual(r["worksheets"]["charity_carryover_to_next_year"], [{"category": "other30", "year": 2025, "amount": 2000}])
    def test_example_1_cash_carryover(self):
        # AGI 20,000: last year's 1,000 carryover and this year's 9,500 cash to 50% organizations: 10,500 < 12,000, all deducted
        r = self.go(adjusted_gross_income=20000, charitable_cash=9500, charity_carryovers=[{"category": "cash60", "year": 2024, "amount": 1000}])
        self.assertEqual((r["lines"]["11"], r["lines"]["13"], r["lines"]["14"]), (9500, 1000, 10500))
    def test_current_year_first_then_oldest_carryover_and_5_years(self):
        # AGI 10,000: 60% = 6,000. Cash 5,000 this year, carryovers 2020 (last year it can be used) 800 and 2023 700: 5,000 + 800 + 200
        r = self.go(adjusted_gross_income=10000, charitable_cash=5000, charity_carryovers=[{"category": "cash60", "year": 2023, "amount": 700},
                     {"category": "cash60", "year": 2020, "amount": 800}, {"category": "cash60", "year": 2019, "amount": 999}])
        self.assertEqual((r["lines"]["13"], r["lines"]["14"], r["worksheets"]["charity_carryover_to_next_year"]), (1000, 6000, [{"category": "cash60", "year": 2023, "amount": 500}]))

class TPub936Points(unittest.TestCase):
    """Pub. 936 (2025), Points and Mixed-use mortgages: the publication's own figures."""
    def test_spread_over_loan(self):
        # 4,800 of points, 20-year loan: 3 payments in 2025 -> 60; 12 payments in 2026 -> 240
        self.assertEqual(s.points_this_year({"amount": 4800, "purpose": "second_home", "loan_months": 240, "payments_this_year": 3}), (60, 4740))
        self.assertEqual(s.points_this_year({"amount": 4800, "purpose": "second_home", "first_year": False, "prior_deducted": 60, "loan_months": 240, "payments_this_year": 12})[0], 240)
    def test_refinance_examples(self):
        # Example 1: 2,000 of prepaid-interest points on a 15-year refinance, 6 payments: 67 (the 1,000 service charge isn't points)
        self.assertEqual(s.points_this_year({"amount": 2000, "purpose": "refinance", "meets_tests": True, "loan_months": 180, "payments_this_year": 6})[0], 67)
        # Example 2: 25% of the proceeds improved the main home: 500 now + 1,500 / 180 x 6 = 50 -> 550
        self.assertEqual(s.points_this_year({"amount": 2000, "purpose": "refinance", "meets_tests": True, "improve_share": "0.25", "loan_months": 180, "payments_this_year": 6})[0], 550)
    def test_paid_off_early(self):
        # 3,000 over 15 years, 2,200 deducted through 2024, mortgage prepaid in 2025: 800
        self.assertEqual(s.points_this_year({"amount": 3000, "purpose": "refinance", "first_year": False, "prior_deducted": 2200, "paid_off_this_year": True, "loan_months": 180})[0], 800)
    def test_funds_provided_and_seller_points(self):
        # 1,000 of points, 750 down payment: 750 now, 250 spread; plus 1,000 the seller paid: 1,750 now, 250 spread
        self.assertEqual(s.points_this_year({"amount": 1000, "meets_tests": True, "funds_provided": 750, "loan_months": 360, "payments_this_year": 0}), (750, 250))
        self.assertEqual(s.points_this_year({"amount": 1000, "seller_paid": 1000, "meets_tests": True, "funds_provided": 750, "loan_months": 360, "payments_this_year": 0}), (1750, 250))
    def test_mixed_use_average(self):
        # Example 1: 200,000 second mortgage from March, 180,000 improvements and 20,000 car; 10,000 of principal all to the car part: 150,000
        a = s.mixed_use_average(3, {"acquisition": 180000, "home_equity": 20000}, [0, 0] + [1000] * 10)
        self.assertEqual((a["acquisition"], a["home_equity"]), (150000, 12083))      # car part 19,000 down to 10,000: 145,000 / 12
        # Example 2 (2026): home equity 10,000 paid off January-October, then 1,000 a month off the acquisition part: 179,750
        self.assertEqual(s.mixed_use_average(1, {"acquisition": 180000, "home_equity": 10000}, [1000] * 12)["acquisition"], 179750)
    def test_line_16_business_allocation(self):
        # line 13 30,000; line 12 200,000; line 16 15,000; business got 110,000: allocable 16,500, deductible on Schedule C 15,000
        self.assertEqual(s.allocate_line_16(30000, 200000, 15000, {"business": 110000}), {"business": 15000, "personal": 0})
    def test_run_points_on_limited_loan_and_other_use(self):
        # 2020 loan averaging 900,000 (54,000 interest) and 2,000 of points on the 1098: line 14 0.833 -> 1,666 of the points
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 400000, "mortgage_interest_1098": 54000, "mortgage_avg_after_2017_12_15": 900000,
                   "points": [{"amount": 2000, "purpose": "buy_main_home", "meets_tests": True, "on_1098": True}]}, 2025)
        self.assertEqual(r["lines"]["8a"], 44982 + 1666)
        # home equity loan averaging 100,000 used in a business, on top of a 600,000 purchase loan; 42,000 interest:
        # line 11 600,000 / line 12 700,000 = 0.857 -> 35,994; line 16 6,006; the business can take up to 42,000 x 100,000 / 700,000 = 6,000
        r = s.run({"filing_status": "mfj", "adjusted_gross_income": 400000, "mortgage_interest_1098": 42000, "mortgage_avg_after_2017_12_15": 600000,
                   "mortgage_not_all_for_home": True, "mortgage_avg_other_use": 100000, "mortgage_proceeds_use": {"business": 100000}}, 2025)
        self.assertEqual((r["lines"]["8a"], r["worksheets"]["table_1_line_16"], r["gives_lines"]["schedule_c.home_loan_interest_for_business"]), (35994, {"business": 6000, "personal": 6}, 6000))

if __name__ == "__main__":
    unittest.main()
