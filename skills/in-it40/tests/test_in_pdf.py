import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, HERE)
from test_in_it40 import case
import fill_in
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class PDF(unittest.TestCase):
    def filled(self, name, facts=None, **ind):
        f, r = case(name, facts, **ind)
        o = fill_in.fill(r, f, 2025, tempfile.mkdtemp())
        return {os.path.basename(p)[10:-4]: vals(p) for p in o["files"]}, o

    def test_forms_unchanged(self):
        self.assertEqual(fill_in.check_forms(2025), [])

    def test_family(self):
        v, o = self.filled("indianapolis_family", {"ssns": {"taxpayer": "123456789", "spouse": "987654321"}})
        self.assertEqual(list(v), ["it40", "sch2", "sch3", "indep", "sch4", "sch5", "sch6", "sch7", "ct40", "in529", "cc40", "inw"])
        self.assertEqual([v["it40"][k] for k in ("SSN 1", "Spouse SSN 3", "Your First Name", "County You Lived", "Line 7", "Line 9", "Line 21")], ["123", "4321", "AARON", "49", "82300", "1662", "1141"])
        self.assertEqual((v["indep"]["First Time 6"], v["indep"]["Box 7"], v["ct40"]["Line 2B 2"], v["sch6"]["Credit Code 6.1"]), ("/Yes", "3", "0202", "837"))
        self.assertEqual((v["inw"]["SSN 2"], v["inw"]["Total Local Tax Withheld"], v["cc40"]["Line 6 B"]), ("987654321", "1850", "150"))
        self.assertEqual(len(PdfReader(o["packet"]).pages), 13)

    def test_split_counties(self):
        v, _ = self.filled("sam_and_molly")
        self.assertEqual([v["ct40"][k] for k in ("Line 1A", "Line 1B", "Line 2B 2", "Line 2B", "Line 7")], ["46750", "40250", "01", "025", "1474"])

    def test_seniors_and_eic(self):
        v, _ = self.filled("fort_wayne_retirees")
        self.assertEqual((v["sch3"]["Spouse 65 2"], v["sch3"]["IT-40 Line 1"], v["sch2"]["Deduction Code 1"], v["inw"]["Form Code 1"]), ("/Yes", "36275", "601", "R"))
        v, _ = self.filled("bloomington_renter_eic")
        self.assertEqual((v["ineic"]["Relationship 1"], v["ineic"]["Earned Income"], v["sch2"]["Rent Paid"]), ("A", "24000", "9600"))


if __name__ == "__main__":
    unittest.main()
