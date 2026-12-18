import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_ny_it201 import case
import fill_ny
from pypdf import PdfReader


def values(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_ny.check_forms(2025), [])

    def test_fill_and_read_back(self):
        f, r = case("bronx_hoh.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_ny.fill(r, f, 2025, d)
            names = [os.path.basename(p) for p in o["files"]]
            self.assertEqual(names, ["return-ny-it201.pdf", "return-ny-it213.pdf", "return-ny-it215.pdf", "return-ny-it216.pdf", "return-ny-it2-1.pdf"])
            v = values(o["files"][0])
            self.assertEqual((v["Line19"], v["Line33"], v["Line38"], v["Line39"], v["Line40"], v["Line47a"], v["Line59"], v["Line64"], v["Line65"], v["Line70"], v["Line78"]),
                             ("24,000", "24,000", "10,800", "433", "70", "333", "0", "1,939", "2,033", "1,052", "6,189"))
            self.assertEqual((v["Filing_status"], v["NYS_county_residence"], v["F1_NYC"]), ("/Head of Household (with qualifying person)", "Bronx", "12"))
            self.assertEqual(values(o["files"][1])["Page 1 Zone 47"], "1,330")
            v = values(o["files"][3])
            self.assertEqual((v["14 dollars16"], v["24 dollars16"], v["25 dollars16"]), ("1,320", "619", "1,939"))
            v = values(o["files"][4])
            self.assertEqual((v["Box_1"], v["Box_17a"], v["Box_19a"], v["Box_20a"]), ("24,000", "300", "150", "NYC"))
            self.assertEqual(len(PdfReader(o["packet"]).pages), 4 + 1 + 2 + 2 + 1)


if __name__ == "__main__":
    unittest.main()
