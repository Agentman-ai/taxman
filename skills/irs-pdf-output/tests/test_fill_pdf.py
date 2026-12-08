"""Fill real returns and read the values back out of the PDFs.

Needs the irs-forms library skill next to this one: the 59 IRS PDFs and maps/2025/maps.json (skipped if the PDFs aren't there).
"""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
BENCH = next(b for b in (os.path.join(HERE, "..", "..", "tax-benchmark"), os.path.join(HERE, "..", "..", "..", "evals", "2025"))
             if os.path.isdir(b))   # skills folder layout, or the GitHub repo (skills/ next to evals/2025)
sys.path.insert(0, os.path.join(BENCH, "harness"))
import fill_pdf as fp
from pypdf import PdfReader

FIX = os.path.join(BENCH, "fixtures")


def fields(path):
    return {k.split(".")[-1]: v.get("/V") for k, v in PdfReader(path).get_fields().items()}


@unittest.skipIf(fp.check_forms(2025), "IRS PDFs not present")
class FillTests(unittest.TestCase):
    def run_fx(self, rel):
        import pipeline
        fx = json.load(open(os.path.join(FIX, rel)))
        r = pipeline.run(fx)
        d = tempfile.mkdtemp()
        return r, fp.fill_return(r, fx["facts"], 2025, d, "t")

    def test_small_interest_skips_schedule_b_and_8812_stops_at_16a(self):
        # households-2025/hoh-wages: $150 interest (Schedule B not required), one child, CTC fully used (16a = 0)
        r, out = self.run_fx("households-2025/hoh-wages.json")
        names = [os.path.basename(f) for f in out["files"]]
        self.assertFalse(any("schedule_b" in n for n in names), names)
        f = fields(next(os.path.join(os.path.dirname(out["packet"]), n) for n in names if "schedule_8812" in n))
        self.assertIn(f.get("f2_4[0]"), (None, ""))   # 16b blank: the form says stop at 16a

    def test_money(self):
        self.assertEqual(fp.money(4321.8), "4,322")
        self.assertEqual(fp.money(-2000), "(2,000)")
        self.assertEqual(fp.money(0), "")
        self.assertEqual(fp.money(0, False), "0")

    def test_ats12_1040_lines(self):
        r, o = self.run_fx("ats-2025/scenario-12.json")
        v = fields(o["files"][0])
        self.assertEqual(v["f1_47[0]"], "100,836")   # 1a
        self.assertEqual(v["f2_03[0]"], "4,322")     # 13a, rounded
        self.assertEqual(v["f2_06[0]"], "102,373")   # 15
        self.assertEqual(v["f2_35[0]"], "6,430")     # 37
        on = [list(a.get_object()["/AP"]["/N"].keys()) for a in PdfReader(o["files"][0]).pages[0]["/Annots"]
              if str(a.get_object().get("/T", "")).startswith("c1_8") and a.get_object().get("/AS") != "/Off"]
        self.assertEqual(on, [["/1"]])               # single, and only single
        self.assertEqual({os.path.basename(f) for f in o["files"]},
                         {"t-form_1040.pdf", "t-schedule_1.pdf", "t-schedule_2.pdf", "t-schedule_c_1.pdf", "t-schedule_se_taxpayer.pdf",
                          "t-form_8995.pdf", "t-form_7206_1.pdf"})
        self.assertEqual(o["skipped"], [])
        q = fields([f for f in o["files"] if f.endswith("form_8995.pdf")][0])
        self.assertEqual((q["f1_03[0]"], q["f1_05[0]"], q["f1_31[0]"]), ("Energy Build", "21,609", "4,322"))   # line 1i, line 15

    def test_8949_rows_and_schedule_d(self):
        r, o = self.run_fx("households-2025/single-broker-adjustments-8949-codes.json")
        names = [os.path.basename(f) for f in o["files"]]
        self.assertIn("t-form_8949_A_1.pdf", names)
        a = fields(o["files"][names.index("t-form_8949_A_1.pdf")])
        self.assertEqual((a["f1_03[0]"], a["f1_08[0]"], a["f1_09[0]"], a["f1_10[0]"]), ("100 sh Example A", "B", "800", "900"))
        self.assertEqual(a["f1_95[0]"], "(2,000)")
        d = fields(o["files"][names.index("t-schedule_d.pdf")])
        self.assertEqual((d["f1_7[0]"], d["f1_8[0]"], d["f1_9[0]"], d["f1_10[0]"]), ("5,000", "8,400", "1,400", "(2,000)"))
        self.assertEqual(d["f1_43[0]"], "3,700")
        self.assertEqual(len(PdfReader(o["packet"]).pages), 7)   # 1040 x2, D x2, one 8949 page per box

    def test_schedule_e_parentheses_printed_by_form(self):
        r, o = self.run_fx("households-2025/mfj-two-rentals-no-allowance-carryforward.json")
        e = fields([f for f in o["files"] if f.endswith("schedule_e_1.pdf")][0])
        self.assertEqual(e["f1_74[0]"], "5,000")      # line 22, form prints the ( )
        self.assertEqual(e["f1_71[0]"], "(12,000)")   # line 21, no printed ( )
        self.assertEqual(e["f1_83[0]"], "5,000")      # line 25

    def test_8812_boxes(self):
        r, o = self.run_fx("households-2025/mfj-three-kids-and-teen-actc.json")
        s = fields([f for f in o["files"] if f.endswith("schedule_8812.pdf")][0])
        self.assertEqual(s["f2_3[0]"], "3")
        self.assertEqual(s["f2_16[0]"], "4,875")


    def test_sep_household_8995_7206_8606(self):
        r, o = self.run_fx("households-2025/single-consultant-sep-health-insurance-ira.json")
        q = fields([f for f in o["files"] if f.endswith("form_8995.pdf")][0])
        self.assertEqual((q["f1_05[0]"], q["f1_21[0]"], q["f1_31[0]"]), ("82,018", "16,404", "16,404"))   # 1i(c), 5, 15
        h = fields([f for f in o["files"] if f.endswith("form_7206_1.pdf")][0])
        self.assertEqual((h["f1_8[0]"], h["f1_9[0]"], h["f1_11[0]"], h["f1_16[0]"]), ("1.00000", "8,478", "22,304", "7,200"))   # 6, 7, 9, 14
        n = fields([f for f in o["files"] if f.endswith("form_8606_taxpayer.pdf")][0])
        self.assertEqual((n["f1_09[0]"], n["f1_23[0]"]), ("7,000", "7,000"))   # 1, 14
        self.assertEqual(o["skipped"], [])

    def test_rental_sale_4797_8960_8582(self):
        r, o = self.run_fx("households-2025/single-rental-sale-unrecaptured-1250.json")
        names = [os.path.basename(f) for f in o["files"]]
        self.assertEqual(names[-3:], ["t-form_4797.pdf", "t-form_8960.pdf", "t-form_8582.pdf"])   # attachment sequence 27, 72, 858
        f4 = fields(o["files"][names.index("t-form_4797.pdf")])
        self.assertEqual((f4["f1_6[0]"], f4["f1_12[0]"], f4["f1_38[0]"], f4["f1_77[0]"]), ("Oak St land", "34,600", "159,667", "1,000"))   # 2(a), 2(g), 7, 18b
        self.assertEqual((f4["f2_1[0]"], f4["f2_29[0]"], f4["f2_38[0]"], f4["f2_99[0]"]), ("Oak St house", "125,067", "1,000", "125,067"))   # 19A, 24A, 25b B, 32
        n = fields(o["files"][names.index("t-form_8960.pdf")])
        self.assertEqual((n["f1_6[0]"], n["f1_15[0]"], n["f1_27[0]"]), ("(2,050)", "158,617", "2,987"))   # 4a, 8, 17
        p = fields(o["files"][names.index("t-form_8582.pdf")])
        self.assertEqual((p["f1_03[0]"], p["f1_05[0]"], p["f1_11[0]"]), ("162,617", "4,000", "158,617"))   # 1a, 1c (form prints the parentheses), 3
        self.assertEqual(o["skipped"], [])


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(fp.check_forms(2025), "IRS PDFs not present")
class TableFormTests(unittest.TestCase):
    def run_fx(self, rel):
        import pipeline
        fx = json.load(open(os.path.join(FIX, rel)))
        r = pipeline.run(fx)
        return r, fp.fill_return(r, fx["facts"], 2025, tempfile.mkdtemp(), "t")

    def file(self, o, key):
        return next(p for p in o["files"] if os.path.basename(p) == f"t-{key}.pdf")

    def test_schedule_eic_three_of_four_children(self):
        r, o = self.run_fx("households-2025/mfj-three-kids-and-teen-actc.json")
        self.assertEqual(len(r["schedule_eic"]), 4)
        v = fields(self.file(o, "schedule_eic"))
        self.assertEqual([v["f1_03[0]"], v["f1_04[0]"], v["f1_05[0]"]], ["Example child A", "Example child B", "Example child C"])
        self.assertEqual("".join(v[f"f1_{i:02d}[0]"] for i in range(9, 13)), "2022")
        self.assertEqual(v["f1_21[0]"], "daughter")
        self.assertEqual(v["f1_24[0]"], "12")
        self.assertEqual(v["c1_1[0]"], "/Off")   # born after 2006: lines 4a-4b skipped
        self.assertFalse(any(s["form"] == "schedule_eic" for s in o["skipped"]))

    def test_form_8283_section_a(self):
        r, o = self.run_fx("households-2025/mfj-itemizer-noncash-car-and-clothes.json")
        v = fields(self.file(o, "form_8283"))
        self.assertEqual(v["f1_7[0]"], "2016 sedan")
        self.assertEqual(v["f1_21[0]"], "2,900")       # 1A (h): Form 1098-C gross proceeds
        self.assertEqual(v["f1_20[0]"], "9,000")       # 1A (g)
        self.assertEqual(v["f1_10[0]"], "clothing")    # 1B: group of similar items
        self.assertEqual(v["f1_27[0]"], "600")
        self.assertEqual(v["f1_23[0]"], "Various")

    def test_every_new_form_reads_back(self):
        """Every LINE_SOURCES form a test return produces: each mapped line holds the skill's value."""
        import pipeline, glob
        bad, n = [], 0
        for p in sorted(glob.glob(os.path.join(FIX, "households-2025", "*.json")))[::9]:
            if p.endswith(".expected.json"):
                continue
            fx = json.load(open(p)); r = pipeline.run(fx)
            o = fp.fill_return(r, fx["facts"], 2025, tempfile.mkdtemp(), "t")
            for key, srcs in ((k, fp.LINE_SOURCES[k](r)) for k in fp.LINE_SOURCES):
                for suffix, person, L in srcs:
                    name = f"{key}_{suffix or person}" if (suffix or person != "taxpayer") else key
                    path = next((x for x in o["files"] if os.path.basename(x) == f"t-{name}.pdf"), None)
                    if not path:
                        continue
                    mp, v = fp.load_map(key, 2025), fields(path)
                    for ln, fld in mp["lines"].items():
                        if ln not in L or isinstance(L[ln], (dict, list, bool)) or ln in mp.get("split_decimal", {}):
                            continue
                        want = str(L[ln]) if ln in mp.get("raw_lines", []) else fp.money(L[ln])
                        if fld in mp.get("paren_fields", []):
                            want = want.strip("()")
                        n += 1
                        if str(v.get(fld) or "") != want:
                            bad.append((os.path.basename(p), name, ln, v.get(fld), want))
        self.assertGreater(n, 0)
        self.assertEqual(bad, [])


@unittest.skipIf(fp.check_forms(2025), "IRS PDFs not present")
class DependentBoxTests(unittest.TestCase):
    def test_1040_dependent_checkboxes_and_digital_assets(self):
        import pipeline
        fx = json.load(open(os.path.join(FIX, "households-2025/mfj-three-kids-and-teen-actc.json")))
        facts = dict(fx["facts"], digital_assets=False)
        o = fp.fill_return(pipeline.run(fx), facts, 2025, tempfile.mkdtemp(), "t")
        page = PdfReader(next(p for p in o["files"] if p.endswith("t-form_1040.pdf"))).pages[0]
        on = {str(a.get_object()["/T"]) for a in page["/Annots"]
              if a.get_object().get("/T") and str(a.get_object().get("/AS", "/Off")) != "/Off"}   # widgets shown as checked
        self.assertTrue({"c1_12[0]", "c1_13[0]", "c1_28[0]", "c1_31[1]", "c1_10[1]"} <= on)   # A lived with them, in the U.S., CTC; teen ODC; digital assets No
        self.assertNotIn("c1_31[0]", on)


@unittest.skipIf(fp.check_forms(2025), "IRS PDFs not present")
class FormGapBoxTests(unittest.TestCase):
    """Boxes that don't change the tax: filled only from the person's answers, never assumed or padded with placeholder text."""

    def fill(self, **extra):
        import pipeline
        fx = json.load(open(os.path.join(FIX, "ats-2025/scenario-12.json")))
        facts = json.loads(json.dumps(fx["facts"]))
        b = facts["businesses"][0]
        b.update(extra.pop("business", {}))
        facts.update(extra)
        o = fp.fill_return(pipeline.run(dict(fx, facts=facts)), facts, 2025, tempfile.mkdtemp(), "t")
        return {os.path.basename(p): p for p in o["files"]}

    @staticmethod
    def on(path):
        return {str(a.get_object().get("/T") or a.get_object()["/Parent"].get_object()["/T"]) + str(a.get_object().get("/AS"))
                for a in PdfReader(path).pages[0]["/Annots"] if str(a.get_object().get("/AS", "/Off")) != "/Off"}

    def test_unanswered_boxes_stay_blank(self):
        f = self.fill()
        sc = f["t-schedule_c_1.pdf"]
        v = fields(sc)
        mp = fp.load_map("schedule_c", 2025)
        self.assertIn(v.get(mp["part_v_rows"][0][0]), (None, ""))    # no placeholder text in Part V
        self.assertEqual(v.get(mp["lines"]["48"]), "10,232")          # the total still prints on line 48
        self.assertFalse({x for x in self.on(sc) if x.startswith(("c1_1", "c1_4", "c1_5"))})   # F, I, J unanswered
        self.assertFalse({x for x in self.on(f["t-form_1040.pdf"]) if x.startswith("c1_5")})

    def test_answers_fill_the_boxes(self):
        f = self.fill(main_home_in_us=True, business={
            "principal_business": "Architectural services", "accounting_method": "cash", "made_1099_payments": True,
            "filed_required_1099s": True,
            "other_expenses_detail": [{"description": "Software", "amount": 6232}, {"description": "Continuing education", "amount": 4000}]})
        sc = f["t-schedule_c_1.pdf"]
        v = fields(sc)
        mp = fp.load_map("schedule_c", 2025)
        self.assertEqual(v.get(mp["header_c"]["A_principal_business"]), "Architectural services")
        self.assertEqual((v.get(mp["part_v_rows"][0][0]), v.get(mp["part_v_rows"][1][1])), ("Software", "4,000"))
        on = self.on(sc)
        self.assertTrue({"c1_1[0]/1", "c1_4[0]/Yes", "c1_5[0]/Yes"} <= on, on)   # cash, I yes, J yes
        self.assertIn("c1_5[0]/1", self.on(f["t-form_1040.pdf"]))              # main home in the U.S.
