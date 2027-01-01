import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, HERE)
from test_md_502 import case
import fill_md
from pypdf import PdfReader

M = fill_md.maps(2025)["forms"]


def vals(path):
    return {k: str(x.get("/V") or "").strip() for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def filled(self, name, facts=None, **md):
        f, r = case(name, facts, **md)
        o = fill_md.fill(r, f, 2025, tempfile.mkdtemp())
        return {os.path.basename(p)[10:-4]: vals(p) for p in o["files"]}, o

    def test_forms_unchanged(self):
        self.assertEqual(fill_md.check_forms(2025), [])

    def test_family(self):
        v, o = self.filled("rockville_family", {"ssns": {"taxpayer": "123-45-6789", "spouse": "987654321"}}, no_health_coverage=["spouse", "Eli"])
        self.assertEqual(list(v), ["502", "502b", "502su", "502cr"])
        m, p = M["502"], v["502"]
        self.assertEqual([p[m["lines"][k]] for k in ("1", "16", "20", "21", "28", "34")], ["130,000", "121,940", "102,440", "4,813", "3,278", "7,811"])
        self.assertEqual([p[m["header"][k]] for k in ("ssn", "code", "p_county", "rate", "nD", "sp_dob")], ["123456789", "1609", "Montgomery County", "320", "4", "07/02/1988"])
        self.assertEqual([p[x] for x in m["codes13"]], ["xb", "yc", "", ""])
        self.assertEqual([p[x] for x in m["cents"]["50"]], ["589", "00"])
        b = M["502b"]
        self.assertEqual((v["502b"][b["rows"][1]["dob"]], v["502b"][b["rows"][1]["uninsured"][1]], v["502b"][b["lines"]["3"]]), ("01/09/2016", "/Yes", "2"))
        self.assertEqual(v["502cr"][M["502cr"]["header"]["decimal"]], "0.2336")
        self.assertEqual(len(PdfReader(o["packet"]).pages), 12)

    def test_owing_adds_the_voucher(self):
        v, o = self.filled("bethesda_high_income")
        self.assertEqual(list(v), ["pv", "502", "502cg"])
        self.assertEqual(v["pv"][M["pv"]["amount"][0]], "3,976")
        self.assertIn("3,976", PdfReader(o["packet"]).pages[0].extract_text())

    def test_two_states_get_a_form_each(self):
        v, o = self.filled("frederick_teacher", other_states=[{"state": "NJ", "income": 5600, "tax": 78}, {"state": "DE", "income": 3000, "tax": 90}])
        self.assertEqual(list(v)[-3:], ["502cr", "502cr-nj", "502cr-de"])
        c = M["502cr"]
        self.assertEqual((v["502cr"][c["lines"]["A1"]], v["502cr"][c["lines"]["AA1"]], v["502cr-de"][c["header"]["state"]]), ("", "168", "DE"))

    def test_retirees(self):
        v, _ = self.filled("salisbury_retirees")
        L = M["502r"]["lines"]
        self.assertEqual([v["502r"][L[k]] for k in ("1a", "1b", "2a", "8", "9a", "10b", "11a")], ["42,000", "26,000", "9,000", "77,000", "24,000", "20,000", "17,200"])
        self.assertEqual(v["502su"][M["502su"]["lines"]["total"]], "22,000")


if __name__ == "__main__":
    unittest.main()
