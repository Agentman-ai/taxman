"""The tax workbook: facts -> page entries -> facts must not change a return, and nothing private reaches the page."""
import copy, glob, json, os, re, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..", "..", "skills")
sys.path.insert(0, os.path.join(SKILLS, "taxman", "engine"))
from agentman_taxman import cli, workbook as wb


def family():
    f = json.load(open(os.path.join(SKILLS, "ca-540", "tests", "data", "sacramento_couple.json")))
    f["names"]["spouse_last"] = "Rivera"
    f.update(digital_assets=False, main_home_in_us=True)
    return f


def households():
    for p in sorted(glob.glob(os.path.join(HERE, "..", "fixtures", "**", "*.json"), recursive=True) + glob.glob(os.path.join(SKILLS, "*", "tests", "data", "*.json"))):
        x = json.load(open(p))
        f = x.get("facts", x) if isinstance(x, dict) else {}
        if isinstance(f, dict) and "filing_status" in f:
            yield p, f


class Workbook(unittest.TestCase):
    maxDiff = None

    def figures(self, f):
        """The federal lines and every state return's lines."""
        _, r, norm = cli.compute(copy.deepcopy(f))
        done, out = {}, [norm(r)["lines"], norm(r).get("values")]
        for st in cli.state_returns(f):
            done[st["state"]] = x = cli.state_common().run_state(st, f, r, 2025, done)
            out.append(norm(x)["summary"])
        return out

    def test_no_household_changes(self):
        n = 0
        for p, f in households():
            g = wb.to_facts(wb.entries(f), f)
            self.assertEqual(self.figures(f), self.figures(g), p)
            n += 1
        self.assertGreater(n, 180)

    def test_every_field_is_a_fact_the_engine_knows(self):
        for year in (2025, 2026):
            f = {"filing_status": "single", "digital_assets": False}
            for s in wb.schema(year)["sections"]:
                row = f.setdefault(s["fact"], [{}])[0] if s.get("repeat") else f
                for q in s["fields"]:
                    v = {"money": 5, "number": 5, "yesno": True, "date": f"{year}-01-01", "state": "CA", "codes": [{"code": "D", "amount": 5}]}.get(q["type"], (q.get("options") or [["x"]])[0][0])
                    wb._put(row, q["fact"], v)
            self.assertEqual(cli.check(f), [])

    def test_schema(self):
        for year in (2025, 2026):
            q = wb.schema(year)
            self.assertNotIn("{{", json.dumps(q))
            tabs, gates = {t[0] for t in q["tabs"]}, {g[0] for g in q["gates"]}
            for s in q["sections"]:
                self.assertIn(s["tab"], tabs)
                ids = [f["id"] for f in s["fields"]]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(set(s.get("name", []) + s.get("key", [])) <= set(ids), s["id"])
                if s.get("gate"):
                    self.assertIn(s["gate"], gates)
        self.assertNotIn("ca", [s["id"] for s in wb.schema(2026)["sections"]])   # the 2026 estimate is federal only

    def test_private_numbers_stay_in_the_facts_file(self):
        f = family()
        f["ssns"] = {"taxpayer": "123-45-6789"}
        f["dependents"][0]["ssn"] = "123-45-6780"
        f["w2s"][0]["ein"] = "12-3456789"
        docs = wb.entries(f)
        self.assertFalse(re.search(r"123-45|12-3456789", json.dumps(docs)))
        g = wb.to_facts(docs, f)
        self.assertEqual((g["ssns"], g["dependents"][0]["ssn"], g["w2s"][0]["ein"]), (f["ssns"], "123-45-6780", "12-3456789"))

    def test_an_edit_reaches_the_return(self):
        f, docs = family(), wb.entries(family())
        with tempfile.TemporaryDirectory() as d:
            before = wb.update(docs, d, f)["status"]
            docs["w2s-1"]["values"]["box2"] = "17500"
            after = wb.update(docs, d, f)["status"]
        self.assertEqual((before["returns"][0]["owed"], after["returns"][0]["refund"]), (2124, 376))
        self.assertNotEqual(before["fingerprint"], after["fingerprint"])

    def test_waits_for_checks_and_answers(self):
        f, docs = family(), wb.entries(family())
        docs["w2s-1"]["checked"] = False
        docs["w2s-9"] = {"section": "w2s", "order": 9, "values": {"employer": "Diner"}}
        with tempfile.TemporaryDirectory() as d:
            r = wb.update(docs, d, f)
        self.assertEqual([u["name"] for u in r["unchecked"]], ["Example Co"])
        self.assertIn({"entry": "Diner", "question": "Box 1: Wages"}, r["missing"])
        self.assertNotIn("status", r)

    def test_sections_switched_off_removed_and_cleared(self):
        f, docs = family(), wb.entries(family())
        docs["applies"]["values"]["hsa"] = False
        del docs["interest-1"], docs["itemized"]["values"]["cash"]
        docs["household"]["values"]["state"] = "TX"
        g = wb.to_facts(docs, f)
        self.assertFalse({"hsa", "interest", "california"} & set(g))
        self.assertNotIn("charitable_cash", g["itemized_facts"])
        f["ira"] = {"taxpayer": {"roth_basis_contributions": 30000}}               # no field for it: stays as Claude recorded it
        self.assertEqual(wb.to_facts(wb.entries(f), f)["ira"], f["ira"])

    def test_box_12_and_database_listing(self):
        q = {"type": "codes"}
        self.assertEqual(wb._fact(q, "D 7000, w 12.50"), [{"code": "D", "amount": 7000}, {"code": "W", "amount": 12.5}])
        docs = wb.entries(family())
        lines = "\n".join(json.dumps({"id": k, "data": v, "version": 3}) for k, v in docs.items())
        self.assertEqual(wb.rows(lines), docs)
        self.assertEqual(wb.rows("[" + lines.replace("\n", ",") + "]"), docs)

    def test_new_page(self):
        for year in (2025, 2026):
            with tempfile.TemporaryDirectory() as d:
                r = wb.new({**family(), "businesses": [{}]}, d, None, year)
                page, writes = open(r["page"]).read(), json.load(open(r["writes"]))
            self.assertNotIn("{{", page)
            self.assertIn(f"Your {year} tax workbook", page)
            self.assertEqual("draft estimate" in page, year == 2026)
            self.assertEqual(writes[-1]["data"], {"items": ["self-employment"]})
            self.assertTrue(all(x["read"] == x["write"] == "owner" for x in r["capabilities"]["db"]["rules"]))

    def test_2026_estimate(self):
        f = family()
        with tempfile.TemporaryDirectory() as d:
            r = wb.update(wb.entries(f, None, 2026), d, f, 2026)
        self.assertEqual([x["name"] for x in r["status"]["returns"]], ["Federal estimate:"])
        self.assertGreater(r["status"]["returns"][0]["owed"] + r["status"]["returns"][0]["refund"], 0)


class Commands(unittest.TestCase):
    def test_fields_lists_every_section(self):
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["workbook", "fields"]), 0)
        self.assertEqual(len(out.getvalue().strip().splitlines()), len(wb.schema()["sections"]))


class Benefits(unittest.TestCase):
    """Form 1099-G boxes 1 and 4, Form SSA-1099 box 6 (Instructions for Schedule 1, line 7; for Form 1040, line 25b)."""
    def lines(self, **more):
        f = {"filing_status": "single", "taxpayer_date_of_birth": "1980-01-01", "wages_w2": 40000, "withholding_w2": 3000, **more}
        _, r, norm = cli.compute(f)
        return norm(r)["lines"]

    def test_unemployment(self):
        a, b = self.lines(), self.lines(unemployment=[{"payer": "EDD", "box1_compensation": 6000, "box4_withheld": 600}])
        self.assertEqual((float(b["8"]), float(b["11a"]) - float(a["11a"])), (6000, 6000))
        self.assertEqual(float(b["25b"]), 600)

    def test_social_security_withholding(self):
        b = self.lines(social_security_benefits=[12000], social_security_withheld=1200)
        self.assertEqual(float(b["25b"]), 1200)


if __name__ == "__main__":
    unittest.main()
