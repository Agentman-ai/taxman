import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import foreign_currency as m


class T(unittest.TestCase):
    def test_uk_tax_year_to_calendar_2025(self):
        # 2024-25 P60: pay 60,000, tax 12,000. YTD on the Dec 2024 payslip (tax year 2024-25): 45,000 and 9,000.
        # YTD on the Dec 2025 payslip (tax year 2025-26): 48,000 and 9,600.
        # Calendar 2025 = (60,000 - 45,000) + 48,000 = 63,000 pay; (12,000 - 9,000) + 9,600 = 12,600 tax.
        r = m.run({"fiscal_pay": {"currency": "GBP", "fields": ["pay", "tax"], "foreign_tax_fields": ["tax"], "foreign_tax_basis": "accrual",
                                  "prior_fiscal_year_total": {"pay": 60000, "tax": 12000},
                                  "prior_year_ytd_at_december": {"pay": 45000, "tax": 9000},
                                  "ytd_at_december": {"pay": 48000, "tax": 9600}}}, 2025)
        c = r["calendar_year_pay"]
        self.assertEqual((c["pay"]["calendar_year"], c["tax"]["calendar_year"]), ("63000.00", "12600.00"))
        # IRS 2025 yearly average 0.759 pounds per dollar: 63,000 / 0.759 = 83,003.95; 12,600 / 0.759 = 16,600.79
        self.assertEqual((c["pay"]["usd"], c["tax"]["usd"]), (83003.95, 16600.79))
        self.assertEqual(c["pay"]["rate_source"], "IRS yearly average 2025")

    def test_cash_basis_foreign_tax_needs_payment_date_rates(self):
        r = m.run({"fiscal_pay": {"currency": "GBP", "fields": ["pay", "tax"], "foreign_tax_fields": ["tax"],
                                  "ytd_at_december": {"pay": 48000, "tax": 9600}}}, 2025)
        self.assertIsNone(r["calendar_year_pay"]["tax"]["usd"])
        self.assertEqual(r["calendar_year_pay"]["pay"]["usd"], 63241.11)   # 48,000 / 0.759
        self.assertTrue(any("each payday" in g["question"] for g in r["open_items"]))
        r = m.run({"amounts": [{"label": "UK tax", "kind": "foreign_tax", "amount": 759, "currency": "GBP"}]}, 2025)
        self.assertEqual(r["amounts"], [])

    def test_started_midyear_and_bad_ytd(self):
        r = m.run({"fiscal_pay": {"fields": ["pay"], "ytd_at_december": {"pay": 20000}}}, 2025)
        self.assertEqual(r["calendar_year_pay"]["pay"]["calendar_year"], "20000.00")
        r = m.run({"fiscal_pay": {"fields": ["pay"], "prior_fiscal_year_total": {"pay": 100}, "prior_year_ytd_at_december": {"pay": 200}}}, 2025)
        self.assertTrue(r["open_items"])

    def test_amounts(self):
        r = m.run({"amounts": [{"label": "UK bank interest", "amount": 1518, "currency": "GBP"},
                               {"label": "interest at a stated rate", "amount": 1000, "currency": "EUR", "rate": "0.9"},
                               {"label": "odd currency", "amount": 5, "currency": "XYZ"}]}, 2025)
        self.assertEqual([a["usd_whole"] for a in r["amounts"]], [2000, 1111])   # 1,518 / 0.759 = 2,000; 1,000 / 0.9 = 1,111.11
        self.assertTrue(any("XYZ" in g["question"] or "odd" in g["question"] for g in r["open_items"]))

    def test_lots_each_side_at_its_own_rate(self):
        # bought 10,000 GBP at 0.80/$ = 12,500; sold 11,000 GBP at 0.75/$ = 14,666.67: dollar gain 2,166.67, pound gain 1,000
        r = m.run({"lots": [{"description": "100 sh UK fund", "date_acquired": "2021-03-01", "cost": 10000, "rate_acquired": 0.80,
                             "date_sold": "2025-06-30", "proceeds": 11000, "rate_sold": 0.75}]}, 2025)
        s = r["sales"][0]
        self.assertEqual((s["basis"], s["proceeds"], s["gain_in_dollars"], s["gain_in_currency"]), (12500.0, 14666.67, 2166.67, 1000.0))
        self.assertEqual((s["basis_reported"], s["reported_on"]), (False, "none"))

    def test_lot_missing_rate_asks(self):
        r = m.run({"lots": [{"description": "x", "date_acquired": "2021-03-01", "cost": 1, "date_sold": "2025-01-01", "proceeds": 1, "rate_sold": 1}]}, 2025)
        self.assertIn("rate_acquired", r["open_items"][0]["question"])

    def test_2026_needs_a_rate(self):
        r = m.run({"amounts": [{"label": "pay", "amount": 100, "currency": "GBP"}]}, 2026)
        self.assertEqual(r["amounts"], [])
        self.assertTrue(r["open_items"])
        r = m.run({"amounts": [{"label": "pay", "amount": 100, "currency": "GBP", "rate": "0.8"}]}, 2026)
        self.assertEqual(r["amounts"][0]["usd"], 125.0)


if __name__ == "__main__":
    unittest.main()
