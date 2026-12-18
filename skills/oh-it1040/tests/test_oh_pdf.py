import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_oh_it1040 import case
import fill_oh
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_oh.check_forms(2025), [])

    def test_columbus(self):
        f, r = case("columbus_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_oh.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-oh-it1040.pdf"])
            v = vals(o["files"][0])
            for k, want in (("L1", "131500"), ("L2B", "4600"), ("L4", "5700"), ("L4_EXEMPT", "3"), ("L8C", "3057"), ("L9", "153"),
                            ("L14", "3100"), ("L26", "196"), ("TP_SSN", "123456789"), ("SD_NUM", "2503"), ("SchedA_L37", "4000"),
                            ("SchedC_L12_JFC", "5"), ("SchedC_L12", "153"), ("SchedJ_L1_DEP_DOB", "09-09-2014"), ("SchedW_A", "3100"),
                            ("CHK_FILING_STATUS", "/2")):
                self.assertEqual(v[k], want, k)
            self.assertEqual(len(PdfReader(o["packet"]).pages), 8)       # IT 1040, adjustments, credits (2 each), dependents, withholding

    def test_resident_credit_and_business(self):
        f, r = case("cleveland_consultant.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_oh.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-oh-it1040.pdf", "return-oh-itrc.pdf"])
            v = vals(o["files"][1])
            self.assertEqual((v["NY Income"], v["NY Tax"], v["RATIO"], v["LINE_7"]), ("20000", "900", "0.3333", "406"))
        f, r = case("cincinnati_freelancer.json")
        with tempfile.TemporaryDirectory() as d:
            v = vals(fill_oh.fill(r, f, 2025, d)["files"][0])
            self.assertEqual((v["SchedITBUS_L2"], v["SchedITBUS_L13"], v["SchedA_L13"], v["SchedITBUS_L1_NAME"]), ("60000", "60000", "60000", "ROSS DESIGN"))


if __name__ == "__main__":
    unittest.main()
