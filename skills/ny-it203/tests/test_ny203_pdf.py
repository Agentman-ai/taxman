import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_ny_it203 import case
import fill_ny203
from pypdf import PdfReader


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_ny203.check_forms(2025), [])

    def test_fill_and_read_back(self):
        f, r = case("hoboken_commuter.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_ny203.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-ny-it203.pdf", "return-ny-it203b.pdf", "return-ny-it2-1.pdf"])
            v = {k: (x.get("/V") or "") for k, x in PdfReader(o["files"][0]).get_fields().items()}
            for fld, want in (("federal 1 dollars", "190,000"), ("nys 1 dollars", "124,371"), ("nys 31 dollars", "124,371"), ("percent", "0.6495"),
                              ("44 dollars", "10,143"), ("46 dollars", "6,588"), ("62 dollars", "7,200"), ("68 dollars", "612"),
                              ("first and middle I.0", "Mia"), ("Your SSN", "123456789")):
                self.assertEqual(v[fld], want, fld)
            b = {k: (x.get("/V") or "") for k, x in PdfReader(o["files"][1]).get_fields().items()}
            self.assertEqual((b["lA"], b["1n2A"], b["p dollarsA"]), ("221", "0.9567", "124,371"))
            self.assertEqual(len(PdfReader(o["packet"]).pages), 4 + 1 + 1)

    def test_part_year_credit_forms(self):
        f, r = case("partyear_hoh.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_ny203.fill(r, f, 2025, d)
            names = [os.path.basename(p) for p in o["files"]]
            self.assertIn("return-ny-it215.pdf", names); self.assertIn("return-ny-it216.pdf", names)
            e = {k: (x.get("/V") or "") for k, x in PdfReader(o["files"][names.index("return-ny-it215.pdf")]).get_fields().items()}
            self.assertEqual((e["25 first number15"], e["26 dollars15"]), ("0.5357", "551"))


if __name__ == "__main__":
    unittest.main()
