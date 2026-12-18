"""Fill the Illinois Department of Revenue's fillable 2025 Form IL-1040 and its Schedules M, ICR, IL-E/EITC, CR and
IL-WIT from il_1040.run(). Fields are mapped by name in forms/2025/maps.json. Amounts are whole dollars (the forms
print the cents); a field too narrow for commas gets the digits alone. Nothing here computes tax.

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


def mmddyyyy(d):
    return date.fromisoformat(d).strftime("%m/%d/%Y") if d else ""


class Form(_StateForm):
    def __init__(self, key, tax_year):
        self.key = key
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))
        self.pages = mp.get("pages")
        self.maxlen = {}
        for page in self.reader.pages:
            for a in page.get("/Annots") or []:
                a = a.get_object(); parts, x = [], a
                while x is not None:
                    if x.get("/T") is not None:
                        parts.append(str(x["/T"]))
                    x = x.get("/Parent"); x = x.get_object() if x is not None else None
                ml = a.get("/MaxLen") or (a.get("/Parent").get_object().get("/MaxLen") if a.get("/Parent") else None)
                if parts and ml:
                    self.maxlen[".".join(reversed(parts))] = int(ml)

    def amount(self, field, v, blank_zero=True):
        if v is None or (v == 0 and blank_zero) or not field:
            return
        s = f"{abs(int(v)):,}"
        if len(s) > self.maxlen.get(field, 99):
            s = s.replace(",", "")
        self.put(field, ("-" if v < 0 else "") + s)

    def check(self, cb):
        if cb:
            self.checks.append(tuple(cb))

    def ssn_parts(self, h, ssn, pre=""):
        d = "".join(c for c in str(ssn or "") if c.isdigit())
        if len(d) == 9:
            self.put(h[pre + "ssn3"], d[:3]); self.put(h[pre + "ssn2"], d[3:5]); self.put(h[pre + "ssn4"], d[5:])


def _id(f, facts):
    *_, full, ssn, _ = SC.names(facts)
    f.put(f.map["header"]["name"], full); f.ssn_parts(f.map["header"], ssn)


def il1040(r, facts, Y):
    f = Form("il1040", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    il = facts.get("illinois") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("first", first), ("last", last), ("dob", mmddyyyy(facts.get("taxpayer_date_of_birth"))), ("ssn", ssn),
                 ("street", addr.get("street")), ("apt", addr.get("apt")), ("city", addr.get("city")), ("state", addr.get("state")),
                 ("zip", addr.get("zip")), ("county", il.get("county")), ("email", il.get("email"))):
        f.put(h[k], v)
    if status == "mfj":
        f.put(h["sp_first"], sfirst); f.put(h["sp_last"], slast or last)
        f.put(h["sp_dob"], mmddyyyy(facts.get("spouse_date_of_birth"))); f.put(h["sp_ssn"], sssn)
    f.box(f"status_{status}")
    if facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"):
        f.box("dep_you")
    if facts.get("spouse_claimed_as_dependent"):
        f.box("dep_spouse")
    L = r["lines"]
    for p in L.get("10b_boxes", []):
        f.box(f"over65_{p}")
    for p in L.get("10c_boxes", []):
        f.box(f"blind_{p}")
    for k, v in L.items():
        if k in f.map["lines"] and isinstance(v, int) and not isinstance(v, bool):
            f.amount(f.map["lines"][k], v)
    for k in f.map["zero_shown"]:
        f.amount(f.map["lines"][k], L.get(k, 0), blank_zero=False)
    if L["38"]:
        dd = il.get("direct_deposit") or {}
        if dd.get("routing") and dd.get("account"):
            f.box("refund_dd"); f.put(h["routing"], dd["routing"]); f.put(h["account"], dd["account"])
            f.box("acct_savings" if str(dd.get("type", "")).lower().startswith("s") else "acct_checking")
        else:
            f.box("refund_check")
    hc = il.get("health_coverage")
    if hc:
        for p in ("self", "spouse", "dependents"):
            if (hc.get(p) if isinstance(hc, dict) else True):
                f.box(f"hc_{p}")
    return f


def sched_m(r, facts, Y):
    M = r.get("schedule_m")
    if not M:
        return None
    f = Form("ilm", Y); _id(f, facts)
    il = facts.get("illinois") or {}
    for row, x in zip(f.map["rows13"], il.get("college_savings_contributions") or []):
        f.put(row[0], x.get("account")); f.amount(row[1], x.get("amount"))
        if x.get("gift"):
            f.checks.append((0, "gift_%d" % (f.map["rows13"].index(row) + 1), "/Yes"))
    f.amount(f.map["total13a"], M["13a"])
    for row, x in zip(f.map["rows20"], il.get("able_contributions") or []):
        f.put(row[0], x.get("account")); f.amount(row[1], x.get("amount"))
    f.amount(f.map["total20a"], M["20a"])
    for k, fld in f.map["lines"].items():
        f.amount(fld, M.get(k), blank_zero=k not in ("12", "32", "33", "42"))
    return f


def sched_icr(r, facts, Y):
    I = r.get("schedule_icr")
    if not I:
        return None
    f = Form("ilicr", Y); _id(f, facts)
    il = facts.get("illinois") or {}
    for i, p in enumerate((il.get("properties") or [])[:3]):
        f.put(f.map["county"][i], p.get("county")); f.put(f.map["pin"][i], p.get("pin"))
    for k, fld in f.map["lines"].items():
        f.amount(fld, I.get(k), blank_zero=k not in ("1", "3", "13"))
    kids = il.get("k12_students") or []
    types = {"public": "/Public School", "nonpublic": "/Non-public school", "non-public": "/Non-public school", "home": "/Home school"}
    for row, k in zip(f.map["students"], kids):
        f.put(row["name"], k.get("name")); f.ssn_parts(row, k.get("ssn"))
        f.put(row["grade"], str(k.get("grade", ""))); f.put(row["school"], k.get("school")); f.put(row["city"], k.get("school_city"))
        f.amount(row["tuition"], k.get("expenses"))
        if types.get(str(k.get("school_type", "")).lower()):
            f.checks.append((2, row["type"], types[str(k["school_type"]).lower()]))
    if kids:
        f.amount(f.map["students_total"], I["7a"])
    f.pages = [0, 1] + ([2] if I.get("7a") else [])
    return f


def sched_ee(r, facts, Y):
    E = r.get("schedule_il_e")
    if not E:
        return None
    f = Form("ilee", Y); _id(f, facts)
    deps = facts.get("dependents") or []
    for row, d in zip(f.map["deps"], deps):
        f.put(row["first"], d.get("first_name")); f.put(row["last"], d.get("last_name")); f.put(row["ssn"], d.get("ssn"))
        f.put(row["rel"], d.get("relationship")); f.put(row["dob"], mmddyyyy(d.get("date_of_birth")))
        f.put(row["months"], str(d.get("months_lived_with_you", "")))
        if d.get("full_time_student"):
            f.check(row["student"])
        if d.get("permanently_disabled"):
            f.check(row["disabled"])
    n = len(E["dependents"])
    if n:
        f.put(f.map["dep_count"], str(n)); f.amount(f.map["dep_total"], r["lines"]["10d"])
    e = E["eitc"]
    if e["9"]:
        kids = [d for d in deps if d.get("eic_qualifying", True) and d.get("months_lived_with_you", 12) > 6][:3]
        for row, d in zip(f.map["kids"], kids):
            f.put(row["first"], d.get("first_name")); f.put(row["last"], d.get("last_name")); f.put(row["ssn"], d.get("ssn"))
            f.put(row["rel"], d.get("relationship")); f.put(row["dob"], mmddyyyy(d.get("date_of_birth")))
            f.put(row["months"], str(d.get("months_lived_with_you", "")))
        Lm = f.map["lines"]
        f.amount(Lm["6"], e["6"]); f.amount(Lm["7"], e["7"]); f.put(Lm["8i"], "1"); f.put(Lm["8d"], "000"); f.amount(Lm["9"], e["9"])
        if e["10"]:
            f.box("ctc_child"); f.amount(Lm["11"], e["11"]); f.amount(Lm["12"], e["12"])
    f.pages = [0] + ([1, 2] if e["9"] else [])
    return f


def _dec(f, key, d):
    i, frac = f"{d:.3f}".split(".")
    f.put(f.map["lines"][key + "i"], i); f.put(f.map["lines"][key + "d"], frac)


def sched_cr(r, facts, Y):
    C = r.get("schedule_cr")
    if not C:
        return None
    f = Form("ilcr", Y); _id(f, facts)
    for col in ("A", "B"):
        for k, v in C[col].items():
            f.amount(f.map[col].get(k), v, blank_zero=k not in ("16", "17", "33", "36", "41", "42"))
    if C["A"].get("15"):
        f.put(f.map["other15"], "SEE STATEMENT")
    _dec(f, "43", C["43"]); _dec(f, "53", C["53"])
    for k in ("51", "52", "54", "55"):
        f.amount(f.map["lines"][k], C[k], blank_zero=False)
    return f


def sched_wit(r, facts, Y):
    W = r.get("il_withholding") or []
    if not W:
        return None
    f = Form("ilwit", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    f.put(h["name"], f"{first} {last}".strip()); f.ssn_parts(h, ssn)
    mine = [w for w in W if w.get("person", "taxpayer") != "spouse"][:5]
    sp = [w for w in W if w.get("person") == "spouse"][:5]
    if sp:
        f.put(h["sp_name"], f"{sfirst} {slast}".strip()); f.ssn_parts(h, sssn, "sp_")
    for row, w in list(zip(f.map["rows"][:5], mine)) + list(zip(f.map["rows"][5:], sp)):
        f.put(row["type"], "W-2"); f.put(row["ein"], w.get("ein") or w.get("employer_ein"))
        f.amount(row["fed"], w.get("box1")); f.amount(row["il"], w.get("box16_state_wages")); f.amount(row["wh"], w.get("box17_state_tax"))
    f.amount(f.map["total"], r["lines"]["25"], blank_zero=False)
    return f


def fill(r, facts, tax_year, out_dir, stem="return-il"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Illinois forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, form in (("il1040", il1040(r, facts, tax_year)), ("ilm", sched_m(r, facts, tax_year)), ("ilicr", sched_icr(r, facts, tax_year)),
                      ("ilcr", sched_cr(r, facts, tax_year)), ("ilee", sched_ee(r, facts, tax_year)), ("ilwit", sched_wit(r, facts, tax_year))):
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
