import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "calc"))
import fincen_114 as m
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "form-8938", "tests"))
from test_form_8938 import UK


class T(unittest.TestCase):
    def test_expat_couple_each_files(self):
        r = m.run({"filing_status": "mfj", "foreign_accounts": UK}, 2025)
        tp, sp = r["by_person"]["taxpayer"], r["by_person"]["spouse"]
        # rounded up: 201,884.25 -> 201,885 (joint, both); 269,179.004 -> 269,180 (pension); 403,768.51 -> 403,769
        self.assertEqual((tp["aggregate_of_highest_values"], sp["aggregate_of_highest_values"]), (471065, 605654))
        self.assertTrue(tp["required"] and sp["required"])
        self.assertEqual((r["due"], r["automatic_extension"]), ("2026-04-15", "2026-10-15"))
        self.assertEqual(r["schedule_b"], {"7a_required": True, "7b_countries": ["United Kingdom"]})
        self.assertTrue(any("pension" in n for n in r["notes"]))

    def test_10000_is_not_over(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "deposit", "max_value": 10000}]}, 2025)
        self.assertFalse(r["required"])
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "deposit", "max_value": 6000}, {"kind": "deposit", "max_value": 4001}]}, 2025)
        self.assertTrue(r["required"])   # 10,001 together

    def test_signature_authority_counts_for_the_signer(self):
        r = m.run({"filing_status": "mfj", "foreign_accounts": [{"kind": "deposit", "max_value": 50000, "signature_only": True, "signer": "spouse"}]}, 2025)
        self.assertEqual((r["by_person"]["taxpayer"]["required"], r["by_person"]["spouse"]["required"]), (False, True))

    def test_directly_held_asset_is_not_an_account(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "other", "description": "Shares", "max_value": 90000, "financial_account": False}]}, 2025)
        self.assertFalse(r["required"])
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "other", "description": "Shares", "max_value": 90000}]}, 2025)
        self.assertTrue(r["open_items"])

    def test_all_joint_one_filer_note(self):
        r = m.run({"filing_status": "mfj", "foreign_accounts": [{"kind": "deposit", "owner": "joint", "max_value": 20000}]}, 2025)
        self.assertTrue(any("114a" in n for n in r["notes"]))

    def test_foreign_branch_of_us_bank_counts_but_us_located_does_not(self):
        acct = {"kind": "deposit", "max_value": 20000, "us_payer": True}
        self.assertTrue(m.run({"filing_status": "single", "foreign_accounts": [acct]}, 2025)["required"])
        self.assertFalse(m.run({"filing_status": "single", "foreign_accounts": [{**acct, "in_us": True}]}, 2025)["required"])

    def test_2026(self):
        r = m.run({"filing_status": "single", "foreign_accounts": [{"kind": "deposit", "currency": "GBP", "max_value": 20000}]}, 2026)
        self.assertEqual((r["rules_status"], r["due"], r["rates_record_date"]), ("draft", "2027-04-15", "2026-09-30"))


if __name__ == "__main__":
    unittest.main()
