"""taxman review: form gaps, document tracing, packet read-back and the filing notes."""
import datetime, json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine")
sys.path.insert(0, ENGINE)
from agentman_taxman import cli, review as R

FIX = os.path.join(HERE, "..", "fixtures")
ANSWERED = {"principal_business": "Architectural services", "accounting_method": "cash", "made_1099_payments": False,
            "other_expenses_detail": [{"description": "Software", "amount": 6232}, {"description": "Continuing education", "amount": 4000}]}


def s12(**extra):
    fx = json.load(open(os.path.join(FIX, "ats-2025", "scenario-12.json")))
    f = json.loads(json.dumps(fx["facts"]))
    f.update(names={"taxpayer_first": "Sam", "taxpayer_last": "Gardenia"}, digital_assets=False)
    f["businesses"][0].update(extra.pop("business", {}))
    f.update(extra)
    return f


def run(facts, today=datetime.date(2026, 12, 7), pdf=False):
    _, r, norm = cli.compute(facts)
    res = norm(r)
    out = None
    if pdf:
        out = tempfile.mkdtemp()
        cli.fill(r, cli.from_w2s(facts), out)
    return R.review(facts, res, out, today=today), res


def kinds(rv, kind):
    return [i for i in rv["items"] if i["kind"] == kind]


class ReviewTests(unittest.TestCase):
    def test_unanswered_schedule_c_and_home_boxes_are_asked(self):
        rv, _ = run(s12())
        self.assertFalse(rv["ready_to_file"])
        facts = {i.get("fact") for i in kinds(rv, "ask")}
        self.assertTrue({"main_home_in_us", "businesses[0].principal_business", "businesses[0].accounting_method",
                         "businesses[0].made_1099_payments", "businesses[0].other_expenses_detail", "prior_year.tax, prior_year.agi"} <= facts, facts)
        self.assertEqual(kinds(rv, "fix"), [])
        self.assertEqual(rv["summary"]["amount_owed"], 6430)

    def test_answered_return_is_ready(self):
        rv, _ = run(s12(main_home_in_us=True, prior_year={"tax": 21000, "agi": 120000}, business=ANSWERED))
        self.assertEqual(kinds(rv, "ask") + kinds(rv, "fix"), [])
        self.assertTrue(rv["ready_to_file"])
        self.assertTrue(kinds(rv, "write_in"))            # SSNs and address are still the person's to write in
        self.assertTrue(all(t["ok"] for t in rv["traced"]))

    def test_penalty_is_explained_when_it_applies(self):
        rv, res = run(s12(main_home_in_us=True, prior_year={"tax": 21000, "agi": 120000}, business=ANSWERED))
        self.assertEqual(res["lines"]["38"], 410)
        note = " ".join(i["message"] for i in kinds(rv, "note") if i["area"] == "Form 2210")
        self.assertIn("$410 estimated-tax penalty", note)
        self.assertIn("$18,787 required", note)
        self.assertIn("prior-year exception doesn't apply", note)
        self.assertIn("isn't in the packet", note)
        self.assertFalse(any(i["area"] == "Form 2210" for i in kinds(rv, "ask")))

    def test_other_expense_rows_must_add_up(self):
        bad = dict(ANSWERED, other_expenses_detail=[{"description": "Software", "amount": 6000}])
        rv, _ = run(s12(main_home_in_us=True, business=bad))
        self.assertTrue(any("add up to $6,000" in i["message"] for i in kinds(rv, "fix")))

    def test_made_1099_payments_asks_whether_they_were_filed(self):
        rv, _ = run(s12(business=dict(ANSWERED, made_1099_payments=True)))
        self.assertIn("businesses[0].filed_required_1099s", {i.get("fact") for i in kinds(rv, "ask")})

    def test_figure_that_does_not_trace_to_documents_is_a_fix(self):
        f = s12()
        _, r, norm = cli.compute(f)
        res = norm(r)
        res["lines"]["25a"] = 0          # as if the W-2 withholding had been lost
        rv = R.review(f, res, None, today=datetime.date(2026, 3, 1))
        self.assertTrue(any(i["area"] == "Form 1040 line 25a" for i in kinds(rv, "fix")))

    def test_packet_prints_what_was_computed(self):
        rv, _ = run(s12(), pdf=True)
        self.assertGreater(rv["packet_readback"]["lines_checked"], 40)
        self.assertEqual(rv["packet_readback"]["mismatches"], [])

    def test_deadline_notes(self):
        late, _ = run(s12(), today=datetime.date(2026, 12, 7))
        self.assertIn("late-filing", " ".join(i["message"] for i in kinds(late, "note")))
        early, _ = run(s12(), today=datetime.date(2026, 3, 1))
        self.assertIn("Due April 15, 2026", " ".join(i["message"] for i in kinds(early, "note")))
        fx = json.load(open(os.path.join(FIX, "ats-2025", "scenario-13.json")))
        refund, _ = run(dict(fx["facts"], digital_assets=False), today=datetime.date(2026, 12, 7))
        self.assertIn("April 15, 2029", " ".join(i["message"] for i in kinds(refund, "note")))

    def test_no_schedule_c_questions_without_a_business(self):
        f = json.load(open(os.path.join(FIX, "households-2025", "hoh-wages.json")))["facts"]
        rv, _ = run(dict(f, digital_assets=False, main_home_in_us=True))
        self.assertFalse([i for i in rv["items"] if i["area"].startswith("Schedule C")])
        self.assertEqual(kinds(rv, "fix"), [])

    def test_missing_digital_assets_is_a_question_not_a_fix(self):
        f = json.load(open(os.path.join(FIX, "households-2025", "hoh-wages.json")))["facts"]
        rv, _ = run(f)
        self.assertEqual(kinds(rv, "fix"), [])
        self.assertIn("digital_assets", {i.get("fact") for i in kinds(rv, "ask")})
        self.assertFalse(rv["ready_to_file"])

    def test_misspelled_key_is_a_fix(self):
        rv, _ = run(s12(digtal_assets=False))
        self.assertTrue(any("'digtal_assets'" in i["message"] for i in kinds(rv, "fix")))

    def test_same_question_from_several_forms_is_asked_once(self):
        f = s12()
        f["businesses"][0].pop("materially_participates")
        f["businesses"][0]["health_insurance"].pop("months_employer_plan_available")
        rv, _ = run(f)
        mp = [i for i in rv["items"] if "materially_participates" in str(i.get("fact")) or i.get("fact") == "material_participation"]
        self.assertEqual(len(mp), 1, mp)
        self.assertIn("net investment income", mp[0]["message"])
        self.assertIn("Schedule C line G", mp[0]["message"])
        self.assertEqual(kinds(rv, "fix"), [])

    def test_open_question_names_the_figure_it_assumes(self):
        f = s12()
        f["businesses"][0]["health_insurance"].pop("months_employer_plan_available")
        rv, _ = run(f)
        q = next(i for i in kinds(rv, "ask") if i.get("fact") == "employer_plan")
        self.assertTrue(q["changes_tax"])
        self.assertIn("deducts $1,000 of self-employed health insurance on Schedule 1 line 17", q["assumed"])

    def test_checklist_has_no_internal_labels(self):
        rv, _ = run(s12())
        self.assertNotIn("write_in", " ".join(rv["checklist"]))

    def test_every_benchmark_return_traces_to_its_documents(self):
        _, snapshot = cli._harness()
        bad, n = [], 0
        for p in snapshot.fixtures():
            fx = json.load(open(p))
            _, r, norm = cli.compute(fx)
            for t in R.trace(cli.from_w2s(fx["facts"]), norm(r)):
                n += 1
                if not t["ok"]:
                    bad.append((os.path.basename(p), t["line"]))
        self.assertGreater(n, 150)
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()


class Form2210PacketTests(unittest.TestCase):
    def test_2210_kept_out_of_the_packet_when_not_filed(self):
        f = s12(main_home_in_us=True, prior_year={"tax": 21000, "agi": 120000}, business=ANSWERED)
        _, r, norm = cli.compute(f)
        self.assertFalse(norm(r)["form_2210"]["file_form_2210"])
        out = tempfile.mkdtemp()
        o = cli.fill(r, cli.from_w2s(f), out)
        self.assertFalse(any("form_2210" in p for p in o["files"]))
        self.assertEqual([os.path.basename(p) for p in o["records"]], ["return-form_2210-keep-with-records.pdf"])
        rv = R.review(f, norm(r), out, today=datetime.date(2026, 12, 7))
        note = " ".join(i["message"] for i in kinds(rv, "note") if i["area"] == "Form 2210")
        self.assertIn("keep-with-records.pdf", note)
        self.assertEqual(rv["packet_readback"]["mismatches"], [])


class TryIrsTests(unittest.TestCase):
    def test_scenarios_match_or_are_documented(self):
        got = {n: cli.try_irs(n) for n in ("8", "12", "13")}
        self.assertEqual([got[n]["unexplained"] for n in got], [[], [], []])
        self.assertEqual([(got[n]["matching"], got[n]["documented_differences"]) for n in ("8", "12", "13")], [(18, 0), (12, 8), (8, 6)])
        self.assertTrue(all("hand-worked" in r["status"] for r in got["8"]["lines"]))
        line37 = next(r for r in got["12"]["lines"] if r["line"] == "37")
        self.assertEqual((line37["taxman"], line37["irs_test_return"], line37["status"]), (6430, 6310, "differs from the IRS test return, reason documented"))

    def test_every_line_is_named_and_totals_are_shown(self):
        t = cli.try_irs("13")
        self.assertTrue(all(r["name"] for r in t["lines"]), [r["line"] for r in t["lines"] if not r["name"]])
        self.assertEqual((t["taxman_totals"]["refund"], t["taxman_totals"]["total_tax"]), (609, 0))
        for n in ("8", "12"):
            self.assertTrue(all(r["name"] for r in cli.try_irs(n)["lines"]))

    def test_other_software_is_listed(self):
        tt = cli.try_irs("12")["other_software"]["turbotax_2025_desktop"]
        self.assertEqual((tt["13a"], tt["37"]), (4666, 6354))
        self.assertIn("QBI", tt["_why"])

    def test_review_runs_on_the_written_facts_as_a_test_return(self):
        out = tempfile.mkdtemp()
        t = cli.try_irs("12", out)
        self.assertFalse([w for w in cli.check(json.load(open(t["facts"]))) if w.startswith("'")])
        rv = cli.review_return(t["facts"], out, today=datetime.date(2026, 12, 8))
        self.assertEqual(rv["counts"]["fix"], 0)
        self.assertEqual(rv["summary"]["amount_owed"], 6430)
        self.assertFalse([i for i in rv["items"] if i["area"] == "deadline"])
        self.assertTrue(any("do not file" in i["message"] for i in rv["items"] if i["area"] == "test return"))
        self.assertEqual(len(rv["checklist"]), 1)
        self.assertNotIn("irs.gov/payments", json.dumps(rv))

    def test_unknown_scenario_is_refused(self):
        with self.assertRaises(SystemExit):
            cli.try_irs("5")
