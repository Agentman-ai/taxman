"""Ohio SD 100: every expected amount below was worked by hand from the 2025 SD 100 and its instructions (pages
56-61 of the 2025 IT 1040 / SD 100 booklet) and the 2025 school district list."""
import os, sys, tempfile, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
from test_oh_it1040 import case
import oh_sd100, fill_oh
from pypdf import PdfReader


def vals(path):
    return {k: (x.get("/V") or "") for k, x in PdfReader(path).get_fields().items()}


class SD100(unittest.TestCase):
    def test_district_table(self):
        T = oh_sd100.districts_table(2025)
        self.assertEqual(len(T), 611)
        self.assertEqual(T["3901"], {"name": "Bellevue CSD", "rate": "0.0050", "base": "traditional"})
        self.assertEqual((T["2302"]["rate"], T["2302"]["base"]), ("0.0200", "earned_income"))
        self.assertNotIn("rate", T["2503"])            # Columbus CSD: no income tax
        self.assertEqual(sum(1 for v in T.values() if "rate" in v), 210)

    def test_no_taxing_district(self):
        f, r = case("columbus_mfj.json")
        self.assertIsNone(r["sd100"])

    def test_traditional_senior(self):
        f, r = case("ansonia_retirees.json")
        # Ansonia LSD (1901), traditional base at 1.75%: Ohio AGI 62,000 less exemptions 4,300 = 57,700 (full year);
        # x .0175 = 1,009.75 -> 1,010; less the $50 senior citizen credit = 960, all due
        S, col = r["sd100"]["lines"], r["sd100"]["traditional"][0]
        self.assertEqual((col["22"], col["23"], col["25"], col["26"], col["27"]), (57700, 57700, 1010, 50, 960))
        self.assertEqual((S["5"], S["6"], S["10"], S["18"]), (57700, 960, 960, 960))

    def test_earned_income_with_withholding(self):
        f, r = case("sugar_grove_earned.json")
        # Berne Union LSD (2302), earned income base at 2%: wages 68,000 + net earnings from self-employment
        # (25,000 x 92.35% = 23,088) = 91,088, less than MAGI 92,433 (Ohio AGI 67,433 + the 25,000 business income
        # deduction added back); x .02 = 1,821.76 -> 1,822. Withheld 1,300 (W-2 box 19, box 20 "2302"): 522 due
        S, col = r["sd100"]["lines"], r["sd100"]["earned"][0]
        self.assertEqual((S["2"], S["3"]), (25000, 92433))
        self.assertEqual((col["29"], col["30"], col["31"], col["32"], col["33"], col["35"]), (68000, 23088, 91088, 92433, 91088, 1822))
        self.assertEqual((S["7"], S["11"], S["16"], S["18"]), (1822, 1300, 522, 522))
        self.assertIn("SD 100", m_checklist(r, f))

    def test_part_year_mover(self):
        f, r = case("lancaster_mover.json")
        # Columbus (no tax) January-June, Amanda-Clearcreek LSD (2301, earned income 2%) July 1-December 31: 184 days,
        # residency factor 184 / 365 = 0.5041. Wages 73,000 x 0.5041 = 36,799; MAGI 73,000 x 0.5041 = 36,799;
        # x .02 = 735.98 -> 736
        sd = r["sd100"]
        self.assertEqual([(x["number"], x["days"], str(x["factor"])) for x in sd["residency"]], [("2503", 181, "0.4959"), ("2301", 184, "0.5041")])
        self.assertEqual((sd["earned"][0]["29"], sd["earned"][0]["33"], sd["lines"]["18"]), (36799, 36799, 736))

    def test_pdf(self):
        f, r = case("sugar_grove_earned.json")
        with tempfile.TemporaryDirectory() as d:
            o = fill_oh.fill(r, f, 2025, d)
            self.assertEqual(os.path.basename(o["files"][-1]), "return-oh-sd100.pdf")
            v = vals(o["files"][-1])
            for k, want in (("SD_NUM0", "2302"), ("RES_END0", "12-31"), ("day0", "365"), ("res_factor0", "1.0000"), ("L3", "92433"),
                            ("L7", "1822"), ("L11", "1300"), ("L19", "522"), ("COLASD2", "2302"), ("COLA30", "68000"), ("COLA31", "23088"),
                            ("COLA37", "0200"), ("COLA40", "1822"), ("LINE41", "1822"), ("TotalWithholding", "1300"), ("SchedW_B_L1_SD", "2302"),
                            ("SchedW_B_L1_OHIT", "1300"), ("CHK_FILING_STATUS", "/2")):
                self.assertEqual(v[k], want, k)


def m_checklist(r, f):
    import oh_it1040
    return " ".join(oh_it1040.review_checklist(r, f))


if __name__ == "__main__":
    unittest.main()
