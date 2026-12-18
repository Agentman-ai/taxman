"""Fill the DTF's fillable 2025 Form IT-203 and IT-203-B from ny_it203.run(), plus IT-196, IT-215, IT-216 and IT-2 with
the ny-it201 skill's builders (the same forms serve both returns).

fill(r, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
Amounts in whole dollars, zeros blank (lines 31 and 56 show 0). Nothing here computes tax.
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
NYF = SC.load_module("ny-it201", "fill_ny")


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    return SC.check_forms(_FORMS, tax_year, maps(tax_year)) + NYF.check_forms(tax_year)


def Form(key, tax_year):
    mp = maps(tax_year)["forms"][key]
    return _StateForm(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))


def it203(r, facts, Y):
    f = Form("it203", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    nyf = facts.get("new_york") or {}
    addr = facts.get("address") or {}
    status = facts.get("filing_status", "single")
    part = r["residency"] == "part_year"
    for k, v in (("tp_first", first), ("tp_last", last), ("tp_ssn", ssn), ("tp_dob", mmddyyyy(facts.get("taxpayer_date_of_birth"))),
                 ("street", addr.get("street")), ("apt", addr.get("apt")), ("city", addr.get("city")), ("state", addr.get("state")),
                 ("zip", addr.get("zip")), ("country", addr.get("country")), ("page_name", full)):
        f.put(h[k], v)
    home = nyf.get("permanent_home_address") or addr
    for k, src in (("home_street", "street"), ("home_apt", "apt"), ("home_city", "city"), ("home_state", "state"), ("home_zip", "zip"), ("home_country", "country")):
        f.put(h[k], home.get(src))
    if part:
        f.put(h["county"], nyf.get("county")); f.put(h["sd_name"], nyf.get("school_district")); f.put(h["sd_code"], nyf.get("school_district_code"))
        f.put(h["move_date"], mmddyyyy(nyf.get("move_date")))
        f.box({"ny": "g_1", "outside_with_ny_income": "g_2", "outside_no_ny_income": "g_3"}.get(nyf.get("on_december_31"), "g_1"))
    if status in ("mfj", "mfs"):
        f.put(h["sp_first"], sfirst); f.put(h["sp_last"], slast); f.put(h["sp_ssn"], sssn)
        f.put(h["sp_dob"], mmddyyyy(facts.get("spouse_date_of_birth")))
    f.box("status_" + ("qss" if status in ("qss", "qw") else status))
    f.box("b_yes" if r.get("federal_itemized") else "b_no")
    f.box("c_yes" if (facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent")) else "c_no")
    f.box("d1_yes" if facts.get("foreign_accounts") else "d1_no")
    f.box("d2_1_no"); f.box("d2_4_yes" if nyf.get("yonkers_work") else "d2_4_no")
    f.box("h_yes" if nyf.get("living_quarters_in_ny") else "h_no")
    deps = facts.get("dependents") or []
    for row, d in zip(f.map["dependents"], deps[:6]):
        fn, ln = NYF._split(d)
        f.put(row[0], fn); f.put(row[1], ln); f.put(row[2], d.get("relationship")); f.put(row[3], d.get("ssn"))
        f.put(row[4], mmddyyyy(d.get("date_of_birth")))
    if len(deps) > 6:
        f.checks.append(tuple(f.map["more_dependents"]))
    L = r["lines"]
    f.lines({k: v for k, v in L.items() if k in f.map["lines"] and not isinstance(v, (str, Decimal))})
    for k in f.map["zero_shown"]:
        f.put(f.map["lines"][k], money(L.get(k), blank_zero=False))
    f.put(h["percent"], str(L["45"]))
    f.box("33_itemized" if r["itemized"] else "33_standard")
    if L.get("18"):
        a = r.get("adjustments_ny") or {}
        f.put(h["identify_18"], "See federal Schedule 1, Part II" + ("" if "given" in a else "; NY column allocated per IT-203-I"))
    return f


def it203b(r, facts, Y):
    nyf = facts.get("new_york") or {}
    if not r.get("schedule_a") and not nyf.get("living_quarters_in_ny"):
        return None
    f = Form("it203b", Y)
    h = f.map["header"]
    *_, full, ssn, _ = SC.names(facts)
    f.put(h["name"], full); f.put(h["ssn"], ssn); f.put(h["occupation"], nyf.get("occupation"))
    jobs = [s for s in r.get("schedule_a") or [] if not s.get("all_days_in_ny")]
    for rows, s in zip(f.map["schedule_a"], jobs[:3]):
        S = s["lines"]
        for k, fld in rows.items():
            if k in S:
                f.put(fld, str(S[k]) if k in "abcdefghijklmn" else money(S[k]))
    if len(jobs) > 3:
        raise ValueError("More than three jobs to allocate: IT-203-B has room for three Schedule A sections.")
    if nyf.get("living_quarters_in_ny"):
        for row, q in zip(f.map["quarters"], nyf.get("living_quarters") or []):
            f.put(row["street"], q.get("street")); f.put(row["city"], q.get("city")); f.put(row["zip"], q.get("zip"))
        if nyf.get("living_quarters_all_year"):
            f.box("quarters_all_year")
        if nyf.get("days_in_ny") is not None:
            f.put(h["days"], str(nyf["days_in_ny"]))
    f.pages = [0, 2] if len(jobs) > 1 else [0]
    return f


def _shim(r):
    """The IT-201 numbers that ny-it201's IT-215 and IT-216 builders read: line 19 federal AGI, 39 the NYS tax, 33 NYAGI."""
    L = r["lines"]
    return {**r, "lines": {"19": L["19"], "39": L["38"], "33": L["32"]}}


def it215(r, facts, Y):
    f = NYF.it215(_shim(r), facts, Y)
    if f is not None and r.get("part_year_refundable") and "25" in r["it215"]["lines"]:
        f.put(f.map["lines"]["25"], str(r["it215"]["lines"]["25"]))
    return f


def it216(r, facts, Y):
    f = NYF.it216(_shim(r), facts, Y)
    if f is not None and r.get("part_year_refundable") and "21" in r["it216"]["lines"]:
        f.put(f.map["lines"]["21"], str(r["it216"]["lines"]["21"]))
    return f


ORDER = (("it203", it203), ("it203b", it203b), ("it196", lambda r, f, Y: NYF.it196(r, f, Y)), ("it215", it215), ("it216", it216))


def fill(r, facts, tax_year, out_dir, stem="return-ny"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("New York forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, build in ORDER:
        form = build(r, facts, tax_year)
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    for i, form in enumerate(NYF.it2(r, facts, tax_year)):
        files.append((form.write(os.path.join(out_dir, f"{stem}-it2-{i + 1}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
