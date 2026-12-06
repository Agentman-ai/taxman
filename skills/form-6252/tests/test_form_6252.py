import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_6252 as m


def run(**k):
    f = {"description": "land", "kind": "capital", "date_acquired": "2015-03-01", "date_sold": "2025-06-01"}
    f.update(k)
    return m.run(f, 2025)


class TPub537(unittest.TestCase):
    """Worked examples in Pub. 537 (2025)."""
    def test_gross_profit_percentage_25(self):
        # contract price 6,000, gross profit 1,500: 25%
        r = run(selling_price=6000, cost_basis=4500, payments_this_year=1000)
        self.assertEqual((r["lines"]["16"], r["lines"]["18"], r["gross_profit_percentage"], r["lines"]["24"]), (1500, 6000, "0.2500", 250))

    def test_buyer_assumes_mortgage(self):
        # basis 19,000, selling expenses 1,000, mortgage 15,000 assumed, 10,000 more (2,000 down): selling price 25,000,
        # gross profit 5,000, contract price 10,000, 50%; half of the 2,000 down payment is gain
        r = run(selling_price=25000, liabilities_assumed=15000, cost_basis=19000, selling_expenses=1000, payments_this_year=2000)
        L = r["lines"]
        self.assertEqual((L["14"], L["16"], L["17"], L["18"], L["19"], L["24"]), (5000, 5000, 0, 10000, "0.5000", 1000))
        self.assertEqual(r["gives_lines"]["schedule_d.long_term_form_6252"], 1000)

    def test_mortgage_more_than_basis(self):
        # selling price 9,000; mortgage 6,000 assumed; basis 4,400 + expenses 600 = 5,000; contract price 4,000; 100%;
        # the 1,000 excess of the mortgage is a payment in the year of sale, all gain
        r = run(selling_price=9000, liabilities_assumed=6000, cost_basis=4400, selling_expenses=600, payments_this_year=0)
        L = r["lines"]
        self.assertEqual((L["16"], L["17"], L["18"], L["19"], L["20"], L["24"]), (4000, 1000, 4000, "1.0000", 1000, 1000))

    def test_related_party_second_disposition(self):
        # 2024 sale to Adrian for 500,000 in five payments of 100,000; basis 250,000 (50%). Adrian resells in 2025 for 500,000:
        # 300,000 treated as received plus the 100,000 payment, x 50% = 200,000. Resold for 400,000 instead: 150,000.
        b = dict(date_acquired="2000-01-01", date_sold="2024-03-01", related_party=True, selling_price=500000, cost_basis=250000,
                 payments_this_year=100000, payments_prior_years=100000, gross_profit_percentage="0.5")
        r = run(**b, related_second_disposition={"amount_realized": 500000})
        self.assertEqual((r["lines"]["24"], r["lines"]["34"], r["lines"]["35"], r["installment_income"]), (50000, 300000, 150000, 200000))
        r = run(**b, related_second_disposition={"amount_realized": 400000})
        self.assertEqual(r["installment_income"], 150000)
        r = run(**b, related_second_disposition={"exception": "29a"})
        self.assertEqual(r["installment_income"], 50000)


class TLines(unittest.TestCase):
    def test_section_1245_recapture_in_year_of_sale(self):
        # equipment: cost 10,000, depreciation 6,000, sold for 12,000 with 2,000 down: recapture 6,000 (Form 4797 line 13)
        # in full this year; gross profit 2,000 / 12,000 = 0.1667; 333 on Form 4797 line 4
        r = run(kind="1231", section="1245", selling_price=12000, cost_basis=10000, depreciation=6000, payments_this_year=2000)
        L = r["lines"]
        self.assertEqual((L["12"], L["14"], L["19"], L["24"]), (6000, 2000, "0.1667", 333))
        self.assertEqual((r["gives_lines"]["form_4797.line_13_recapture"], r["gives_lines"]["form_4797.line_4"]), (6000, 333))

    def test_no_gain_and_refer_outs(self):
        self.assertFalse(run(selling_price=5000, cost_basis=6000)["required"])
        self.assertFalse(run(kind="1231", section="1250", selling_price=500000, cost_basis=300000, depreciation=50000, payments_this_year=1)["ready"])
        self.assertFalse(run(selling_price=9000, cost_basis=1000, price_determinable=False)["ready"])

    def test_later_year_and_short_term(self):
        r = run(date_sold="2023-05-01", selling_price=10000, cost_basis=6000, gross_profit_percentage="0.4", payments_this_year=2000, payments_prior_years=4000)
        self.assertEqual((r["lines"]["20"], r["lines"]["24"]), (0, 800))
        r = run(date_acquired="2025-01-10", selling_price=10000, cost_basis=6000, payments_this_year=2000)
        self.assertEqual(r["gives_lines"]["schedule_d.short_term_form_6252"], 800)


if __name__ == "__main__":
    unittest.main()
