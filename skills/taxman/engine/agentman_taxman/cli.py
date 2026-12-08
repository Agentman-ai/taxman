"""taxman prepare | review | check | try-irs | questions | examples | verify | version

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
  taxman try-irs [8|12|13] [--out DIR]
      Runs one of the IRS's own e-file test returns (fictitious taxpayers; default 12) and compares each
      Form 1040 line with the IRS test return, explaining every documented difference. With --out, also
      writes the filled packet.
  taxman verify
      Reruns the 133 benchmark returns (IRS ATS scenarios and test households) and checks each
      result against the hashes frozen with this release. Exit code 0 means this install
      computes exactly what was benchmarked.
"""
import hashlib, json, os, sys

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
            "w2s[].box5", "w2s[].box6", "w2s[].box12", "w2s[].box12[]", "w2s[].box12[].code", "w2s[].box12[].amount"}


def from_w2s(facts):
    """Expand a list of W-2s, as printed, into the engine's wage facts. Keys the facts already set are kept.
    w2s: [{person: taxpayer|spouse, employer, box1 wages, box2 federal withholding, box3 social security wages,
           box4 social security tax, box5 Medicare wages, box6 Medicare tax, box12: [{code, amount}]}]"""
    rows = facts.get("w2s")
    if not rows:
        return facts
    f = {k: v for k, v in facts.items() if k != "w2s"}
    n = lambda r, b: float(r.get(b) or 0)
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
    derived["withholding_by_employer"] = {p: v for p, v in derived["withholding_by_employer"].items() if v}
    for k, v in derived.items():
        f.setdefault(k, v)
    return f


def compute(facts, tax_year=2025):
    """facts: the facts dict (see the taxman-intake skill), or a full fixture {tax_year, facts}."""
    fx = dict(facts) if "facts" in facts else {"tax_year": tax_year, "facts": facts}
    fx["facts"] = from_w2s(fx["facts"])
    if fx["tax_year"] != 2025:
        raise ValueError(f"tax year {fx['tax_year']} is not supported by this release (2025 only)")
    pipeline, snapshot = _harness()
    return fx, pipeline.run(fx), snapshot.norm


def fill(result, facts, out_dir, stem="return"):
    if FILLER not in sys.path:
        sys.path.insert(0, FILLER)
    import fill_pdf
    return fill_pdf.fill_return(result, facts, 2025, out_dir, stem)


def prepare(path, out_dir="taxman-out", pdf=True):
    facts = json.load(open(path))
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
    summary["next"] = "Run `taxman review` on the same facts file and output folder before giving the packet to the person."
    return summary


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
    fx, r, norm = compute(facts)
    res = norm(r)
    sk = os.path.join(out_dir, "skipped.json")
    skipped = json.load(open(sk)) if os.path.exists(sk) else []
    rv = review(facts, res, out_dir if os.path.isdir(out_dir) else None, today=today, skipped=skipped)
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
    if not quiet:
        print(f"{len(snapshot.fixtures())} benchmark returns, {len(bad)} differ" + ("" if not bad else ": " + ", ".join(bad)))
    return not bad


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 0
    if a[0] == "version":
        from . import __version__; print(__version__); return 0
    if a[0] == "review":
        out = a[a.index("--out") + 1] if "--out" in a else "taxman-out"
        rv = review_return(a[1], out); print(json.dumps(rv, indent=1)); return 0 if rv["ready_to_file"] else 1
    if a[0] == "verify":
        return 0 if verify() else 1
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


def known_paths():
    s = set()
    for _, f in _fixture_facts():
        s |= _paths(f)
    return s


def check(facts):
    """Warnings for keys no tested return uses (a typo or an unsupported fact is otherwise silently ignored)."""
    facts = facts.get("facts", facts)
    known = known_paths() | W2_PATHS | IDENTITY_PATHS
    unknown = sorted(p for p in _paths(facts) if p not in known and not any(p.startswith(k + ".") for k in ("itemized_facts.custom",)))
    warn = [f"'{p}' is not used by any benchmarked return; the engine may ignore it. Check the spelling against `taxman examples`." for p in unknown]
    if "filing_status" not in facts:
        warn.insert(0, "filing_status is missing (single, mfj, mfs, hoh or qss).")
    if "digital_assets" not in facts:
        warn.append("digital_assets is missing: every Form 1040 must answer the digital asset question (true or false). Ask the person.")
    for i, d in enumerate(facts.get("dependents") or []):
        if not (d.get("first_name") or d.get("name")):
            warn.append(f"dependents[{i}] has no name: ask for it (don't use the relationship as a name). The person writes the SSN in by hand.")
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
