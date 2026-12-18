import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_pa_40 import case
import fill_pa
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_pa.check_forms(2025), [])

    def test_pittsburgh(self):
        f, r = case("pittsburgh_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_pa.fill(r, f, 2025, d)
            names = [os.path.basename(p) for p in o["files"]]
            self.assertEqual(names, ["return-pa-pa40.pdf", "return-pa-pa40a.pdf", "return-pa-pa40b.pdf", "return-pa-pa40d-1.pdf", "return-pa-pa40d-2.pdf", "return-pa-pa40o.pdf"])
            v = vals(o["files"][0])
            for k, want in (("1a. Gross Compensation", "136,000.00"), ("9. Total PA Taxable Income", "146,200.00"), ("10.  Other Deductions", "25,200.00"),
                            ("12. PA Tax Liability. Multiply Line 11 by 3.07%", "3,715.00"), ("25. USE TAX", "52.00"), ("30. Refund", "408.00"),
                            ("Code", "C"), ("Enter SSN shown first without dashes or spaces", "123456789")):
                self.assertEqual(v[k], want, k)
            self.assertEqual((v["Residency Status"], v["Filing Status"]), ("/1", "/2"))
            dv = vals(o["files"][4])
            row = fill_pa.maps(2025)["forms"]["pa40d"]["rows"][0]
            self.assertEqual((dv[row["d"]], dv[row["e"]], dv[row["f"]]), ("2,000.00", "5,000.00", "3,000.00"))      # the spouse's loss, oval filled

    def test_credit_schedules(self):
        for name, want in (("reading_single_parent.json", ["return-pa-pa40.pdf", "return-pa-pa40sp.pdf", "return-pa-pa40dc.pdf"]),
                           ("philly_landlord.json", ["return-pa-pa40.pdf", "return-pa-pa40e.pdf", "return-pa-pa40t.pdf"]),
                           ("bucks_ny_commuter.json", ["return-pa-pa40.pdf", "return-pa-pa40gl.pdf"])):
            f, r = case(name)
            with tempfile.TemporaryDirectory() as d:
                o = fill_pa.fill(r, f, 2025, d)
                self.assertEqual([os.path.basename(p) for p in o["files"]], want, name)


if __name__ == "__main__":
    unittest.main()
