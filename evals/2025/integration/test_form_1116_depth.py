"""Made-up expats through the pipeline and the PDF filler: Form 1116 with Form 2555 on the same return (line 12
reduction, excluded income in line 3d), a Schedule B carryover, and income re-sourced by treaty. Hand-worked:

Single, U.K. wages 160,000 with 40,000 U.K. tax, 2,000 U.S. interest; Form 2555 excludes 130,000 (line 43 = 45).
  line 1a = 160,000 - 130,000 = 30,000; 3d = 160,000; 3e = 162,000; 3f = 0.9877; 3g = 15,750 x 0.9877 = 15,556
  line 7 = 14,444; line 12 = 40,000 x 130,000 / 160,000 = 32,500; with a 1,000 carryover from 2022, line 14 = 8,500
  line 18 = AGI 32,000 - 15,750 = 16,250; 19 = 0.8889; line 20 = 3,900 (stacked tax); 21 = 3,467 = credit
  excess = 7,500 - 3,467 = 4,033 carried forward; the 2022 carryover stays unused (excess year, not the 10th year)."""
import os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "irs-pdf-output", "calc"))
import pipeline

FACTS = {"filing_status": "single", "wages_w2": 160000, "taxpayer_date_of_birth": "1989-04-04",
         "names": {"taxpayer_first": "Alex", "taxpayer_last": "Doe"}, "digital_assets": False,
         "interest": [{"payer": "Example Bank", "box1_interest": 2000}], "dividends": [],
         "form_2555_people": [{"person": "taxpayer", "test": "bona_fide_residence", "tax_home_foreign": True, "bona_fide_full_tax_year": True, "wages": 160000}],
         "medicare_wages": {"taxpayer": 0}, "social_security_wages": {"taxpayer": 0},
         "foreign_wages": [{"country": "UK", "person": "taxpayer", "gross_income": 160000, "foreign_tax": 40000}],
         "foreign_tax_carryovers": {"general": {"by_year": {"2022": 1000}}}}


class Form1116Depth(unittest.TestCase):
    def test_form_2555_and_carryover(self):
        r = pipeline.run({"tax_year": 2025, "facts": FACTS})
        self.assertFalse(r["refer_out"])
        g = r["form_1116"]["forms"]["general"]
        self.assertEqual((g["1a"], g["3d"], g["3e"], g["3g"], g["7"], g["10"], g["12"], g["14"], g["18"], g["20"], g["24"]),
                         (30000, 160000, 162000, 15556, 14444, 1000, 32500, 8500, 16250, 3900, 3467))
        self.assertEqual(r["form_1116"]["carryover_out"], {"general": {"2022": 1000, "2025": 4033}})
        self.assertEqual(r["form_1116"]["part_iv"]["35"], 3467)

    def test_carryover_alone_uses_form_1116(self):
        f = {k: v for k, v in FACTS.items() if k not in ("form_2555_people", "foreign_wages")}
        f["foreign_tax_carryovers"] = {"passive": {"by_year": {"2020": 500}}}
        f["interest"] = [{"payer": "Example Bank", "box1_interest": 2000, "foreign_source_income": 2000, "country": "UK"}]
        r = pipeline.run({"tax_year": 2025, "facts": f})
        self.assertIn("form-1116", r["skills_run"])
        self.assertEqual(r["form_1116"]["forms"]["passive"]["10"], 500)

    def test_treaty_resourced(self):
        f = {**{k: v for k, v in FACTS.items() if k not in ("form_2555_people", "foreign_tax_carryovers")},
             "treaty_resourced_income": [{"country": "UK", "items": [{"country": "UK", "gross_income": 2000, "foreign_tax": 300}]}]}
        r = pipeline.run({"tax_year": 2025, "facts": f})
        x = r["form_1116"]
        self.assertEqual((x["forms"]["treaty_resourced_UK"]["treaty_country"], x["part_iv"]["30"]), ("UK", x["forms"]["treaty_resourced_UK"]["24"]))
        self.assertTrue(any("8833" in n for n in x["notes"]))

    def test_citizen_resident_treaty_credit(self):
        # U.S. citizen living in the U.K., no Form 2555: U.K. wages 160,000 (U.K. tax 40,000), U.S. dividends 6,000
        # (treaty rate 15%) on which the U.K. charged 2,400 before a 900 credit. Worksheet line 21 = smaller of
        # (U.S. tax x 6,000 / AGI) - 900 and 2,400 - 900; it is taken out of the passive limit (line 12) and added on line 32.
        f = {**{k: v for k, v in FACTS.items() if k not in ("form_2555_people", "foreign_tax_carryovers")},
             "dividends": [{"payer": "US Fund", "box1a_ordinary": 6000, "box1b_qualified": 0}],
             "citizen_resident_credit": [{"country": "GB", "category": "passive", "residence_tax_on_us_income": 2400, "residence_credit_for_us_tax": 900,
                                          "items": [{"kind": "dividends", "gross": 6000, "us_tax_at_source": "treaty_rate", "treaty_rate": "0.15"}]}]}
        r = pipeline.run({"tax_year": 2025, "facts": f})
        x = r["form_1116"]; W = x["citizen_resident_worksheets"][0]
        agi, tax = W["10"], W["9"]
        from decimal import Decimal, ROUND_HALF_UP
        exp12 = int((Decimal(tax) / Decimal(agi) * 6000).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        self.assertEqual((W["12"], W["16"], W["21"]), (exp12, 900, min(exp12 - 900, 1500)))
        self.assertEqual(x["forms"]["passive"]["12"], W["21"])
        self.assertEqual(x["part_iv"]["32"], x["part_iv"]["27"] + x["part_iv"]["28"] + W["21"])
        self.assertFalse(r["refer_out"])

    def test_pdf_line_12(self):
        import fill_pdf
        from pypdf import PdfReader
        r = pipeline.run({"tax_year": 2025, "facts": FACTS})
        with tempfile.TemporaryDirectory() as d:
            fill_pdf.fill_return(r, FACTS, 2025, d)
            fn = [n for n in os.listdir(d) if n.startswith("return-form_1116")][0]
            f = {k.split(".")[-1]: v.get("/V") for k, v in PdfReader(os.path.join(d, fn)).get_fields().items()}
            self.assertEqual((f["f1_13[0]"], f["f2_02[0]"], f["f2_04[0]"], f["f2_06[0]"], f["f2_16[0]"]), ("30,000", "1,000", "32,500", "8,500", "3,467"))

    def test_2026_draft(self):
        r = pipeline.run({"tax_year": 2026, "facts": {**FACTS, "foreign_tax_carryovers": {"general": {"by_year": {"2016": 1000}}}}})
        g = r["form_1116"]["forms"]["general"]
        self.assertEqual((g["10"], g["12"] > 0), (1000, True))


if __name__ == "__main__":
    unittest.main()
