"""Fill the Ohio Department of Taxation's 2025 fill-in IT 1040 bundle (IT 1040, Schedules of Adjustments, Business
Income, Credits, Dependents and Ohio Withholding) and the IT RC from oh_it1040.run(). Fields are mapped by name in
forms/2025/maps.json. Amounts are whole dollars without commas, as the forms format them; a negative amount goes in
the field with a "-" in the box beside it. Nothing here computes tax.

fill(r, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
"""
import importlib.util, json, os
from datetime import date

_HERE = os.path.dirname(os.path.abspath(__file__))
_FORMS = os.path.join(_HERE, "..", "forms")


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
_StateForm = SC.form_class()


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    return SC.check_forms(_FORMS, tax_year, maps(tax_year))


def digits(s):
    return "".join(ch for ch in str(s or "") if ch.isdigit())


class Form(_StateForm):
    def __init__(self, key, tax_year):
        self.key = key
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))

    def amount(self, field, v, blank_zero=True, neg=None):
        if v is None or (v == 0 and blank_zero) or not field:
            return
        self.put(field, str(abs(int(v))))
        if v < 0 and neg:
            self.put(neg, "-")


def majority_district(facts):
    """The IT 1040 asks for the school district lived in for most of the year."""
    rows = (facts.get("ohio") or {}).get("school_districts") or []
    span = lambda x: date.fromisoformat(f"2001-{x.get('to', '12-31')}") - date.fromisoformat(f"2001-{x.get('from', '01-01')}")
    return str(max(rows, key=span).get("number")) if rows else ""


def it1040(r, facts, Y):
    f = Form("it1040", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    oh = facts.get("ohio") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("ssn", digits(ssn)), ("ssn_p2", digits(ssn)), ("sd", digits(oh.get("school_district_number") or majority_district(facts))), ("first", first.upper()), ("last", last.upper()),
                 ("street", (addr.get("street") or "").upper()), ("street2", (addr.get("apt") or "").upper()), ("city", (addr.get("city") or "").upper()),
                 ("state", (addr.get("state") or "").upper()), ("zip", digits(addr.get("zip"))[:5]), ("county", (oh.get("county") or "")[:4].upper())):
        f.put(h[k], v)
    if status == "mfj":
        f.put(h["sp_ssn"], digits(sssn)); f.put(h["sp_first"], sfirst.upper()); f.put(h["sp_last"], (slast or last).upper())
        f.box("res_spouse")
    f.box("res_taxpayer")
    f.box({"mfj": "status_mfj", "mfs": "status_mfs"}.get(status, "status_single"))
    if facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"):
        f.box("claimed")
    L = r["lines"]
    for k, fld in f.map["lines"].items():
        f.amount(fld, L.get(k), blank_zero=k not in ("1", "3", "5", "7", "7a", "8c", "10", "13", "17", "19"), neg=f.map["neg"].get(k))
    f.put(h["exemptions"], str(L["4_count"]) if L["4_count"] else "")
    pages = list(f.map["sections"]["it1040"])
    A = r.get("schedule_adjustments")
    if A:
        for k, fld in f.map["adjustments"].items():
            f.amount(fld, A.get(k), blank_zero=k not in ("12", "47"))
        pages += f.map["sections"]["adjustments"]
    B = r.get("schedule_business")
    if B:
        for k, fld in f.map["business"].items():
            f.amount(fld, B.get(k), blank_zero=k not in ("10", "11", "13"), neg=f.map["business_neg"].get(k))
        *_, ssn, sssn = SC.names(facts)
        for row, b in zip(f.map["sources"], [b for b in facts.get("businesses") or []]):
            sp = b.get("owner") == "spouse"
            f.put(row["id"], digits(b.get("ein")) or digits(sssn if sp else ssn)); f.put(row["name"], (b.get("name") or "").upper()[:40])
            f.put(row["sp_pct" if sp else "pct"], "100.00")
        pages += f.map["sections"]["business"]
    C = r.get("schedule_credits")
    if C:
        for k, fld in f.map["credits"].items():
            f.amount(fld, C.get(k), blank_zero=k not in ("1", "10", "11", "36", "37", "40"))
        if C.get("12_pct"):
            f.put(f.map["jfc_pct"], str(C["12_pct"]))
        pages += f.map["sections"]["credits"]
    deps = facts.get("dependents") or []
    if r.get("schedule_dependents") and deps:
        for row, d in zip(f.map["dependents"], deps):
            f.put(row["ssn"], digits(d.get("ssn"))); f.put(row["rel"], (d.get("relationship") or "").upper()[:15])
            f.put(row["first"], (d.get("first_name") or "").upper()); f.put(row["last"], (d.get("last_name") or "").upper())
            if d.get("date_of_birth"):
                f.put(row["dob"], date.fromisoformat(d["date_of_birth"]).strftime("%m-%d-%Y"))
        pages += f.map["sections"]["dependents"][:1 if len(deps) <= 7 else 2]
    W = r.get("oh_withholding") or []
    if L["14"]:
        for row, w in zip(f.map["w2"], W):
            f.put(row["ps"], "S" if w.get("person") == "spouse" else "P"); f.put(row["ein"], digits(w.get("ein") or w.get("employer_ein")))
            f.amount(row["wages"], w.get("box1")); f.amount(row["fitw"], w.get("box2"))
            f.amount(row["ohwages"], w.get("box16_state_wages")); f.amount(row["ohtax"], w.get("box17_state_tax"))
        f.amount(f.map["withholding_total"], L["14"])
        pages += f.map["sections"]["withholding"][:1]
    f.pages = pages
    return f


def itrc(r, facts, Y):
    R = r.get("it_rc")
    if not R:
        return None
    f = Form("itrc", Y)
    *_, ssn, _ = SC.names(facts)
    f.put(f.map["header"]["ssn"], digits(ssn))
    for s in R["states"]:
        flds = f.map["states"].get(s["state"])
        if flds:
            f.amount(flds[0], s["income"]); f.amount(flds[1], s["tax"])
    for k, fld in f.map["lines"].items():
        if k == "4":
            f.put(fld, f"{R['4']:.4f}")
        else:
            f.amount(fld, R[k], blank_zero=False)
    return f


def sd100(r, facts, Y):
    """Ohio SD 100: residency schedule, lines 1-21, the traditional and earned income base schedules (two columns
    each) and the Schedule of School District Withholding (five W-2s)."""
    SDR = r.get("sd100")
    if not SDR:
        return None
    f = Form("sd100", Y)
    mp = f.map; h = mp["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    oh = facts.get("ohio") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("ssn", digits(ssn)), ("ssn_p", digits(ssn)), ("first", first.upper()), ("last", last.upper()),
                 ("street", (addr.get("street") or "").upper()), ("street2", (addr.get("apt") or "").upper()), ("city", (addr.get("city") or "").upper()),
                 ("state", (addr.get("state") or "").upper()), ("zip", digits(addr.get("zip"))[:5]), ("county", (oh.get("county") or "")[:4].upper())):
        f.put(h[k], v)
    if status == "mfj":
        f.put(h["sp_ssn"], digits(sssn)); f.put(h["sp_first"], sfirst.upper()); f.put(h["sp_last"], (slast or last).upper())
    if status == "mfs":
        f.put(h["mfs_ssn"], digits(sssn))
    f.box("status_2" if status == "mfj" else "status_3" if status == "mfs" else "status_1")
    for i, row in enumerate(SDR["residency"][:mp["residency_rows"]]):
        f.put(f"SD_NUM{i if i != 1 else '1A'}", row["number"])
        if i:
            f.put(f"RES_START{i}", row["from"])
        f.put(f"RES_END{i}", row["to"]); f.put(f"day{i}", str(row["days"])); f.put(f"res_factor{i}", f"{row['factor']:.4f}")
        if row["who"] in ("both", "taxpayer"):
            f.check_raw(0, f"PRIMARY_CHK{i}", "/1")
        if status == "mfj" and row["who"] in ("both", "spouse"):
            f.check_raw(0, f"SPOUSE_CHK{i}", "/1")
    S = SDR["lines"]
    for k, fld in mp["lines"].items():
        f.amount(fld, S.get(k), blank_zero=k not in ("1", "3", "4", "5", "10", "13", "15"), neg=mp["neg"].get(k))
    for col, fm in zip(SDR["traditional"], mp["traditional"]):
        f.put(fm["sd"], col["sd"]); f.put(fm["24"], col["24"][2:])
        for k in ("22", "23", "25", "26", "27"):
            f.amount(fm[k], col[k], blank_zero=k == "26")
    if SDR["traditional"]:
        f.amount(mp["traditional_total"], S["28"], blank_zero=False)
    for col, fm in zip(SDR["earned"], mp["earned"]):
        f.put(fm["sd"], col["sd"]); f.put(fm["34"], col["34"][2:])
        f.amount(fm["30"], col["30"], neg=fm["30_neg"])
        for k in ("29", "31", "32", "33", "35", "36", "37"):
            f.amount(fm[k], col[k], blank_zero=k in ("29", "36"))
    if SDR["earned"]:
        f.amount(mp["earned_total"], S["38"], blank_zero=False)
    if S["11"]:
        f.amount(mp["withholding_total"], S["11"])
        for i, w in enumerate(SDR["withholding"][:5], 1):
            b = f"SchedW_B_L{i}_"
            f.put(b + "PS", w["ps"]); f.put(b + "SD", w["sd"]); f.put(b + "EIN", digits(w["ein"])); f.put(b + "OHID", digits(w["ohid"])[:8])
            f.amount(b + "WAGE", w["wages"]); f.amount(b + "FITW", w["fitw"]); f.amount(b + "OHWAGE", w["sd_wages"]); f.amount(b + "OHIT", w["sd_tax"])
    f.pages = mp["pages"] if S["11"] else mp["pages"][:3]
    return f


def fill(r, facts, tax_year, out_dir, stem="return-oh"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Ohio forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, form in (("it1040", it1040(r, facts, tax_year)), ("itrc", itrc(r, facts, tax_year)), ("sd100", sd100(r, facts, tax_year))):
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
