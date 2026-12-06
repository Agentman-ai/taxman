"""End-to-end checks for Form 2210 Schedule AI, Form 7206 with an optional method, Form 6198 for K-1 rental losses, ADS on
Form 4562 line 27, and the Form 6251 line 2c and 2l adjustments (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch14(unittest.TestCase):
    def test_schedule_ai(self):
        # profit 5,000 / 10,000 / 20,000 / 70,000 by period; line 9 9,000 (2024 tax); column (a): line 13 2,270, tax 226, SE 2,827,
        # 22.5% of 3,053 = 686.93; penalty 163 with box C (305 by the regular method)
        r = pipeline.run(load("single-consultant-late-year-income-schedule-ai-2210"))
        z = r["form_2210"]
        self.assertEqual((z["boxes"], z["penalty"], [str(c["27"]) for c in z["lines"]["schedule_ai"]], r["values"]["total_tax"]),
                         (["C"], 163, ["686.93", "1074.37", "1756.13", "5482.57"], 14384))

    def test_form_7206_optional_method(self):
        # Form 7206 line 4 = Schedule SE line 4b 4,000; less 306 deductible SE tax = 3,694 of the 5,000 premiums;
        # AGI 21,500 - 306 - 3,694 = 17,500; taxable income 1,750; tax 176
        r = pipeline.run(load("single-designer-nonfarm-optional-health-insurance-7206"))
        self.assertEqual((r["values"]["agi"], r["values"]["taxable_income"], r["values"]["tax"], r["refer_out"]), (17500, 1750, 176, []))

    def test_k1_rental_loss_at_risk(self):
        # 20,000 rental loss with 8,000 at risk: Form 6198 allows 8,000; Form 8582 then allows 5,000 against the other LP's
        # 5,000 of rental income and carries 3,000 to 2026; AGI stays 90,000
        r = pipeline.run(load("single-lp-rental-loss-at-risk-6198"))
        self.assertEqual((r["values"]["agi"], r["form_8582"]["lines"]["2b"], r["form_8582"]["unallowed_to_2026"], r["refer_out"]),
                         (90000, 8000, {"E2:Example Apartments LP:rental_real_estate": 3000}, []))
        self.assertIn("form-6198", r["skills_run"])

    def test_ads_car(self):
        # 40% business use: 50,000 x 40% = 20,000 x 10% (ADS, half-year) = 2,000; profit 83,000; SE tax 11,728; AGI 77,136
        r = pipeline.run(load("single-sole-proprietor-car-ads-40-percent-4562"))
        self.assertEqual((r["values"]["agi"], r["values"]["other_taxes"], r["refer_out"]), (77136, 11728, []))

    def test_amt_investment_interest_and_depreciation(self):
        # AMT Form 4952 with 6,000 of private activity bond interest as investment income: 11,000 allowed vs 5,000: line 2c -6,000
        r = pipeline.run(load("single-investment-interest-private-activity-bonds-amt-4952"))
        A = r["values"]["form_6251"]
        self.assertEqual((A["2a"], A["2c"], A["2g"], A["4"], A["11"]), (23000, -6000, 6000, 242000, 0))
        # 10-year property placed in service 2016, not special allowance property: regular 6.55% 13,100, AMT 8.74% 17,480: line 2l -4,380
        r = pipeline.run(load("single-farm-equipment-2016-amt-depreciation-2l"))
        self.assertEqual((r["values"]["form_6251"]["2l"], r["values"]["agi"]), (-4380, 99347))


if __name__ == "__main__":
    unittest.main()
