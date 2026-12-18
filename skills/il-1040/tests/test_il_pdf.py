import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_il_1040 import case
import fill_il
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_il.check_forms(2025), [])

    def test_naperville(self):
        f, r = case("naperville_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_il.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]],
                             ["return-il-il1040.pdf", "return-il-ilm.pdf", "return-il-ilicr.pdf", "return-il-ilee.pdf", "return-il-ilwit.pdf"])
            v = vals(o["files"][0])
            for k, want in (("Federally adjusted income", "152,000"), ("step3-7", "12,800"), ("Exemption allowance", "11400"),
                            ("Multiply residency rate", "6,326"), ("Schedule ICR", "780"), ("Use tax", "76"), ("Refunded to you", "1,378"),
                            ("step1-A-ssn", "123456789"), ("filing_status", "/married filing jointly"), ("refund", "/paper check")):
                self.assertEqual(v[k], want, k)
            icr = vals(o["files"][2])
            self.assertEqual((icr["Multiply L4f"], icr["Multiply L7c"], icr["Tuition total"], icr["Your SSN4"]), ("480", "300", "1,450", "6789"))
            wit = vals(o["files"][4])
            self.assertEqual((wit["Illinois withheld - 1"], wit["Illinois withheld - 6"], wit["Total amount"]), ("4,600", "2,400", "7,000"))

    def test_credit_schedules(self):
        for name, want in (("peoria_single_parent.json", ["return-il-il1040.pdf", "return-il-ilee.pdf", "return-il-ilwit.pdf"]),
                           ("chicago_ny_consultant.json", ["return-il-il1040.pdf", "return-il-ilcr.pdf", "return-il-ilwit.pdf"]),
                           ("springfield_retirees.json", ["return-il-il1040.pdf", "return-il-ilicr.pdf"])):
            f, r = case(name)
            with tempfile.TemporaryDirectory() as d:
                o = fill_il.fill(r, f, 2025, d)
                self.assertEqual([os.path.basename(p) for p in o["files"]], want, name)
                if name.startswith("chicago"):
                    cr = vals(o["files"][1])
                    mp = fill_il.maps(2025)["forms"]["ilcr"]["lines"]
                    self.assertEqual((cr[mp["43i"]], cr[mp["43d"]], cr[mp["55"]]), ("0", "333", "1,931"))
                if name.startswith("peoria"):
                    ee = vals(o["files"][1])
                    self.assertEqual((ee["Multiply L7 - L8"], ee["Mulitiply L11"], ee["One child is your dependent"]), ("844", "338", "/Yes"))


if __name__ == "__main__":
    unittest.main()
