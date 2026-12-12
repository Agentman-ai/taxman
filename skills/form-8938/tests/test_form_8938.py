import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import form_8938 as m

UK = [  # amounts in pounds; 2025 Treasury rate 0.743 pounds per dollar
    {"kind": "deposit", "owner": "joint", "institution": "High Street Bank", "country": "United Kingdom", "currency": "GBP",
     "max_value": 150000, "year_end_value": 120000, "income": {"interest": 2500}},
    {"kind": "custodial", "owner": "spouse", "institution": "Broker Ltd", "country": "United Kingdom", "currency": "GBP",
     "max_value": 300000, "year_end_value": 280000, "income": {"dividends": 6000}},
    {"kind": "other", "owner": "taxpayer", "description": "Personal pension", "institution": "Pension Co", "currency": "GBP",
     "max_value": 200000, "year_end_value": 200000, "financial_account": True, "pension": True},
]


class T(unittest.TestCase):
    def test_expat_couple_abroad(self):
        r = m.run({"filing_status": "mfj", "lives_abroad": True, "foreign_accounts": UK}, 2025)
        # 150,000/0.743 = 201,884.25 -> 201,884; 300,000/0.743 = 403,768.51 -> 403,769; 200,000/0.743 = 269,179.00 -> 269,179
        # year end: 161,507 + 376,851 + 269,179 = 807,537 > 400,000 (MFJ abroad)
        self.assertTrue(r["required"])
        self.assertEqual((r["threshold"]["year_end"], r["threshold"]["year_end_total"]), (400000, 807537))
        L = r["lines"]
        self.assertEqual((L["5"], L["6"], L["7"], L["8"], L["10"], L["11"]), (1, 201884, 1, 403769, 1, 269179))
        self.assertEqual(r["part_iii"]["13a"], {"amount": 2500, "form_line": "Form 1040, line 2b", "schedule_line": "Schedule B, line 1"})
        self.assertEqual(r["part_iii"]["13b"]["amount"], 6000)
        self.assertEqual(r["part_vi"][0]["32"], "32e")
        self.assertEqual(r["part_vi"][0]["32e"], 269179)
        self.assertEqual((r["part_v"][0]["22c"], r["part_v"][0]["25a"], r["part_v"][0]["25b"]), (True, "United Kingdom-Pound", "0.743"))
        self.assertEqual(r["additional_statements"], 1)   # two Part V accounts on two copies of page 2

    def test_below_threshold_in_us(self):
        # 40,000/0.851 = 47,003.53 -> 47,004 at most; 30,000/0.851 = 35,252.64 -> 35,253 at year end: under 75,000 and 50,000
        r = m.run({"filing_status": "single", "foreign_accounts": [
            {"kind": "deposit", "owner": "taxpayer", "currency": "EUR", "max_value": 40000, "year_end_value": 30000}]}, 2025)
        self.assertFalse(r["required"])
        self.assertEqual((r["threshold"]["any_time_total"], r["threshold"]["year_end_total"]), (47004, 35253))

    def test_mfs_counts_half_of_joint(self):
        acct = [{"kind": "deposit", "owner": "joint", "max_value": 120000, "year_end_value": 90000}]
        self.assertFalse(m.run({"filing_status": "mfs", "foreign_accounts": acct}, 2025)["required"])   # 60,000 / 45,000
        r = m.run({"filing_status": "mfs", "spouse_specified_individual": False, "foreign_accounts": acct}, 2025)
        self.assertTrue(r["required"])   # spouse not a specified individual: the whole value counts
        self.assertEqual(r["lines"]["6"], 120000)   # the form reports the account's full maximum value

    def test_highest_single_day(self):
        two = [{"kind": "deposit", "owner": "taxpayer", "max_value": 40000, "year_end_value": 20000} for _ in range(2)]
        r = m.run({"filing_status": "single", "foreign_accounts": two}, 2025)
        self.assertTrue(r["required"])   # 80,000 of highest values > 75,000
        self.assertTrue(any(g["gap_id"] == "form_8938_any_day" for g in r["open_items"]))
        self.assertFalse(m.run({"filing_status": "single", "highest_total_on_any_day": 70000, "foreign_accounts": two}, 2025)["required"])

    def test_excepted_asset_counts_but_is_not_listed(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [
            {"kind": "deposit", "max_value": 60000, "year_end_value": 60000},
            {"kind": "other", "description": "Foreign fund", "max_value": 30000, "year_end_value": 30000, "excepted_on": "8621"}]}, 2025)
        self.assertTrue(r["required"])
        self.assertEqual((r["lines"]["10"], r["lines"]["18"], len(r["part_vi"])), (0, 1, 0))

    def test_us_payer_and_signature_only_are_left_out(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [
            {"kind": "deposit", "max_value": 500000, "us_payer": True},
            {"kind": "deposit", "max_value": 500000, "signature_only": True},
            {"kind": "deposit", "max_value": 500000, "in_us": True}]}, 2025)
        self.assertFalse(r["required"])

    def test_unknown_currency_asks(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "deposit", "currency": "Atlantis-Shell", "max_value": 1}]}, 2025)
        self.assertTrue(any("exchange rate" in g["question"] for g in r["open_items"]))

    def test_2026_draft_rates(self):
        r = m.run({"filing_status": "mfj", "lives_abroad": True, "foreign_accounts": UK}, 2026)
        self.assertEqual(r["rules_status"], "draft")
        self.assertTrue(r["required"])
        self.assertTrue(any("2026-09-30" in n for n in r["notes"]))


if __name__ == "__main__":
    unittest.main()
