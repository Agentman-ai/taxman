import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, HERE)
from test_az_140 import case
import fill_az
from pypdf import PdfReader

M = fill_az.maps(2025)["forms"]


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def filled(self, name, facts=None, **az):
        f, r = case(name, facts, **az)
        o = fill_az.fill(r, f, 2025, tempfile.mkdtemp())
        return {os.path.basename(p)[10:-4]: vals(p) for p in o["files"]}, o

    def test_forms_unchanged(self):
        self.assertEqual(fill_az.check_forms(2025), [])

    def test_family(self):
        v, o = self.filled("mesa_family", {"ssns": {"taxpayer": "123-45-6789", "spouse": "987654321"}})
        self.assertEqual(list(v), ["140", "301", "321", "322"])
        L, h = M["140"]["lines"], M["140"]["header"]
        self.assertEqual([v["140"][L[k]] for k in ("12", "42", "46", "52", "79", "7C")], ["103,000", "97,800", "1,651", "139", "1,661", "272"])
        self.assertEqual((v["140"][h["ssn"]], v["140"]["Filing Status"], v["140"]["Itemized/Standard"], v["140"]["10d_10b check box"]), ("123456789", "/Married Filing Joint Return", "/Standard", "/Yes"))
        self.assertEqual((v["301"][M["301"]["used"]["321"]], v["321"]["1a"], v["321"]["13"], v["322"]["1b"]), ("987", "1115", "987", "070204101"))
        self.assertEqual(len(PdfReader(o["packet"]).pages), 12)

    def test_itemizer(self):
        v, o = self.filled("scottsdale_itemizer")
        text = PdfReader(o["packet"]).pages[-1].extract_text()          # the name boxes share their names with lines 1 and 2
        self.assertEqual((text.count("Grace Kim"), text.count("14,000")), (1, 1))
        form = next(p for p in PdfReader(o["files"][2]).pages)          # the on-screen hint box is hidden
        hint = [a.get_object() for a in form["/Annots"] if fill_az._root_name(a.get_object()) == "Lines 10 and 15"]
        self.assertEqual([a["/F"] for a in hint], [2])
        self.assertEqual((v["140scha"]["15"], v["140scha"]["3"]), ("38,431", "11,250"))
        d = M["309"]["decimals"]["10"]
        self.assertEqual((v["309"][d[0]], v["309"][d[1]], v["309"][M["309"]["lines"]["17"]]), ("0", "0667", "135"))

    def test_property_tax_credit(self):
        v, _ = self.filled("prescott_property_tax_credit")
        p, L = v["140ptc"], M["ptc"]["lines"]
        self.assertEqual((p[L["10"]], p[L["15"]], p["rdo4"], p["DOB"], p["b1 - You"]), ("2,400", "345", "/Own", "12011948", "2,400"))


if __name__ == "__main__":
    unittest.main()
