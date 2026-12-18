"""Fill the DTF's fillable 2025 PDFs (IT-201, IT-196, IT-213, IT-215, IT-216, IT-270, IT-272, IT-2) from ny_it201.run().

fill(ny, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
Amounts in whole dollars, zeros blank (lines 33 and 59 show 0: they can't be left blank). Nothing here computes tax.
The PDFs and their field maps are in forms/{year}/; the writer is the federal filler's (irs-pdf-output).
"""
import importlib.util, json, os
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))
_FORMS = os.path.join(_HERE, "..", "forms")


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
FP = SC.federal_filler()
money, mmddyyyy = FP.money, FP.mmddyyyy
_StateForm = SC.form_class()


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    return SC.check_forms(_FORMS, tax_year, maps(tax_year))


def Form(key, tax_year):
    mp = maps(tax_year)["forms"][key]
    return _StateForm(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))


def _split(d):
    nm = (d.get("name") or "").split(" ", 1)
    return d.get("first_name") or nm[0], d.get("last_name") or (nm[1] if len(nm) > 1 else "")


def _head(f, facts):
    *_, full, ssn, _ = SC.names(facts)
    f.put(f.map["header"].get("name"), full); f.put(f.map["header"].get("ssn"), ssn)


def it201(ny, facts, Y):
    f = Form("it201", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    nyf = facts.get("new_york") or {}
    addr = facts.get("address") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("tp_first", first), ("tp_last", last), ("tp_ssn", ssn), ("tp_dob", mmddyyyy(facts.get("taxpayer_date_of_birth"))),
                 ("street", addr.get("street")), ("apt", addr.get("apt")), ("city", addr.get("city")), ("state", addr.get("state")),
                 ("zip", addr.get("zip")), ("county", nyf.get("county")), ("sd_name", nyf.get("school_district")),
                 ("sd_code", nyf.get("school_district_code")), ("page_name", full)):
        f.put(h[k], v)
    home = nyf.get("physical_address") or addr
    for k, src in (("home_street", "street"), ("home_apt", "apt"), ("home_city", "city"), ("home_zip", "zip")):
        f.put(h[k], home.get(src))
    if status in ("mfj", "mfs"):
        f.put(h["sp_first"], sfirst); f.put(h["sp_last"], slast); f.put(h["sp_ssn"], sssn)
        f.put(h["sp_dob"], mmddyyyy(facts.get("spouse_date_of_birth")))
    f.box("status_" + ("qss" if status in ("qss", "qw") else status))
    f.box("b_yes" if ny.get("federal_itemized") else "b_no")
    f.box("c_yes" if (facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent")) else "c_no")
    f.box("d1_yes" if facts.get("foreign_accounts") else "d1_no")
    if ny["yonkers_resident"]:
        f.box("d2_1_yes"); f.put(h["yonkers_months_tp"], "12")
        if status == "mfj":
            f.put(h["yonkers_months_sp"], "12")
    else:
        f.box("d2_1_no"); f.box("d2_4_no" if not nyf.get("yonkers_nonresident_wages") else "d2_4_yes")
    if ny["nyc_resident"]:
        f.put(h["nyc_months_tp"], "12")
        if status == "mfj":
            f.put(h["nyc_months_sp"], "12")
    else:
        f.box("e1_no")
    deps = facts.get("dependents") or []
    for row, d in zip(f.map["dependents"], deps[:7]):
        fn, ln = _split(d)
        f.put(row[0], fn); f.put(row[1], ln); f.put(row[2], d.get("relationship")); f.put(row[3], d.get("ssn"))
        f.put(row[4], mmddyyyy(d.get("date_of_birth")))
    if len(deps) > 7:
        f.checks.append(tuple(f.map["more_dependents"]))
    L = ny["lines"]
    f.lines({k: v for k, v in L.items() if not k.endswith("_box") and k != "64_nyc"})
    for k in f.map["zero_shown"]:
        f.put(f.map["lines"][k], money(L.get(k), blank_zero=False))
    f.box("34_itemized" if ny["itemized"] else "34_standard")
    if L.get("78"):
        f.box("refund_check")
    return f


def it196(ny, facts, Y):
    e = ny.get("it196")
    if not e:
        return None
    f = Form("it196", Y); _head(f, facts)
    L = e["lines"]
    f.lines({k: v for k, v in L.items() if not k.endswith("_box")})
    f.box("5_" + L.get("5_box", "a"))
    f.box("over_yes" if e.get("line_40_worksheet") else "over_no")
    return f


def it213(ny, facts, Y):
    e = ny.get("it213")
    if not e:
        return None
    f = Form("it213", Y); _head(f, facts)
    L = e["lines"]
    f.lines({k: v for k, v in L.items() if k not in f.map["counts"]})
    for k in f.map["counts"]:
        f.put(f.map["lines"][k], str(L[k]))
    for row, ch in zip(f.map["children"], e["children"]):
        fn, ln = _split(ch)
        f.put(row["first"], fn); f.put(row["last"], ln); f.put(row["ssn"], ch.get("ssn")); f.put(row["dob"], mmddyyyy(ch.get("date_of_birth")))
    return f


def it215(ny, facts, Y):
    e = ny.get("it215")
    if not e:
        return None
    f = Form("it215", Y); _head(f, facts)
    L = dict(e["lines"])
    L["9"] = ny["lines"]["19"]
    L.update({"B1": ny["lines"]["39"], "B2": 0, "B3": 0, "B4": 0, "B5": L["13"]})
    f.lines({k: v for k, v in L.items() if not isinstance(v, (str, Decimal))})
    for k in ("1_yes", "2_no", "3_no", "5_no"):
        f.box(k)
    kids = ny.get("federal_eic_children") or []
    f.box("4_yes" if kids else "4_no")
    for row, d in zip(f.map["children"], kids[:3]):
        fn, ln = _split(d)
        f.put(row["first"], fn); f.put(row["last"], ln); f.put(row["rel"], d.get("relationship")); f.put(row["ssn"], d.get("ssn"))
        f.put(row["dob"], mmddyyyy(d.get("date_of_birth"))); f.put(row["months"], str(d.get("months_lived_with_you") or 12))
    if len(kids) > 3:
        f.box("4_yes")
    return f


def it216(ny, facts, Y):
    e = ny.get("it216")
    if not e:
        return None
    f = Form("it216", Y); _head(f, facts)
    L = e["lines"]
    f.box("1_no"); f.box("4_yes")
    f.put(f.map["lines"]["3"], str(L["3"]))
    f.put(f.map["lines"]["10"], str(L["10"])); f.put(f.map["lines"]["13"], str(L["13"]))
    f.put(f.map["lines"]["13_nyagi"], money(ny["lines"]["33"]))
    f.lines({k: v for k, v in L.items() if k not in ("3", "10", "13", "worksheet_2")})
    for row, p in zip(f.map["persons"], e.get("persons") or []):
        fn, ln = _split(p)
        f.put(row["first"], fn); f.put(row["last"], ln); f.put(row["ssn"], p.get("ssn")); f.put(row["dob"], mmddyyyy(p.get("date_of_birth")))
        if p.get("expenses") is not None:
            f.put(row["exp"], money(p["expenses"]))
    cc = facts.get("child_care") or {}
    for row, pv in zip(f.map["providers"], cc.get("providers") or []):
        f.put(row["name"], pv.get("name")); f.put(row["tin"], pv.get("tin")); f.put(row["amount"], money(pv.get("amount")))
        a = pv.get("address") or {}
        f.put(row["street"], a.get("street")); f.put(row["city"], a.get("city")); f.put(row["state"], a.get("state")); f.put(row["zip"], a.get("zip"))
    return f


def it270(ny, facts, Y):
    e = ny.get("it270")
    if not e:
        return None
    f = Form("it270", Y); _head(f, facts)
    for k in ("A_yes", "B_no", "C_no", "D_no", "E_no"):
        f.box(k)
    L = dict(e["lines"]); f.put(f.map["lines"]["5"], str(L.pop("5")))
    f.lines(L)
    return f


def it272(ny, facts, Y):
    e = ny.get("it272")
    if not e:
        return None
    f = Form("it272", Y)
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    h = f.map["header"]
    f.put(h["name"], " ".join(x for x in (first, last) if x)); f.put(h["ssn"], ssn)
    if facts.get("filing_status") == "mfj":
        f.put(h["sp_name"], " ".join(x for x in (sfirst, slast) if x)); f.put(h["sp_ssn"], sssn)
    f.box("1_no"); f.box("2_yes")
    for row, s in zip(f.map["students"], e["students"]):
        fn, ln = _split({"name": s.get("student")})
        f.put(row["first"], fn); f.put(row["last"], ln); f.put(row["ein"], s.get("ein")); f.put(row["school"], s.get("school"))
        f.put(row["exp"], money(s.get("amount"))); f.put(row["lesser"], money(s["counted"]))
        f.checks.append(tuple(row["ug"]))
    L = e["lines"]
    f.put(f.map["lines"]["3"], money(L["3"]))
    if L["3"] < 5000:
        f.put(f.map["lines"]["5"], money(L["credit"]))
    else:
        f.put(f.map["lines"]["6"], money(L["3"])); f.put(f.map["lines"]["7"], money(L["credit"]))
    return f


def it2(ny, facts, Y):
    """Form IT-2, summary of W-2 statements: one record per W-2 (two per page)."""
    rows = facts.get("w2s") or []
    if not rows:
        return []
    out = []
    ss = facts.get("ssns") or {}
    for i in range(0, len(rows), 2):
        f = Form("it2", Y)
        for rec, w in zip(f.map["records"], rows[i:i + 2]):
            f.put(rec["ssn"], ss.get(w.get("person", "taxpayer"), "")); f.put(rec["ein"], w.get("ein")); f.put(rec["employer"], w.get("employer"))
            a = w.get("employer_address") or {}
            f.put(rec["address"], a.get("street")); f.put(rec["city"], a.get("city")); f.put(rec["state"], a.get("state")); f.put(rec["zip"], a.get("zip"))
            f.put(rec["box1"], money(w.get("box1")))
            for (amt, code), b in zip(rec["box12"], w.get("box12") or []):
                f.put(amt, money(b.get("amount"))); f.put(code, b.get("code"))
            if str(w.get("box15_state") or "").upper() == "NY":
                f.put(rec["box16a"], money(w.get("box16_state_wages"))); f.put(rec["box17a"], money(w.get("box17_state_tax")))
            elif w.get("box15_state"):
                f.put(rec["box15b"], w.get("box15_state")); f.put(rec["box16b"], money(w.get("box16_state_wages"))); f.put(rec["box17b"], money(w.get("box17_state_tax")))
            if w.get("box20_locality"):
                f.put(rec["box18a"], money(w.get("box18_local_wages"))); f.put(rec["box19a"], money(w.get("box19_local_tax"))); f.put(rec["box20a"], w.get("box20_locality"))
        f.pages = [0]
        out.append(f)
    return out


ORDER = (("it201", it201), ("it196", it196), ("it213", it213), ("it215", it215), ("it216", it216), ("it270", it270), ("it272", it272))


def fill(ny, facts, tax_year, out_dir, stem="return-ny"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("New York forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, build in ORDER:
        form = build(ny, facts, tax_year)
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    for i, form in enumerate(it2(ny, facts, tax_year)):
        files.append((form.write(os.path.join(out_dir, f"{stem}-it2-{i + 1}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
