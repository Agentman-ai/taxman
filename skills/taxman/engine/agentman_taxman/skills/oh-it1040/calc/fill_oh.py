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


def it1040(r, facts, Y):
    f = Form("it1040", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    oh = facts.get("ohio") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("ssn", digits(ssn)), ("ssn_p2", digits(ssn)), ("sd", digits(oh.get("school_district_number"))), ("first", first.upper()), ("last", last.upper()),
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


def fill(r, facts, tax_year, out_dir, stem="return-oh"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Ohio forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, form in (("it1040", it1040(r, facts, tax_year)), ("itrc", itrc(r, facts, tax_year))):
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
