"""End-to-end checks for Forms 4835 and 8835, Form 3800 carryovers and specified credits, Schedule J, and the Form 6251 and
Form 1040 Foreign Earned Income Tax Worksheets with qualified dividends (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch12(unittest.TestCase):
    def test_4835_income(self):
        # line 7 46,500 less 12,500 = 34,000 on Schedule E line 40; AGI 60,000 + 34,000
        r = pipeline.run(load("single-crop-share-landlord-4835"))
        self.assertEqual((r["form_4835"][0]["32"], r["schedule_e"]["lines"]["40"], r["schedule_e"]["lines"]["42"], r["values"]["agi"]), (34000, 34000, 46500, 94000))

    def test_4835_loss_special_allowance(self):
        # 7,500 loss with active participation and MAGI 90,000: fully allowed (Form 8582 Part II), AGI 82,500
        r = pipeline.run(load("mfj-crop-share-loss-4835-active"))
        self.assertEqual((r["form_4835"][0]["34"], r["schedule_e"]["lines"]["40"], r["values"]["agi"]), ("a", -7500, 82500))

    def test_schedule_j(self):
        # elected 90,000: line 3 8,922 (tax 893); base years +30,000: 4,595 (2022), 4,820 (2023), 5,168 (2024); less 3,788 = 11,688
        r = pipeline.run(load("single-farmer-income-averaging-schj"))
        J = r["schedule_j"]
        self.assertEqual((J["3"], J["4"], J["8"], J["12"], J["16"], J["22"], J["23"]), (8922, 893, 4595, 4820, 5168, 3788, 11688))
        self.assertTrue(r["schedule_j_used"])
        self.assertEqual((r["values"]["tax"], r["values"]["form_6251"]["10"]), (11688, 16678))   # Form 6251 line 10 without Schedule J

    def test_8835_specified_credit(self):
        # 1,500,000 kWh x $0.006 x 5 = 45,000 on Form 3800 line 4e; line 27 = 27,208 - 552 (25% over $25,000); 18,344 carried forward
        r = pipeline.run(load("single-small-wind-8835-3800"))
        L = r["form_3800"]
        self.assertEqual((r["form_8835"][0]["13"], L["13"], L["14"], L["27"], L["37"], L["38"], r["values"]["tax_after_credits"]), (45000, 552, 18414, 26656, 26656, 26656, 552))
        self.assertEqual(r["form_3800_carryforward"], [{"line": "4e", "year": 2025, "amount": 18344}])

    def test_3800_carryforward(self):
        r = pipeline.run(load("single-ev-credit-carryforward-3800"))
        self.assertEqual((r["form_3800"]["4"], r["form_3800"]["17"], r["values"]["schedule_3_credits"], r["values"]["tax_after_credits"]), (2500, 2500, 2500, 10955))

    def test_feitw_with_qualified_dividends(self):
        # line 3 164,250: 144,250 ordinary (27,467) + 20,000 at 15% (3,000) = 30,467; less 24,047 on 130,000 = 6,420
        r = pipeline.run(load("single-expat-dividends-feitw-amt"))
        W = r["foreign_earned_income_tax_worksheet"]
        self.assertEqual((W["3"], W["qdcg_line5"], W["4"], W["5"], r["values"]["tax"]), (164250, 144250, 30467, 24047, 6420))


if __name__ == "__main__":
    unittest.main()
