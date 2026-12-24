import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, HERE)
from test_mi_1040 import case
import fill_mi
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def filled(self, name, facts=None, **mi):
        f, r = case(name, **mi)
        f = {**f, **(facts or {})}
        d = tempfile.mkdtemp()
        return fill_mi.fill(r, f, 2025, d)

    def test_forms_unchanged(self):
        self.assertEqual(fill_mi.check_forms(2025), [])

    def test_family(self):
        o = self.filled("grand_rapids_family.json", {"ssns": {"taxpayer": "123456789", "spouse": "987654321"}})
        self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-mi-mi1040.pdf", "return-mi-schw.pdf", "return-mi-mi1040cr.pdf"])
        v, w, c = map(vals, o["files"])
        for k, want in (("FSSN1", "123"), ("FSSN2", "45"), ("FSSN3", "6789"), ("SpSSN3", "4321"), ("School District Code", "41010"), ("Line 9a Number", "4"),
                        ("Line 7b Checkbox", "/Married Filing Jointly"), ("Line 7a Single Checkbox", ""), ("Line 16", "37200"), ("Line 28b", "253"), ("Line 39", "1534")):
            self.assertEqual(v[k] if v[k] != "/Off" else "", want, k)
        self.assertEqual((w["C Employers Name 2"], w["E Tax Withheld 2"], w["Table 1 F or S 2"], w["Subtotal Tax Withheld"]), ("KENT COUNTY SCHOOLS", "700", "/Spouse", "2000"))
        self.assertEqual((c["Line 9"], c["Line 10"], c["Line 41"], c["Line 44"]), ("82000", "3400", "880", "880"))
        self.assertEqual(len(PdfReader(o["packet"]).pages), 7)      # MI-1040 3, Schedule W 1, MI-1040CR 3

    def test_retirees(self):
        v = {os.path.basename(p)[10:-4]: vals(p) for p in self.filled("saginaw_born_1944.json")["files"]}
        self.assertEqual((v["sch1"]["Line 24A"], v["sch1"]["Line 24B"], v["sch1"]["Line 24F"], v["sch1"]["Line 27"]), ("1944", "81", "75", "24000"))
        self.assertEqual((v["4884"]["Line 8a Private Row 1"], v["4884"]["Line 8e Row 1"], v["4884"]["Line 16"]), ("/private", "GM HOURLY PENSION", "24000"))
        self.assertEqual(v["schw"]["D taxable pension 1"], "15000")      # military retirement is listed without withholding

    def test_many_w2s(self):
        f, r = case("hunter_other_state.json")
        r["schedule_w"]["t1"] = [{"who": "taxpayer", "ein": "", "name": f"JOB {i}", "amount": 1000, "tax": 10} for i in range(7)]
        r["schedule_w"].update({"4": 70, "6": 70})
        o = fill_mi.fill(r, f, 2025, tempfile.mkdtemp())
        a, b = vals(o["files"][1]), vals(o["files"][2])
        self.assertEqual((a["C Employers Name 5"], a["Subtotal Tax Withheld"], b["C Employers Name 2"], b["E Tax Withheld 6"], b["Subtotal Tax Withheld"]), ("JOB 4", "", "JOB 6", "50", "70"))


if __name__ == "__main__":
    unittest.main()
