import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_va_760 import case
import fill_va
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def test_forms_unchanged(self):
        self.assertEqual(fill_va.check_forms(2025), [])

    def test_arlington(self):
        f, r = case("arlington_mfj.json")
        f = {**f, "ssns": {"taxpayer": "123456789", "spouse": "987654321"}}
        with tempfile.TemporaryDirectory() as d:
            o = fill_va.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-va-760.pdf", "return-va-adj.pdf"])
            v = vals(o["files"][0])
            for k, want in (("1. Federal Adjusted Gross Income", "158300"), ("15. Virginia Taxable income", "133510"), ("16. Amount of tax", "7419"),
                            ("17a Spouse Tax Adjustment Dollar Amount", "259"), ("17. Spouse Tax Adjustment", "62400"), ("35. Amount You Owe", "160"),
                            ("SSN 1", "123456789"), ("Filing Status", "2"), ("Locality Code", "013"), ("Your Birthdate", "02021984"),
                            ("Total Exemptions Section A", "3"), ("Fill in oval if no sales tax is due", "/spouse")):
                self.assertEqual(v[k], want, k)
            a = vals(o["files"][1])
            self.assertEqual((a["8a Deduction Code"], a["8a Amount"], a["4. Income from obligations"]), ("104", "4000", "500"))
            self.assertEqual(len(PdfReader(o["packet"]).pages), 4)

    def test_comb_boxes_drawn(self):
        import pikepdf
        f, r = case("arlington_mfj.json")
        with tempfile.TemporaryDirectory() as d:
            p = fill_va.fill(r, f, 2025, d)["files"][0]
            pdf = pikepdf.open(p)
            name = lambda a: str(a.get("/T", (a.get("/Parent") or {}).get("/T", "")))
            ap = [a for a in pdf.pages[0].Annots if name(a).endswith("Federal Adjusted Gross Income")][0].AP.N.read_bytes()
            self.assertEqual(ap.count(b") Tj"), 6)   # one string per box

    def test_itemizer_and_osc(self):
        f, r = case("alexandria_itemizer.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_va.fill(r, f, 2025, d)
            self.assertEqual([os.path.basename(p) for p in o["files"]], ["return-va-760.pdf", "return-va-sa.pdf", "return-va-osc.pdf"])
            a, s = vals(o["files"][1]), vals(o["files"][2])
            self.assertEqual((a["18. Amount from Worksheet Part B, Line 15 or Line 5a and Line 6 Above"], a["19. Virginia Itemized Deductions, Subtract Line 18 from Line 17"]), ("11500", "35000"))
            self.assertEqual((s["6 Other State"], s["8 Income Percentage"].strip(), s["8a Income Percentage Decimal"], s["21 Total Credit"]), ("NJ", "11", "5", "600"))

    def test_low_income_page(self):
        f, r = case("norfolk_eitc_hoh.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_va.fill(r, f, 2025, d)
            a = vals(o["files"][1])
            self.assertEqual((a["14. Enter EIC claimed on Federal Return"], a["16b Multiply Line 14 by 20% (.20)"], a["17. credit amount"]), ("7152", "1430", "1430"))
            self.assertEqual(vals(o["files"][0])["Federal Head of household"], "/spouse")


if __name__ == "__main__":
    unittest.main()
