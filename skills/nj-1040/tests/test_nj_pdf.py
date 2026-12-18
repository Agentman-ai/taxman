import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_nj_1040 import case
import fill_nj
from pypdf import PdfReader


def values(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


def amount(v, boxes):
    return "".join(str(v.get(b) or "") for b in boxes)


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_nj.check_forms(2025), [])

    def test_fill_and_read_back(self):
        f, r = case("hoboken.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_nj.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-nj-nj1040.pdf", "return-nj-njcoj.pdf", "return-nj-njhcc.pdf"])
            v = values(o["files"][0])
            rows = fill_nj.maps(2025)["forms"]["nj1040"]["lines"]
            for k, want in (("15", "19000000"), ("29", "19150000"), ("39", "18800000"), ("41", "648000"), ("43", "752000"),
                            ("44", "510500"), ("51", "000"), ("55", "190000"), ("67", "51500")):
                self.assertEqual(amount(v, rows[k]["digits"]), want, k)
            self.assertEqual(amount(v, rows["44"]["prefix"]), "32")
            h = fill_nj.maps(2025)["forms"]["nj1040"]["header"]
            self.assertEqual((amount(v, h["ssn"]), amount(v, h["county_code"])), ("123456789", "0905"))
            self.assertEqual(v["Group1"], "/Choice2")
            c = values(o["files"][1])
            self.assertEqual((c["1"], c["Max Allowable Credit"], c["9"], c[" 0 9"]), ("130,000", "67.88512", "5,105", "5,385"))
            self.assertEqual(len(PdfReader(o["packet"]).pages), 4 + 1 + 1)


if __name__ == "__main__":
    unittest.main()
