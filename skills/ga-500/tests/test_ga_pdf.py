import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_ga_500 import case
import fill_ga
import pdfplumber


def cells(path, key, tax_year=2025):
    """The characters written into a field's boxes, read back from the filled page."""
    f = fill_ga.maps(tax_year)["forms"]["ga500"]["fields"][key]
    with pdfplumber.open(path) as pdf:
        pg = pdf.pages[f["page"]]
        out = []
        for i, (x0, x1) in enumerate(f["cells"]):
            chars = [c["text"] for c in pg.chars if x0 <= (c["x0"] + c["x1"]) / 2 <= x1 and f["top"] <= (c["top"] + c["bottom"]) / 2 <= f["bottom"] and c["fontname"].endswith("Courier-Bold")]
            out.append("".join(chars))
        return "".join(out)


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_ga.check_forms(2025), [])

    def test_atlanta(self):
        f, r = case("atlanta_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_ga.fill(r, f, 2025, d)
            p = o["files"][0]
            self.assertEqual(len(pdfplumber.open(o["packet"]).pages), 6)      # Form 500 pages 1-5 and Schedule 1
            # the file holds only the pages kept; map page numbers to it
            for key, want in (("ssn", "123456789"), ("L5", "B"), ("L7c", "2")):
                self.assertEqual(cells(o["packet"], key), want, key)

    def test_values_in_boxes(self):
        f, r = case("atlanta_mfj.json")
        with tempfile.TemporaryDirectory() as d:
            pk = fill_ga.fill(r, f, 2025, d)["packet"]       # pages 1-5 and Schedule 1 page 1, in form order
            for key, want in (("L8", "211500"), ("L9", "-11500"), ("L12c", "42700"), ("L16", "7749"), ("L19", "600"), ("L46", "2551"),
                              ("S1_9", "11000"), ("S1_14", "-11500"), ("first", "MARCUS"), ("zip", "30309")):
                self.assertEqual(cells(pk, key), want, key)
        f, r = case("savannah_retirees.json")
        with tempfile.TemporaryDirectory() as d:
            pk = fill_ga.fill(r, f, 2025, d)["packet"]
            self.assertEqual(len(pdfplumber.open(pk).pages), 7)     # with the retirement income exclusion page


if __name__ == "__main__":
    unittest.main()
