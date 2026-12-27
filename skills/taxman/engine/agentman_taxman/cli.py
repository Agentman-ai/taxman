"""taxman workbook | prepare | estimate | review | compare | convert | check | try-irs | questions | examples | verify | version

  taxman workbook new [facts.json] [--sources sources.json] [--year 2025|2026] [--out DIR]
      The tax workbook: a private page that keeps the person's answers and lets them add documents and fix figures.
      Writes DIR/index.html (the page), DIR/entries.json (what to load into its database) and DIR/facts.json.
  taxman workbook fields [--year 2025|2026]     the page's sections and fields, for adding an entry yourself
  taxman workbook update entries.json [--facts facts.json] [--year 2025|2026] [--pdf] [--out DIR]
      Reads the page's entries back, writes DIR/facts.json, prepares the return (2025) or the estimate (2026), and prints
      the result to save on the page. Stops first if a form is unconfirmed or an answer is missing.

  taxman estimate facts.json [--out DIR]
      Tax year 2026 DRAFT: an estimate for planning, not a return. Uses the 2026 tax rules (Rev. Proc. 2025-32,
      the One Big Beautiful Bill Act changes) checked against the IRS 2026 draft forms. No PDFs. Writes DIR/estimate.json
      with the Form 1040 lines (2026 draft numbering), what's left to pay by January 15, 2027, and anything not covered.

  taxman questions             every question the skills ask, by skill (the intake checklist)
  taxman examples [KEY]        fact keys in use; with KEY, how benchmarked returns fill it in
  taxman check facts.json      warns about keys no benchmarked return uses (typos are otherwise ignored)

  taxman prepare facts.json [--out DIR] [--no-pdf]
      Computes the return from a facts file and writes DIR/result.json and, unless --no-pdf,
      DIR/return-packet.pdf (official IRS PDFs, filled and flattened) plus one PDF per form.
  taxman review facts.json [--out DIR]
      After prepare: checks the return before it's filed (form boxes still unanswered, figures that don't
      trace back to the documents, what the PDFs print) and writes DIR/review.json. Exit code 0 means
      nothing is left to fix or ask; 1 means read the items.
  taxman compare facts.json filed.json [--out DIR]
      Cross-checks a return that was already filed or prepared by someone else: its own arithmetic, its figures
      against your documents, and against Taxman's computation from the same documents. Writes DIR/compare.json
      with each difference as a question for the preparer. Exit code 0 means no differences.
  taxman convert worksheet.json [--year 2025]
      Expat helpers: calendar-year pay from a foreign tax year (payslip year-to-date figures), foreign-currency
      amounts and foreign tax in dollars, and foreign-currency share lots as Schedule D sales. Prints the results.
  taxman try-irs [8|12|13] [--out DIR]
      Runs one of the IRS's own e-file test returns (fictitious taxpayers; default 12) and compares each
      Form 1040 line with the IRS test return, explaining every documented difference. With --out, also
      writes the filled packet.
  taxman verify
      Reruns the 133 benchmark returns (IRS ATS scenarios and test households) and every state
      skill's test households, and checks each result against the hashes frozen with this release. Exit code 0 means this install
      computes exactly what was benchmarked.
"""
import hashlib, json, os, re, sys
from . import TAX_YEARS, DRAFT_YEARS

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "skills")
HARNESS = os.path.join(SKILLS, "tax-benchmark", "harness")
FILLER = os.path.join(SKILLS, "irs-pdf-output", "calc")


def _harness():
    if HARNESS not in sys.path:
        sys.path.insert(0, HARNESS)
    import pipeline, snapshot
    return pipeline, snapshot


IDENTITY_PATHS = {"names", "names.taxpayer_first", "names.taxpayer_last", "names.spouse_first", "names.spouse_last",
                  "ssns", "ssns.taxpayer", "ssns.spouse", "address", "address.street", "address.apt", "address.city",
                  "address.state", "address.zip", "dependents[].ssn", "dependents[].first_name", "dependents[].last_name", "digital_assets",
                  "main_home_in_us", "businesses[].principal_business", "businesses[].accounting_method", "businesses[].ein",
                  "businesses[].made_1099_payments", "businesses[].filed_required_1099s", "businesses[].other_expenses_detail",
                  "businesses[].other_expenses_detail[]", "businesses[].other_expenses_detail[].description",
                  "businesses[].other_expenses_detail[].amount",
                  "_test_scenario"}
W2_PATHS = {"w2s", "w2s[]", "w2s[].person", "w2s[].employer", "w2s[].box1", "w2s[].box2", "w2s[].box3", "w2s[].box4",
            "w2s[].box5", "w2s[].box6", "w2s[].box12", "w2s[].box12[]", "w2s[].box12[].code", "w2s[].box12[].amount", "w2s[].box14b",
            "w2s[].box15_state", "w2s[].box16_state_wages", "w2s[].box17_state_tax", "w2s[].ein"}
# Facts the tax workbook asks for (workbook/questions.json) that no benchmark return happens to use.
W2_PATHS |= {"unemployment", "unemployment[]", *(f"unemployment[].{k}" for k in ("payer", "owner", "box1_compensation", "box4_withheld")), "social_security_withheld",
             "dependents[].id_type", "car_loan_interest", "qualified_tips", "qualified_overtime", "tips_occupation_listed", "prior_year_overpayment_applied",
             "interest[].box4_withheld", "dividends[].box4_withheld", "dividends[].box5_section_199a", "sales[].digital_asset",
             "ira.spouse.covered_by_workplace_plan", "ira.spouse.roth_contributions"}
# State returns (skills/state-returns registry: ca-540, ny-it201): read only by the state skills, never by the federal engine.
W2_PATHS |= {"forms_1099r[].payer_ein", "w2s[].box18_local_wages", "w2s[].box19_local_tax", "w2s[].box20_locality"}
_SC = None


def state_common():
    global _SC
    if _SC is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("state_common", os.path.join(SKILLS, "state-returns", "calc", "state_common.py"))
        _SC = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_SC)
    return _SC


def state_returns(facts):
    """The state returns that go with the federal one (a state block in the facts, or an address in that state)."""
    return state_common().states_for(facts)


def wants_california(facts):
    return any(s["state"] == "CA" for s in state_returns(facts))


def state_return(s, facts, result, out_dir, pdf=True, tax_year=2025, done=None):
    """One state's return, from the original facts (W-2 state boxes kept) and the federal result. `done` collects the
    returns already prepared, by state, for a state that credits tax paid to another (New Jersey and New York)."""
    SC = state_common()
    res = SC.run_state(s, facts, result, tax_year, done)
    if done is not None:
        done[s["state"]] = res
    _, snapshot = _harness()
    path = os.path.join(out_dir, f"result-{s['stem']}.json")
    with open(path, "w") as f:
        json.dump(snapshot.norm(res), f, indent=1, sort_keys=True)
    out = {"result": path, s["summary_key"]: res["summary"],
           "open_questions": [x["question"] for x in res["open_items"]], "out_of_scope": res["out_of_scope"], "notes": res["notes"]}
    if pdf:
        out["packet"] = SC.load_module(s["skill"], s["filler"]).fill(res, facts, tax_year, out_dir)["packet"]
    return out


def from_w2s(facts):
    """Expand a list of W-2s, as printed, into the engine's wage facts. Keys the facts already set are kept.
    w2s: [{person: taxpayer|spouse, employer, box1 wages, box2 federal withholding, box3 social security wages,
           box4 social security tax, box5 Medicare wages, box6 Medicare tax, box12: [{code, amount}], box14b (2026: tipped
           occupation code), box13_statutory (enter box 1 as that business's gross_receipts with statutory_employee)}]. Box 12 codes TP and TT give qualified_tips and qualified_overtime unless those facts are set."""
    rows = facts.get("w2s")
    if not rows:
        return facts
    f = {k: v for k, v in facts.items() if k != "w2s"}
    # Statutory employee (box 13 checked): box 1 goes on Schedule C line 1, not Form 1040 line 1a; withholding and
    # social security / Medicare wages still count (Form 1040 instructions, line 1a; Instructions for Schedule C, line 1)
    n = lambda r, b: float(r.get(b) or 0) if not (b == "box1" and r.get("box13_statutory")) else 0.0
    by = lambda b: {p: sum(n(r, b) for r in rows if r.get("person", "taxpayer") == p) for p in ("taxpayer", "spouse")}
    clean = lambda d: {k: (int(v) if v == int(v) else v) for k, v in d.items() if v or k == "taxpayer"}
    total = lambda b: (lambda t: int(t) if t == int(t) else t)(sum(n(r, b) for r in rows))
    derived = {"wages_w2": total("box1"), "withholding_w2": total("box2"),
               "social_security_wages": clean(by("box3")), "medicare_wages": clean(by("box5")),
               "medicare_tax_withheld": total("box6"), "ss_medicare_withheld": total("box4") + total("box6"),
               "withholding_by_employer": {p: [{"employer": r.get("employer") or f"employer {i + 1}", "social_security_withheld": n(r, "box4")}
                                               for i, r in enumerate(rows) if r.get("person", "taxpayer") == p] for p in ("taxpayer", "spouse")}}
    if f.get("filing_status") == "mfj":
        w = by("box1"); derived.update(wages_taxpayer=clean(w)["taxpayer"], wages_spouse=w["spouse"])
    # 2026 Form W-2: box 12 code TP (cash tips reported to the employer) with the Treasury tipped occupation code in
    # box 14b, and code TT (qualified overtime premium) feed Schedule 1-A (Instructions for Forms W-2 and W-3 (2026)).
    code = lambda cd: sum(float(x.get("amount") or 0) for r in rows for x in (r.get("box12") or []) if str(x.get("code", "")).upper() == cd)
    tp, tt = code("TP"), code("TT")
    if tp:
        derived["qualified_tips"] = int(tp) if tp == int(tp) else tp
        derived["tips_occupation_listed"] = all(str(r.get("box14b") or "").strip() for r in rows
                                                if any(str(x.get("code", "")).upper() == "TP" for x in (r.get("box12") or [])))
    if tt:
        derived["qualified_overtime"] = int(tt) if tt == int(tt) else tt
    derived["withholding_by_employer"] = {p: v for p, v in derived["withholding_by_employer"].items() if v}
    for k, v in derived.items():
        f.setdefault(k, v)
    return f


def compute(facts, tax_year=2025):
    """facts: the facts dict (see the taxman-intake skill), or a full fixture {tax_year, facts}."""
    fx = dict(facts) if "facts" in facts else {"tax_year": tax_year, "facts": facts}
    fx["facts"] = from_w2s(fx["facts"])
    if fx["tax_year"] not in TAX_YEARS:
        raise ValueError(f"tax year {fx['tax_year']} is not supported by this release ({', '.join(map(str, TAX_YEARS))} only)")
    pipeline, snapshot = _harness()
    return fx, pipeline.run(fx), snapshot.norm


def fill(result, facts, out_dir, stem="return"):
    if FILLER not in sys.path:
        sys.path.insert(0, FILLER)
    import fill_pdf
    return fill_pdf.fill_return(result, facts, 2025, out_dir, stem)


def prepare(path, out_dir="taxman-out", pdf=True):
    facts = json.load(open(path))
    if facts.get("tax_year") in DRAFT_YEARS:
        raise SystemExit(f"Tax year {facts['tax_year']} is a draft: use `taxman estimate`. There are no final {facts['tax_year']} forms to file yet.")
    warnings = check(facts)
    fx, r, norm = compute(facts)
    os.makedirs(out_dir, exist_ok=True)
    res = norm(r)
    with open(os.path.join(out_dir, "result.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    summary = {"result": os.path.join(out_dir, "result.json"),
               "form_1040": {name: res["lines"].get(k) for k, name in (("11a", "adjusted_gross_income"), ("15", "taxable_income"), ("24", "total_tax"), ("33", "total_payments"), ("35a", "refund"), ("37", "amount_owed")) if k in res["lines"]},
               "out_of_scope": res.get("refer") or res.get("out_of_scope") or [],
               "facts_warnings": warnings}
    from .review import form_gaps
    summary["form_gaps"] = form_gaps(fx["facts"], res)
    if pdf:
        o = fill(r, fx["facts"], out_dir)
        summary.update(packet=o["packet"], skipped=o["skipped"])
        if o.get("records"):
            summary["keep_with_records"] = o["records"]   # filled, but not filed: kept outside the packet
        with open(os.path.join(out_dir, "skipped.json"), "w") as f:
            json.dump(o["skipped"], f, indent=1)
    done = {}
    for st in state_returns(facts.get("facts", facts)):
        summary[st["facts_key"]] = state_return(st, facts.get("facts", facts), r, out_dir, pdf, done=done)
    summary["next"] = "Run `taxman review` on the same facts file and output folder before giving the packet to the person."
    return summary


DRAFT_LABEL = "2026 DRAFT, ESTIMATE ONLY. Not a tax return and not tax advice. Built on the 2026 tax rules and the IRS 2026 draft forms as of December 2026; final forms may change."
# Facts that need a form not in the 2026 draft (evals/2026/RULES-2026.md): the estimate leaves them out and says so.
NOT_IN_2026 = {}   # every form now has 2026 draft rules (4684, 5695, 8835 and Schedule J added in 2026.0.11)
# 2026 rules the estimate can't check from the facts: said whenever the fact is present (2026 draft forms and instructions).
NOTES_2026 = {"businesses": "2026: qualified production property (OBBBA's 100% allowance for new nonresidential production buildings, Form 4562 line 14d) isn't built; a building marked qualified_production_property is listed as not covered."}
SUMMARY_2026 = (("11a", "adjusted_gross_income"), ("12e", "standard_or_itemized_deduction"), ("12f", "charitable_deduction_non_itemizers"),
                ("13a", "schedule_1a_deductions"), ("13b", "qualified_business_income_deduction"), ("15", "taxable_income"),
                ("16", "tax"), ("19", "child_tax_credit"), ("24a", "total_tax"), ("25d", "withholding"), ("26", "estimated_payments"),
                ("33", "total_payments"), ("34", "overpaid"), ("37", "amount_owed"))


def _shift_years(v, by=1):
    """Question and note text in the skills names the 2025 filing year; for a 2026 estimate move those years on by one.
    Form and guidance numbers (Rev. Proc. 2025-32, Notice 2026-10, Form 1040 (2025)) are left alone."""
    if isinstance(v, str):
        def f(m):
            pre = v[max(0, m.start() - 12):m.start()]
            if re.search(r"(Proc\.|Notice|Rul\.|Announcement|P\.L\.|No\.)\s*$", pre) or v[m.end():m.end() + 1] == "-":
                return m.group(0)
            return str(int(m.group(0)) + by)
        return re.sub(r"(?<![\w.$])(2024|2025|2026)(?![\w])", f, v)
    if isinstance(v, list):
        return [_shift_years(x, by) for x in v]
    if isinstance(v, dict):
        return {k: _shift_years(x, by) for k, x in v.items()}
    return v


def estimate(path, out_dir="taxman-out"):
    """Tax year 2026 draft estimate: the full engine on the 2026 rules, no PDFs."""
    facts = json.load(open(path))
    year = facts.get("tax_year", 2026)
    if year not in DRAFT_YEARS:
        raise SystemExit(f"`taxman estimate` is for {', '.join(map(str, DRAFT_YEARS))}; for {year} use `taxman prepare`.")
    facts = {k: v for k, v in facts.items() if k != "tax_year"}
    left_out = [{"item": k, "why": why} for k, why in NOT_IN_2026.items() if facts.get(k)]
    run_facts = {k: v for k, v in facts.items() if k not in NOT_IN_2026}
    warnings = check(run_facts)
    fx, r, norm = compute(run_facts, year)
    res = norm(r)
    L, V = res["lines"], res.get("values") or {}
    out = {"label": DRAFT_LABEL, "tax_year": year,
           "form_1040_2026_draft": {name: _num(L[k]) for k, name in SUMMARY_2026 if k in L},
           "deduction_used": res.get("deduction_used"),
           "not_in_estimate": left_out + _shift_years(res.get("refer_out") or []),
           "notes": _shift_years(res.get("notes") or []),
           "facts_warnings": warnings}
    out[f"pay_by_january_15_{year + 1}"] = _q4(facts, L, year)
    if res.get("fbar") or res.get("form_8938_test"):
        fb = res.get("fbar") or {}
        out["foreign_accounts"] = {"form_8938_required": bool(res.get("form_8938")), "form_8938_test": res.get("form_8938_test"),
                                   "fbar_required_for": [p for p in ("taxpayer", "spouse") if ((fb.get("by_person") or {}).get(p) or {}).get("required")],
                                   "fbar_due": fb.get("due"), "fbar_automatic_extension": fb.get("automatic_extension")}
    for k, note in NOTES_2026.items():
        if facts.get(k):
            out["notes"].append(note)
    for st in state_returns(facts.get("facts", facts)):
        out["notes"].append(f"{st['name']}: the {year} estimate is federal only. Taxman's {st['name']} return ({st['form']}) covers tax year 2025; {st['name']}'s {year} rules aren't built yet.")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "estimate.json"), "w") as f:
        json.dump({**out, "result": _shift_years(res)}, f, indent=1, sort_keys=True)
    out["result"] = os.path.join(out_dir, "estimate.json")
    return out


def _num(v):
    """Engine values can be Decimal strings such as "4E+2"; show plain numbers."""
    try:
        f = float(v)
        return int(f) if f == int(f) else round(f, 2)
    except (TypeError, ValueError):
        return v


def _q4(facts, L, year=2026):
    """What still has to be paid by January 15 of the next year to reach the required annual payment (IRC 6654(d)): the
    smaller of the current-year share of this year's tax or the prior-year share of last year's tax, with the amounts
    and AGI thresholds from the form-2210 rules for the year. This year's tax is line 24a less refundable credits
    (lines 27a-31). Payments made late in the year can still leave a penalty for earlier quarters; the annualized
    method (Form 2210 Schedule AI) isn't built."""
    import json as _j
    c = _j.load(open(os.path.join(SKILLS, "form-2210", "rules", str(year), "constants.json")))
    n = lambda k: float(L.get(k) or 0)
    tax = n("24a") - sum(n(k) for k in ("27a", "28", "29", "30", "31"))
    paid = n("25d") + n("26")
    py = facts.get("prior_year") or {}
    cur = float(c["current_year_share"]["value"])
    options = {f"{round(cur * 100)}_percent_of_{year}_tax": round(cur * max(0, tax))}
    if py.get("tax") is not None:
        pys = c["prior_year_share"]
        hi = (py.get("agi") or 0) > pys["high_income_agi"]["by_filing_status"][facts.get("filing_status", "single")]
        share = float(pys["high_income_value"] if hi else pys["value"])
        options[f"{round(share * 100)}_percent_of_{year - 1}_tax"] = round(share * py["tax"])
    need = min(options.values())
    left = max(0, round(need - paid))
    return {"required_annual_payment": need, "ways_to_figure_it": options, "paid_or_withheld_so_far": round(paid),
            "still_to_pay": left, "no_penalty_if_total_tax_after_withholding_under": c["minimum_owed"]["value"],
            "note": (f"Without your {year - 1} tax (prior_year.tax) only the current-year test is used; the {year - 1} test is often lower."
                     if py.get("tax") is None else "Uses the smaller of the two tests.")
                    + " Raising withholding in December also counts, and it is treated as paid evenly through the year."}


LINE_NAMES = {"1a": "W-2 wages", "1z": "Total wages", "2b": "Taxable interest", "3b": "Ordinary dividends",
              "4a": "IRA distributions", "4b": "IRA distributions, taxable", "5a": "Pensions and annuities", "5b": "Pensions, taxable",
              "6a": "Social Security benefits", "6b": "Social Security, taxable", "7": "Capital gain or loss", "7a": "Capital gain or loss",
              "8": "Other income (Schedule 1)", "9": "Total income", "10": "Adjustments to income (Schedule 1)",
              "11a": "Adjusted gross income", "11b": "Adjusted gross income (page 2)", "12e": "Standard or itemized deduction",
              "13a": "Qualified business income deduction", "13b": "Schedule 1-A deductions", "14": "Total deductions",
              "15": "Taxable income", "16": "Tax", "17": "Schedule 2, line 3", "18": "Tax plus Schedule 2 line 3",
              "19": "Child tax credit / credit for other dependents", "20": "Other credits (Schedule 3)", "21": "Total credits",
              "22": "Tax after credits", "23": "Other taxes (Schedule 2)", "24": "Total tax", "25a": "Withholding from W-2s",
              "25b": "Withholding from 1099s", "25d": "Total withholding", "26": "Estimated tax payments", "27a": "Earned income credit",
              "28": "Additional child tax credit", "33": "Total payments", "34": "Overpaid", "35a": "Refund",
              "37": "Amount you owe", "38": "Estimated tax penalty"}


DIFFERS = "differs from the IRS test return, reason documented"


def try_irs(scenario="12", out_dir=None):
    """An IRS ATS scenario, line by line against the IRS test return, with the documented differences."""
    _, snapshot = _harness()
    path = os.path.join(snapshot.FIX, "ats-2025", f"scenario-{int(scenario):02d}.json")
    if not os.path.exists(path):
        raise SystemExit(f"no IRS test scenario {scenario}: choose 8, 12 or 13")
    fx = json.load(open(path))
    _, r, norm = compute(fx)
    res = norm(r)
    disputed = fx.get("disputed") or {}
    rows, unexplained = [], []
    for ln, irs in (fx.get("expected_form_1040") or {}).items():
        got = res["lines"].get(ln)
        ours = (disputed.get(ln) or {}).get("ours", irs)
        same = lambda x, y: x is not None and y is not None and abs(float(x) - float(y)) < 0.01
        blank = str(fx.get("answer_key") or "").startswith("None")   # scenario 8: the IRS left every line blank
        status = ("matches the hand-worked value (the IRS left this line blank)" if blank else "matches the IRS test return") if same(got, irs) else (DIFFERS if same(got, ours) else "UNEXPLAINED")
        rows.append({"line": ln, "name": LINE_NAMES.get(ln, ""), "taxman": got, "irs_test_return": irs, "status": status})
        if status == "UNEXPLAINED":
            unexplained.append(ln)
    t = {"scenario": fx["id"], "source": fx["source"].get("url"), "answer_key": fx.get("answer_key") or "the IRS test return",
         "lines": rows, "matching": sum(1 for x in rows if x["status"].startswith("matches")),
         "documented_differences": sum(1 for x in rows if x["status"] == DIFFERS),
         "why_they_differ": disputed.get("_why"), "unexplained": unexplained,
         # Taxman's own bottom line, shown whether or not the IRS answer key prints these lines
         "taxman_totals": {"adjusted_gross_income": res["lines"].get("11a"), "taxable_income": res["lines"].get("15"),
                           "total_tax": res["lines"].get("24"), "total_payments": res["lines"].get("33"),
                           "refund": res["lines"].get("35a") or 0, "amount_owed": res["lines"].get("37") or 0}}
    # Other software that was given the same inputs (for example TurboTax), with what it printed and why it differs
    t["other_software"] = {k: v for k, v in (fx.get("commercial_software") or {}).items() if isinstance(v, dict)}
    if out_dir:
        o = fill(r, fx["facts"], out_dir)
        t["packet"] = o["packet"]
        # The facts, marked as a test return, so `taxman review` runs on them directly
        facts = dict(fx["facts"], _test_scenario=int(scenario))
        t["facts"] = os.path.join(out_dir, "facts.json")
        with open(t["facts"], "w") as f:
            json.dump(facts, f, indent=1)
    return t


def review_return(path, out_dir="taxman-out", today=None):
    """Recompute from the facts (so the review never reads a stale result) and check the packet in out_dir."""
    from .review import review
    facts = json.load(open(path))
    if facts.get("tax_year") in DRAFT_YEARS:
        raise SystemExit(f"Tax year {facts['tax_year']} is a draft estimate; there is no return to review yet.")
    fx, r, norm = compute(facts)
    res = norm(r)
    sk = os.path.join(out_dir, "skipped.json")
    skipped = json.load(open(sk)) if os.path.exists(sk) else []
    rv = review(facts, res, out_dir if os.path.isdir(out_dir) else None, today=today, skipped=skipped)
    ff = facts.get("facts", facts)
    done = {}
    for st in state_returns(ff):
        mod = state_common().load_module(st["skill"], st["module"])
        sr = done[st["state"]] = state_common().run_state(st, ff, r, 2025, done)
        rv[st["facts_key"]] = {
            "ready_to_file": not sr["open_items"] and not sr["out_of_scope"], "summary": sr["summary"],
            "ask": [x["question"] for x in sr["open_items"]], "not_covered": sr["out_of_scope"], "notes": sr["notes"],
            "checklist": mod.review_checklist(sr, ff)}
        rv["ready_to_file"] = rv["ready_to_file"] and rv[st["facts_key"]]["ready_to_file"]
    if os.path.isdir(out_dir):
        with open(os.path.join(out_dir, "review.json"), "w") as f:
            json.dump(rv, f, indent=1)
    return rv


def verify(quiet=False):
    pipeline, snapshot = _harness()
    want = snapshot.frozen_hashes()
    bad = []
    for p in snapshot.fixtures():
        fx, r = snapshot.run_one(p)
        s = json.dumps(snapshot.norm(r), indent=1, sort_keys=True) + "\n"
        key = os.path.relpath(snapshot.expected_path(p), snapshot.FIX)
        if not hashlib.sha256(s.encode()).hexdigest().startswith(want.get(key, "-")):
            bad.append(key)
    import states
    got = states.compute(from_w2s, state_common())
    sbad = states.changed(got)
    if not quiet:
        # The connector's start_tax_return quotes the first line: keep its wording.
        print(f"{len(snapshot.fixtures())} benchmark returns, {len(bad)} differ" + ("" if not bad else ": " + ", ".join(bad)))
        print(f"{len(got)} state returns, {len(sbad)} differ" + ("" if not sbad else ": " + ", ".join(sbad)))
    return not bad and not sbad


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 0
    if a[0] == "version":
        from . import __version__; print(__version__); return 0
    if a[0] == "review":
        out = a[a.index("--out") + 1] if "--out" in a else "taxman-out"
        rv = review_return(a[1], out); print(json.dumps(rv, indent=1)); return 0 if rv["ready_to_file"] else 1
    if a[0] == "workbook":
        from . import workbook as wb
        opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
        read = lambda p: json.load(open(p)) if p else None
        out, year = opt("--out", "taxman-workbook"), int(opt("--year", 0)) or None
        file = a[2] if len(a) > 2 and not a[2].startswith("--") else None
        if a[1:2] == ["new"]:
            print(json.dumps(wb.new(read(file or opt("--facts")) or {}, out, read(opt("--sources")), year), indent=1)); return 0
        if a[1:2] == ["update"] and file:
            r = wb.update(wb.rows(open(file, encoding="utf-8").read()), out, read(opt("--facts")), year, "--pdf" in a)
            print(json.dumps(r, indent=1)); return 0 if "status" in r else 1
        if a[1:2] == ["fields"]:
            q = wb.schema(year or 2025)
            print("\n".join(f"{s['id']} ({'one entry per ' + s['one'] if s.get('repeat') else 'one entry'}; gate {s.get('gate', 'none')}): "
                            + "; ".join(f"{x['id']}={x['label']} [{'|'.join(o[0] for o in x['options']) if x.get('options') and len(x['options']) < 20 else x['type']}]" for x in s["fields"])
                            for s in q["sections"])); return 0
        print(__doc__); return 2
    if a[0] == "verify":
        return 0 if verify() else 1
    if a[0] == "convert":
        sys.path.insert(0, os.path.join(SKILLS, "foreign-currency", "calc"))
        import foreign_currency
        year = int(a[a.index("--year") + 1]) if "--year" in a else 2025
        rv = foreign_currency.run(json.load(open(a[1])), year)
        print(json.dumps(rv, indent=1)); return 0 if not rv["open_items"] else 1
    if a[0] == "compare":
        from .crosscheck import compare
        out = a[a.index("--out") + 1] if "--out" in a else "taxman-out"
        rv = compare(from_w2s(json.load(open(a[1]))), json.load(open(a[2])), compute)
        os.makedirs(out, exist_ok=True)
        json.dump(rv, open(os.path.join(out, "compare.json"), "w"), indent=1)
        print(json.dumps(rv, indent=1)); return 0 if not rv["questions"] else 1
    if a[0] == "try-irs":
        n = next((x for x in a[1:] if x.isdigit()), "12")
        out = a[a.index("--out") + 1] if "--out" in a else None
        t = try_irs(n, out); print(json.dumps(t, indent=1)); return 0 if not t["unexplained"] else 1
    if a[0] == "check":
        w = check(json.load(open(a[1]))); print(json.dumps(w, indent=1)); return 1 if w else 0
    if a[0] == "questions":
        print(json.dumps(questions(), indent=1)); return 0
    if a[0] == "examples":
        if len(a) == 1:
            print(json.dumps(sorted(k for k in known_paths() if "." not in k and "[" not in k), indent=1)); return 0
        print(json.dumps(examples(a[1]), indent=1)); return 0
    if a[0] == "estimate":
        out = a[a.index("--out") + 1] if "--out" in a else "taxman-out"
        print(json.dumps(estimate(a[1], out), indent=1)); return 0
    if a[0] == "prepare":
        out = a[a.index("--out") + 1] if "--out" in a else "taxman-out"
        print(json.dumps(prepare(a[1], out, "--no-pdf" not in a), indent=1)); return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())


# ---- intake helpers -------------------------------------------------------------------------
def _paths(v, pre=""):
    """Every key path in a facts value: a.b, rows of a list as a[].b."""
    out = set()
    if isinstance(v, dict):
        for k, x in v.items():
            p = f"{pre}.{k}" if pre else k
            out.add(p)
            out |= _paths(x, p)
    elif isinstance(v, list):
        for x in v:
            out |= _paths(x, pre + "[]")
    return out


def _fixture_facts():
    _, snapshot = _harness()
    for p in snapshot.fixtures():
        yield os.path.basename(p)[:-5], json.load(open(p))["facts"]


# Facts only the 2026 rules read (no 2025 benchmark return uses them).
FACTS_2026 = {"nonitemizer_charitable_cash", "itemized_facts.medical_miles_after_june_30", "businesses[].business_miles_after_june_30",
              "businesses[].business_miles", "prior_year", "prior_year.tax", "prior_year.agi", "itemized_facts.gambling_losses",
              "itemized_facts.gambling_winnings", "itemized_facts.mortgage_insurance_premiums", "itemized_facts.medical_miles"}


# Facts added after the benchmark (2026.0.9-2026.0.11): Form 1116 depth, the Pub. 514 treaty credit, Form 4547, 2026 law.
_TRI = ("country", "definitely_related_expenses", "items", *(f"items[].{k}" for k in ("country", "gross_income", "foreign_tax", "qualified_dividends_and_cgd")))
_CRC = ("country", "category", "residence_tax_on_us_income", "residence_credit_for_us_tax", "items",
        *(f"items[].{k}" for k in ("kind", "gross", "net", "us_tax_at_source", "treaty_rate")))
FACTS_NEW = {"foreign_wages[].person", "use_form_1116", "treaty_resourced_income", *(f"treaty_resourced_income[].{k}" for k in _TRI),
             "citizen_resident_credit", *(f"citizen_resident_credit[].{k}" for k in _CRC),
             "trump_accounts", *(f"trump_accounts[].{k}" for k in ("name", "date_of_birth", "us_citizen", "has_valid_ssn", "qualifying_child", "authorized")),
             "interest[].box3_treasury_interest", "dependents[].us_citizen", "dependents[].has_valid_ssn", "taxpayer_has_valid_ssn", "spouse_has_valid_ssn", "students[].has_valid_ssn",
             "residential_clean_energy_carryforward_2025", "educators.taxpayer.itemized_only_expenses", "educators.spouse.itemized_only_expenses",
             "casualties[].kind", "taxpayer_full_time_student", "w2s[].box13_statutory", "businesses[].statutory_employee", "businesses[].qbi_eligible",
             "businesses[].vehicle_records_written", "elect_to_itemize", "estimated_payments", "itemized_facts.charitable_noncash",
             "itemized_facts.points_not_on_1098", *(f"businesses[].depreciation.assets_2025[].{k}" for k in ("qualified_production_property", "construction_began_after_2025_01_19", "original_use",
             "used_by_taxpayer", "production_share", "placed_in_service_after_2025_07_04", "elect_qpp")),
             "citizen_national_or_qualified_alien", "w2gs", "w2gs[].payer", "w2gs[].box1", "w2gs[].box4", "gambling_winnings",
             "earned_income_over_half_support", "full_time_student", "no_parent_alive", "want_federal_public_benefit", "schedule_2_line_20",
             "farmland_sales", *(f"farmland_sales[].{k}" for k in ("description", "date_sold", "gross_proceeds",
             "net_sales_price", "unadjusted_basis", "adjusted_basis", "k1_share_gain", "farm_use_10_years", "covenant_10_years", "buyer_qualified_farmer", "elect")), "farms[].cooperative_patron", "businesses[].cooperative_patron", "schedule_1_other_lines.1", "taxable_state_refund", "students[].felony_drug_conviction", "students[].form_1098t_exception",
             "prior_disallowance", *(f"prior_disallowance[].{k}" for k in ("credit", "year", "reason", "allowed_since_after_8862", "only_child_not_qualifying")),
             "form_8862_answers", *(f"form_8862_answers.{k}" for k in ("eic_only_income_misreported", "taxpayer_qualifying_child_of_another",
                                    "spouse_qualifying_child_of_another", "eic_children", "eic_children[].name", "eic_children[].days_lived_in_us",
                                    "eic_children[].born_or_died", "days_main_home_in_us_taxpayer", "days_main_home_in_us_spouse"))}
DYNAMIC_KEYS = ("foreign_tax_carryovers", "form_2555_ftc", "businesses[].expenses", "farms[].expenses", "farms[].income",
                "farm_rentals[].expenses", "farm_rentals[].income")   # keyed by form line   # keyed by category or person, then year


# Facts for Form 8938 and the FBAR (no benchmark return has foreign accounts yet).
_ACCT = ("kind", "owner", "institution", "account_number", "country", "address", "city", "giin", "description", "currency",
         "max_value", "year_end_value", "exchange_rate", "exchange_rate_source", "opened", "closed", "date_acquired", "date_disposed",
         "us_payer", "in_us", "signature_only", "signer", "financial_account", "pension", "excepted_on", "interest_in_trust_or_estate",
         "foreign_entity", "foreign_entity.name", "foreign_entity.giin", "foreign_entity.type", "foreign_entity.address", "foreign_entity.city",
         "issuer", "issuer.name", "issuer.role", "issuer.type", "issuer.us_person", "issuer.address", "issuer.city",
         "income", *(f"income.{k}" for k in ("interest", "dividends", "royalties", "other_income", "gains", "deductions", "credits")))
FACTS_FOREIGN = {"foreign_accounts", "foreign_account", "foreign_trust", "lives_abroad", "spouse_specified_individual", "highest_total_on_any_day",
                 *(f"foreign_accounts[].{k}" for k in _ACCT)}


def known_paths():
    s = set(FACTS_2026) | FACTS_FOREIGN | FACTS_NEW | {"tax_year"}  # read by compute(); the benchmark files carry it outside "facts"
    for _, f in _fixture_facts():
        s |= _paths(f)
    return s


def check(facts):
    """Warnings for keys no tested return uses (a typo or an unsupported fact is otherwise silently ignored)."""
    facts = facts.get("facts", facts)
    state_paths, state_open = state_common().fact_paths()
    known = known_paths() | W2_PATHS | IDENTITY_PATHS | state_paths
    unknown = sorted(p for p in _paths(facts) if p not in known and not any(p.startswith(k + ".") for k in ("itemized_facts.custom", *state_open, *DYNAMIC_KEYS)) and p not in DYNAMIC_KEYS)
    warn = [f"'{p}' is not used by any benchmarked return; the engine may ignore it. Check the spelling against `taxman examples`." for p in unknown]
    if "filing_status" not in facts:
        warn.insert(0, "filing_status is missing (single, mfj, mfs, hoh or qss).")
    if "digital_assets" not in facts:
        warn.append("digital_assets is missing: every Form 1040 must answer the digital asset question (true or false). Ask the person.")
    for i, d in enumerate(facts.get("dependents") or []):
        if not (d.get("first_name") or d.get("name")):
            warn.append(f"dependents[{i}] has no name: ask for it (don't use the relationship as a name). The person writes the SSN in by hand.")
    for i, w in enumerate(facts.get("w2s") or []):   # a blank box 3 or 5 next to a box 4 or 6 amount is usually a misread W-2
        for tax, base, name in (("box4", "box3", "social security"), ("box6", "box5", "Medicare")):
            if float(w.get(tax) or 0) > 0 and not float(w.get(base) or 0):
                warn.append(f"w2s[{i}] has {name} tax withheld ({tax}) but no {name} wages ({base}). Read {base} again (it usually equals box 1); "
                            "left blank, the Medicare tax counts as Additional Medicare Tax withholding." if base == "box5" else
                            f"w2s[{i}] has {name} tax withheld ({tax}) but no {name} wages ({base}). Read {base} again (it usually equals box 1).")
    return warn


def questions():
    """Every question the skills ask, grouped by skill."""
    out = {}
    for d in sorted(os.listdir(SKILLS)):
        q = os.path.join(SKILLS, d, "questions.json")
        if os.path.exists(q):
            out[d] = json.load(open(q))["questions"]
    return out


def examples(key):
    """Up to three benchmarked households' values for a top-level fact key, to show its shape."""
    out = []
    for name, f in _fixture_facts():
        if key in f and f[key] not in ([], {}, None):
            out.append({"household": name, key: f[key]})
        if len(out) == 3:
            break
    return out
