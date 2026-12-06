"""End-to-end checks for Forms 2210, 8936, 8615, 8814, 6252 and the Form 8949 adjustment codes (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch10(unittest.TestCase):
    def test_2210_penalty_on_line_38(self):
        # line 4 21,586; 2024 tax 9,000 (line 9); installments 2,250; withholding 750 a quarter; 2,000 paid 9/15/2025;
        # the rest paid with the return on 4/10/2026: penalty 279.18 -> 279, added to the amount owed
        r = pipeline.run(load("single-sole-proprietor-underpaid-2210-penalty"))
        self.assertEqual((r["form_2210"]["penalty"], r["values"]["estimated_tax_penalty"], r["values"]["amount_owed"]), (279, 279, 16865))
        self.assertEqual([str(c["17"]) for c in r["form_2210"]["lines"]["part_iii"]], ["1500.00", "2250.00", "2250.00", "2250.00"])

    def test_8936_credits(self):
        r = pipeline.run(load("single-used-ev-credit-8936"))
        self.assertEqual((r["form_8936"]["18"], r["values"]["total_tax"]), (4000, 1075))
        r = pipeline.run(load("mfj-new-ev-credit-and-kids-8936"))
        self.assertEqual((r["form_8936"]["13"], r["values"]["child_credits"]), (7500, 2646))   # 10,146 - 7,500 left for the CTC

    def test_8615_child(self):
        r = pipeline.run(load("single-child-kiddie-tax-8615"))
        self.assertEqual((r["form_8615"]["11"], r["form_8615"]["17"], r["values"]["tax"]), (1299, 266, 1299))

    def test_8814_parents(self):
        r = pipeline.run(load("mfj-parents-elect-8814-child-dividends"))
        L = r["form_8814"][0]
        self.assertEqual((L["6"], L["9"], L["10"], L["12"], L["15"], r["values"]["agi"]), (4300, 1230, 615, 2455, 135, 124300))

    def test_6252_and_8949_codes(self):
        r = pipeline.run(load("single-land-installment-sale-6252"))
        self.assertEqual((r["form_6252"][0]["19"], r["form_6252"][0]["24"], r["schedule_d_lines"]["11"]), ("0.6000", 30000, 30000))
        r = pipeline.run(load("single-broker-adjustments-8949-codes"))
        self.assertEqual((r["schedule_d_lines"]["7"], r["schedule_d_lines"]["15"], r["values"]["taxable_interest"]), (-2000, 3700, 300))


if __name__ == "__main__":
    unittest.main()
