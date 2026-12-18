import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_nc_d400 import case
import fill_nc
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_nc.check_forms(2025), [])

    def test_raleigh(self):
        f, r = case("raleigh_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_nc.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-nc-d400.pdf", "return-nc-schs.pdf"])
            v = vals(o["files"][0])
            for k, want in (("y_d400wf_li6_good", "111000"), ("y_d400wf_li10a_good", "2"), ("y_d400wf_li10b_good", "2000"),
                            ("y_d400wf_li15_pg1_good", "3532"), ("y_d400wf_li18_pg2_good", "56"), ("y_d400wf_li34_pg2_good", "712"),
                            ("y_d400wf_ssn1", "123456789"), ("y_d400wf_fstat2", "/Yes"), ("y_d400wf_ncstandarddeduction", "/Yes")):
                self.assertEqual(v[k], want, k)
            self.assertEqual(len(PdfReader(o["packet"]).pages), 4)

    def test_negative_and_credit(self):
        f, r = case("asheville_retirees.json")
        with tempfile.TemporaryDirectory() as d:
            v = vals(fill_nc.fill(r, f, 2025, d)["files"][0])
            self.assertEqual((v["y_d400wf_li14_pg1_good"], v["y_d400wf_Consumer Use Tax"]), ("-3000", "/Yes"))
        f, r = case("durham_ny_commuter.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_nc.fill(r, f, 2025, d)
            v = vals(o["files"][-1])
            self.assertEqual((v["y_d400tcwf_li3_good"], v["y_d400tcwf_li7a_good"], v["y_d400tcwf_li20_good"]), ("1.0000", "5408", "5408"))
        f, r = case("charlotte_itemizer.json")
        with tempfile.TemporaryDirectory() as d:
            v = vals(fill_nc.fill(r, f, 2025, d)["files"][1])
            self.assertEqual((v["y_d400_sch_a_wf_li5"], v["y_d400_sch_a_wf_li10"]), ("20000", "24000"))


if __name__ == "__main__":
    unittest.main()
