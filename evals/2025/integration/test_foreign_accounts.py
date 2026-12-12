"""A made-up U.S. couple living in the U.K. with foreign accounts, through the pipeline, the review and the PDF filler:
Form 8938 in the packet with one copy of page 2 per extra account, Schedule B lines 7a and 7b from the FBAR test,
and the FBAR noted (not filed). Values worked by hand in skills/form-8938/tests and skills/fincen-114/tests."""
import datetime, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "form-8938", "tests"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "irs-pdf-output", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
import pipeline
from test_form_8938 import UK

FACTS = {"filing_status": "mfj", "names": {"taxpayer_first": "Alex", "taxpayer_last": "Doe", "spouse_first": "Sam"},
         "taxpayer_date_of_birth": "1980-01-01", "spouse_date_of_birth": "1982-01-01", "digital_assets": False,
         "lives_abroad": True, "main_home_in_us": False,
         "interest": [{"payer": "High Street Bank", "box1_interest": 2500}],
         "dividends": [{"payer": "Broker Ltd", "box1a_ordinary": 6000, "box1b_qualified": 6000}],
         "foreign_accounts": UK}


class ForeignAccounts(unittest.TestCase):
    def test_pipeline_2025(self):
        r = pipeline.run({"tax_year": 2025, "facts": FACTS})
        self.assertEqual(r["form_8938"]["lines"]["6"], 201884)
        self.assertEqual({p: v["required"] for p, v in r["fbar"]["by_person"].items()}, {"taxpayer": True, "spouse": True})
        self.assertIn("form-8938", r["skills_run"]); self.assertIn("fincen-114", r["skills_run"])
        self.assertFalse([x for x in r["refer_out"] if x.get("gap_id") == "fbar"])   # Schedule B's question is answered
        self.assertTrue(any("FBAR (FinCEN Form 114) required for you and your spouse" in n for n in r["notes"]))

    def test_unreported_foreign_interest_is_asked(self):
        r = pipeline.run({"tax_year": 2025, "facts": {**FACTS, "interest": []}})
        self.assertTrue(any(x.get("gap_id") == "foreign_interest_not_reported" for x in r["refer_out"]))

    def test_estimate_2026(self):
        r = pipeline.run({"tax_year": 2026, "facts": FACTS})
        self.assertTrue(r["form_8938"]["required"])
        self.assertEqual(r["fbar"]["due"], "2027-04-15")

    def test_review_notes_the_fbar(self):
        from agentman_taxman.review import review
        r = pipeline.run({"tax_year": 2025, "facts": FACTS})
        rv = review(FACTS, r, today=datetime.date(2026, 12, 12))
        msg = [i["message"] for i in rv["items"] if i["area"] == "FBAR (FinCEN 114)"]
        self.assertTrue(msg and "file it now" in msg[0])
        self.assertTrue(any("bsaefiling" in c for c in rv["checklist"]))

    def test_pdf(self):
        import fill_pdf
        from pypdf import PdfReader
        r = pipeline.run({"tax_year": 2025, "facts": FACTS})
        with tempfile.TemporaryDirectory() as d:
            out = fill_pdf.fill_return(r, FACTS, 2025, d)
            names = [os.path.basename(p if isinstance(p, str) else p[0]) for p in out["files"]]
            self.assertIn("return-form_8938.pdf", names)
            self.assertIn("return-form_8938_page2_copy1.pdf", names)   # the second Part V account
            f = {k.split(".")[-1]: v.get("/V") for k, v in PdfReader(os.path.join(d, "return-form_8938.pdf")).get_fields().items()}
            self.assertEqual((f["f1_1[0]"], f["f1_6[0]"], f["f1_12[0]"], f["f2_2[0]"]), ("25", "1", "201,884", "201,884"))
            b = {k.split(".")[-1]: v.get("/V") for k, v in PdfReader(os.path.join(d, "return-schedule_b.pdf")).get_fields().items()}
            self.assertEqual(b["f1_65[0]"], "United Kingdom")
            for fn in os.listdir(d):   # no empty text field inherits a checkbox value from its page container
                if fn.endswith(".pdf") and "packet" not in fn:
                    rd = PdfReader(os.path.join(d, fn))
                    for pg in rd.pages:
                        for a in pg.get("/Annots") or []:
                            a = a.get_object(); par = a.get("/Parent")
                            if (a.get("/FT") or (par.get_object().get("/FT") if par else None)) == "/Tx" and a.get("/V") is None and par is not None:
                                self.assertFalse(str(par.get_object().get("/V") or "").startswith("/"), fn)


if __name__ == "__main__":
    unittest.main()
