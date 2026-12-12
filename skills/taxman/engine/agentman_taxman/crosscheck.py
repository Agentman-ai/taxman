"""Cross-check a return that was already filed (or prepared by someone else) against the person's documents.

Three independent checks, each useful on its own:
  1. the filed return's own arithmetic (each Form 1040 total against the lines it adds up);
  2. the filed figures against totals from the person's documents (W-2s, 1099s, estimated payments);
  3. the filed figures against Taxman's own computation from the same documents.
Plus the page 1 answers and the carryovers coming in from last year. Every difference becomes a plain question for
the preparer. A difference isn't necessarily an error: the preparer may have information Taxman doesn't."""
import json, os
from . import DRAFT_YEARS
from .review import trace

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "skills")
TOL = 1   # dollars: rounding on the filed return


def _num(v):
    if v is None or v == "" or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").replace("$", "").strip()
    neg = s.startswith("(") and s.endswith(")")
    try:
        x = float(s.strip("()"))
    except ValueError:
        return None
    return -x if neg else x


def _rules(year):
    p = os.path.join(SKILLS, "taxman-cross-check", "rules", str(year), "identities.json")
    if not os.path.exists(p):
        raise SystemExit(f"`taxman compare` has no Form 1040 checks for {year} yet.")
    return json.load(open(p))


def _line_names(year):
    d = json.load(open(os.path.join(SKILLS, "form-1040", "rules", str(year), "lines.json")))
    return {r[0]: (r[2], r[3]) for r in d["lines"]}


def _money(x):
    x = round(x)
    return f"-${abs(x):,}" if x < 0 else f"${x:,}"


def arithmetic(F, rules):
    out = []
    for line, op, terms, printed in rules["form_1040"]:
        if F.get(line) is None:
            continue
        v = [F.get(t) or 0 for t in terms]
        want = {"sum": lambda: sum(v), "difference": lambda: v[0] - v[1], "equal": lambda: v[0],
                "difference_floor_zero": lambda: max(0, v[0] - v[1]),
                "owed": lambda: max(0, v[0] - v[1])}[op]()
        alt = want + v[2] if op == "owed" else want   # the penalty may or may not be shown inside line 37
        if abs(F[line] - want) > TOL and abs(F[line] - alt) > TOL:
            out.append({"check": "arithmetic", "line": line, "filed": F[line], "expected": want, "rule": printed,
                        "question": f"Line {line} shows {_money(F[line])}, but \"{printed}\" gives {_money(want)} from the other lines on the return. Which is right?"})
    return out


def compare(facts_in, filed, compute):
    """facts_in: the person's facts (from their documents). filed: {tax_year, form_1040: {line: amount},
    schedules: {schedule_1: {line: amount}, ...}, page1: {filing_status, digital_assets, main_home_in_us, dependents},
    carryovers_in: {name: amount}}. compute: cli.compute."""
    Y = int(filed.get("tax_year") or facts_in.get("tax_year") or 2025)
    if Y in DRAFT_YEARS:
        raise SystemExit(f"Tax year {Y} can't be filed yet, so there's no filed return to compare.")
    facts = {k: v for k, v in facts_in.items() if k != "tax_year"}
    F = {k: _num(v) for k, v in (filed.get("form_1040") or {}).items() if _num(v) is not None}
    names = _line_names(Y)
    findings = arithmetic(F, _rules(Y))

    for r in trace(facts, {"lines": F, "forms": {}}):
        if r["line"] in F or "/" in r["line"]:
            if not r["ok"]:
                findings.append({"check": "documents", "line": r["line"], "filed": r["return"], "documents": r["documents"], "label": r["label"],
                                 "question": f"Line {r['line']} shows {_money(r['return'])}, but the {r['label']} on your documents add up to {_money(r['documents'])}. "
                                             "Is a document missing from the return, counted twice, or one I don't have?"})

    fx, raw, norm = compute(facts, Y)
    res = norm(raw)
    ours = res.get("lines") or {}
    diffs = []
    for line, fv in F.items():
        ov = _num(ours.get(line))
        if ov is not None and abs(fv - ov) > TOL:
            nm, basis = names.get(line, (f"line {line}", ""))
            diffs.append({"check": "taxman", "line": line, "name": nm, "basis": basis, "filed": fv, "taxman": ov})
    roots = [d for d in diffs if d["basis"] != "computed"] or diffs[:1]
    asked = {f["line"] for f in findings if f["check"] == "documents"}
    for d in diffs:
        d["follows_from_earlier_line"] = d not in roots
        if d in roots and d["line"] not in asked:   # a document mismatch on the same line already asks it
            d["question"] = (f"Line {d['line']} ({d['name'].lower()}): the return shows {_money(d['filed'])}; from your documents Taxman gets "
                             f"{_money(d['taxman'])}, a difference of {_money(d['filed'] - d['taxman'])}. What's behind the return's figure?")
    findings += diffs
    for sk, lines in (filed.get("schedules") or {}).items():
        mine = (res.get("forms") or {}).get(sk)
        if not isinstance(mine, dict):
            continue
        for line, v in lines.items():
            fv, ov = _num(v), _num(mine.get(line))
            if fv is not None and ov is not None and abs(fv - ov) > TOL:
                label = sk.replace("_", " ").title().replace("Schedule ", "Schedule ")
                findings.append({"check": "taxman", "form": sk, "line": line, "filed": fv, "taxman": ov,
                                 "question": f"{label} line {line}: the return shows {_money(fv)}; Taxman gets {_money(ov)} from your documents. Why the difference?"})

    p1 = filed.get("page1") or {}
    for key, label in (("filing_status", "filing status"), ("digital_assets", "digital asset answer"), ("main_home_in_us", "\"main home in the U.S.\" answer")):
        if key in p1 and key in facts and p1[key] != facts[key]:
            findings.append({"check": "page1", "item": key, "filed": p1[key], "yours": facts[key],
                             "question": f"Page 1 gives {p1[key]!r} for the {label}, but you told me {facts[key]!r}. Which is right?"})
    if "dependents" in p1 and facts.get("dependents") is not None and int(p1["dependents"]) != len(facts["dependents"]):
        findings.append({"check": "page1", "item": "dependents", "filed": p1["dependents"], "yours": len(facts["dependents"]),
                         "question": f"The return lists {p1['dependents']} dependent(s); you listed {len(facts['dependents'])}. Who is missing or extra?"})
    prior = ((facts.get("prior_year") or {}).get("carryovers_out")) or {}
    for k, v in (filed.get("carryovers_in") or {}).items():
        if k in prior and abs((_num(v) or 0) - (_num(prior[k]) or 0)) > TOL:
            findings.append({"check": "carryover", "item": k, "filed": _num(v), "last_year": _num(prior[k]),
                             "question": f"The {k.replace('_', ' ')} carried in is {_money(_num(v) or 0)}, but last year's return carried out {_money(_num(prior[k]) or 0)}. Where did the difference go?"})
    for k, v in prior.items():
        if (_num(v) or 0) and k not in (filed.get("carryovers_in") or {}):
            findings.append({"check": "carryover", "item": k, "filed": None, "last_year": _num(v),
                             "question": f"Last year's return carried {_money(_num(v))} of {k.replace('_', ' ')} forward, and I don't see it on this return. Was it used up, or did it drop out?"})

    not_checked = [x if isinstance(x, str) else (x.get("item") or x.get("gap_id") or "") + (": " + (x.get("why") or x.get("question") or "")) for x in res.get("refer_out") or []]
    questions = [f["question"] for f in findings if f.get("question")]
    return {"tax_year": Y,
            "verdict": "no differences found" if not questions else f"{len(questions)} question(s) for the preparer",
            "questions": questions, "findings": findings,
            "not_checked": not_checked,
            "note": ("Taxman couldn't recompute some parts of this return (listed in not_checked), so differences on lines that depend on them "
                     "may be fine; the arithmetic and document checks still apply." if not_checked else None),
            "taxman_summary": {k: ours.get(k) for k in ("9", "11a", "15", "24", "33", "34", "37") if k in ours},
            "filed_summary": {k: F.get(k) for k in ("9", "11a", "15", "24", "33", "34", "37") if k in F}}
