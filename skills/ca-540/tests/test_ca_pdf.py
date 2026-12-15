import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_ca_540 import fed
import ca_540 as m
import fill_ca
from pypdf import PdfReader

FACTS = {"filing_status": "mfj", "taxpayer_date_of_birth": "1985-03-01", "spouse_date_of_birth": "1987-07-01",
         "names": {"taxpayer_first": "Alex", "taxpayer_last": "Rivera", "spouse_first": "Sam"},
         "address": {"street": "1 Main St", "city": "Oakland", "state": "CA", "zip": "94601"},
         "w2s": [{"person": "taxpayer", "employer": "Example Co", "box1": 140000, "box2": 15000, "box3": 140000, "box4": 8680, "box5": 140000, "box6": 2030,
                  "box12": [{"code": "W", "amount": 1000}], "box15_state": "CA", "box16_state_wages": 140000, "box17_state_tax": 8200},
                 {"person": "spouse", "employer": "Other Co", "box1": 60000, "box2": 5000, "box3": 60000, "box4": 3720, "box5": 60000, "box6": 870,
                  "box15_state": "CA", "box16_state_wages": 60000, "box17_state_tax": 2500}],
         "interest": [{"payer": "Bank", "box1_interest": 800, "box3_treasury_interest": 1200}],
         "itemized_facts": {"state_income_or_sales_tax": 10700, "real_estate_tax": 9500, "mortgage_interest_1098": 16000, "charitable_cash": 3000},
         "hsa": {"taxpayer": {"coverage": "family", "months_eligible": 12, "contributions": 6000, "employer_contributions": 1000}},
         "dependents": [{"first_name": "Riley", "last_name": "Rivera", "relationship": "daughter", "date_of_birth": "2019-05-01", "months_lived_with_you": 12}],
         "california": {"county": "Alameda", "use_tax": 25, "full_year_health_coverage": True, "renter": {"paid_rent_half_year": False}}}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_ca.check_forms(2025), [])

    def test_fill_and_read_back(self):
        r = m.run(FACTS, fed(FACTS), 2025)
        # federal AGI 196,000; less Treasury interest 1,200; plus the HSA deduction 6,000 and employer HSA 1,000
        # itemized: 39,200 federal less 10,700 state income tax = 28,500; tax 6,403.94 + 9.3% x 27,852 = 8,994; exemptions 306 + 475
        self.assertEqual((r["lines"]["17"], r["lines"]["18"], r["lines"]["31"], r["lines"]["32"], r["lines"]["64"]), (201800, 28500, 8994, 781, 8213))
        self.assertEqual((r["lines"]["71"], r["lines"]["91"], r["lines"]["115"]), (10700, 25, 2462))
        with tempfile.TemporaryDirectory() as d:
            o = fill_ca.fill(r, FACTS, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-ca-form_540.pdf", "return-ca-schedule_ca.pdf"])
            v = {k: (x.get("/V") or "") for k, x in PdfReader(o["files"][0]).get_fields().items()}
            mp = fill_ca.maps(2025)["forms"]["form_540"]["lines"]
            self.assertEqual((v[mp["13"]], v[mp["17"]], v[mp["19"]], v[mp["64"]], v[mp["115"]], v[mp["91"]]), ("196,000", "201,800", "173,300", "8,213", "2,462", "25"))
            v = {k: (x.get("/V") or "") for k, x in PdfReader(o["files"][1]).get_fields().items()}
            f = fill_ca.maps(2025)["forms"]["schedule_ca"]["fields"]
            self.assertEqual((v[f["B2"]], v[f["C1h"]], v[f["B13"]], v[f["p2A8a"]], v[f["p2B5a"]], v[f["p230"]]), ("1,200", "1,000", "6,000", "16,000", "10,700", "28,500"))
            self.assertTrue(os.path.getsize(o["packet"]) > 10000)


if __name__ == "__main__":
    unittest.main()
