"""End-to-end checks for the Schedule SE optional methods, Schedule J with elected capital gain, the Foreign Earned Income Tax
Worksheet with the Schedule D Tax Worksheet (regular tax and AMT), and Form 8582-CR passive credits (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch13(unittest.TestCase):
    def test_farm_optional_method(self):
        # 9,000 gross farm income with a 2,000 loss: line 15 6,000, SE tax 918; AGI 10,000 - 2,000 - 459 = 7,541;
        # earned income 10,000 + 6,000 - 459 = 15,541: EIC 4,328 (one child, plateau), ACTC 1,700
        r = pipeline.run(load("hoh-farmer-loss-farm-optional-method"))
        v = r["values"]
        self.assertEqual((v["agi"], v["earned_income_credit"], v["additional_child_credit"], v["other_taxes"]), (7541, 4328, 1700, 918))

    def test_nonfarm_optional_method(self):
        # gross receipts 6,000, profit 1,500 (25%): line 17 4,000, SE tax 612; AGI 21,500 - 306 = 21,194
        r = pipeline.run(load("single-consultant-nonfarm-optional-method"))
        self.assertEqual((r["values"]["agi"], r["values"]["other_taxes"], r["values"]["tax"]), (21194, 612, 523))

    def test_schedule_j_with_capital_gain(self):
        # line 4 on 28,922 with the gain taken out: 3,233; 2022 Schedule D Tax Worksheet on 50,000 with 16,667 of gain (10,000 section 1250):
        # 1,000 at 15% + 5,150 on 43,333 = 6,150; 2023 6,281; 2024 6,686; less 3,788 = 18,562
        r = pipeline.run(load("single-farmer-schj-capital-gain"))
        J = r["schedule_j"]
        self.assertEqual((J["2b"], J["2c"], J["3"], J["4"], J["8"], J["12"], J["16"], J["23"]), (50000, 30000, 28922, 3233, 6150, 6281, 6686, 18562))
        self.assertTrue(r["schedule_j_used"])

    def test_feitw_with_schedule_d_tax_worksheet(self):
        # line 3 214,250; capital gain excess 5,750; second worksheet: 50,000 at 15% (7,500) + tax on 164,250 (32,267) = 39,767; less 24,047 = 15,720
        r = pipeline.run(load("single-expat-building-sale-feitw-sdtw"))
        W = r["foreign_earned_income_tax_worksheet"]
        self.assertEqual((W["3"], W["capital_gain_excess"], W["4"], W["5"], r["values"]["tax"]), (214250, 5750, 39767, 24047, 15720))
        A = r["values"]["form_6251"]["feitw"]   # AMT: line 6 11,900, AMT capital gain excess 78,100, line 7 1,785 (no AMT)
        self.assertEqual((A["1"], A["amt_capital_gain_excess"], A["6"], r["values"]["form_6251"]["11"]), (11900, 78100, 1785, 0))

    def test_lihtc_8582cr(self):
        # 7,500 of post-1989 low-income housing credit: line 35 = tax(119,250) - tax(94,250) = 21,467 - 15,655 = 5,812 allowed (specified, line 33)
        r = pipeline.run(load("single-lihtc-k1-8582cr"))
        self.assertEqual((r["form_8582_cr"]["lines"]["37"], r["form_3800"]["33"], r["form_3800"]["38"], r["values"]["tax_after_credits"]), (5812, 5812, 5812, 15655))
        self.assertEqual(r["form_8582_cr"]["unallowed_to_2026"][0]["amount"], 1688)

    def test_passive_wind_credit_against_rental_income(self):
        # 30,000 passive credit; net passive income 20,000: line 6 = tax(138,500) - tax(118,500) = 20,298 - 15,898 = 4,400 allowed
        r = pipeline.run(load("mfj-passive-wind-credit-rental-income-8582cr"))
        self.assertEqual((r["form_8582_cr"]["lines"]["6"], r["form_3800"]["38"], r["values"]["tax_after_credits"]), (4400, 4400, 15898))


if __name__ == "__main__":
    unittest.main()
