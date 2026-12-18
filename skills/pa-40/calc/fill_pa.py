"""Fill the Department of Revenue's fillable 2025 PA-40 and its schedules (A, B, D, E, T, O, SP, DC, G-L) from
pa_40.run(). Fields are mapped by position in forms/2025/maps.json (the schedules' field names don't always match
their lines). Amounts are whole dollars shown with .00, as the forms' own formatting shows them; a loss is entered as
a positive amount with the LOSS oval filled. Nothing here computes tax.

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


def amt(v, blank_zero=True):
    if v is None or (v == 0 and blank_zero):
        return ""
    return f"{abs(int(v)):,}.00"


def mmddyy(d):
    if not d or str(d).upper() in ("VARIOUS", "INHERITED"):
        return str(d or "").upper()[:8]
    x = date.fromisoformat(str(d))
    return x.strftime("%m/%d/%y")


class Form(_StateForm):
    def __init__(self, key, tax_year):
        self.key = key
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))
        self.pages = mp.get("pages")

    def amount(self, field, v, blank_zero=True):
        self.put(field, amt(v, blank_zero))

    def check(self, cb):
        if cb:
            self.checks.append(tuple(cb))


def _id(f, facts, name_key="name", ssn_key="ssn"):
    *_, full, ssn, _ = SC.names(facts)
    h = f.map["header"]
    f.put(h[name_key], full); f.put(h[ssn_key], ssn)


def _who(f, who, m=None):
    m = m or f.map["checkboxes"]
    f.check(m.get(f"who_{who}"))


def pa40(r, facts, Y):
    f = Form("pa40", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    pa = facts.get("pennsylvania") or {}
    addr = facts.get("address") or {}
    status = r["pa_status"]
    for k, v in (("ssn", ssn), ("last", last.upper()), ("first", first.upper()), ("street", (addr.get("street") or "").upper()),
                 ("street2", (addr.get("apt") or "").upper()), ("city", (addr.get("city") or "").upper()), ("state", (addr.get("state") or "").upper()),
                 ("zip", addr.get("zip")), ("phone", pa.get("phone")), ("school_code", pa.get("school_code")),
                 ("school_district", (pa.get("school_district") or "").upper()), ("page2_name", full),
                 ("occupation", (pa.get("occupation") or {}).get("taxpayer") if isinstance(pa.get("occupation"), dict) else pa.get("occupation"))):
        f.put(h[k], v)
    if status in ("J", "M"):
        f.put(h["sp_ssn"], sssn); f.put(h["sp_first"], sfirst.upper())
        if slast and slast != last:
            f.put(h["sp_last"], slast.upper())
        if isinstance(pa.get("occupation"), dict):
            f.put(h["sp_occupation"], pa["occupation"].get("spouse"))
    f.box("resident"); f.box(f"status_{status}")
    L = r["lines"]
    vals = {k: v for k, v in L.items() if k in f.map["lines"] and isinstance(v, int) and not isinstance(v, bool)}
    for k, v in vals.items():
        f.amount(f.map["lines"][k], v)
    for k in f.map["zero_shown"]:
        f.amount(f.map["lines"][k], L.get(k, 0), blank_zero=False)
    for n in ("4", "5", "6"):
        if L.get(n, 0) < 0:
            f.box(f"loss_{n}")
    if L.get("10_code"):
        f.put(h["deduction_code"], L["10_code"])
    if L.get("21"):
        f.box({"U": "sp_U", "M": "sp_M", "D": "sp_D"}[L["19a"]])
        f.put(h["dependents_19b"], str(L["19b"]))
    for n in ("32", "33", "34", "35", "36"):
        if L.get(n + "_code"):
            f.put(f.map["lines"][n + "_code"], str(L[n + "_code"]))
    return f


def sched_a(r, facts, Y):
    if not r.get("schedule_a"):
        return None
    f = Form("pa40a", Y); _id(f, facts)
    _who(f, "joint" if facts.get("filing_status") == "mfj" else "taxpayer")
    for k, v in r["schedule_a"].items():
        if k in f.map["lines"]:
            f.amount(f.map["lines"][k], v, blank_zero=k != "16")
    f.pages = [0]
    return f


def sched_b(r, facts, Y):
    if not r.get("schedule_b"):
        return None
    f = Form("pa40b", Y); _id(f, facts)
    _who(f, "joint" if facts.get("filing_status") == "mfj" else "taxpayer")
    for k, v in r["schedule_b"].items():
        if k in f.map["lines"]:
            f.amount(f.map["lines"][k], v, blank_zero=k != "12")
    f.pages = [0]
    return f


def sched_d(r, facts, Y):
    """One PA Schedule D per owner (taxpayer, spouse, joint), as the schedule requires when spouses report separately."""
    D_ = r.get("schedule_d")
    if not D_:
        return []
    out = []
    owners = sorted({x["owner"] for x in D_["rows"]}, key=["taxpayer", "spouse", "joint"].index)
    for who in owners:
        rows = [x for x in D_["rows"] if x["owner"] == who]
        f = Form("pa40d", Y); _id(f, facts)
        _who(f, who)
        f.box("digital_yes" if facts.get("digital_assets") else "digital_no")
        slots = f.map["rows"]
        shown = rows if len(rows) <= len(slots) else rows[:len(slots) - 1] + [{
            "description": f"{len(rows) - len(slots) + 1} OTHER SALES - SEE STATEMENT", "date_acquired": "VARIOUS", "date_sold": "VARIOUS",
            "proceeds": sum(x["proceeds"] for x in rows[len(slots) - 1:]), "basis": sum(x["basis"] for x in rows[len(slots) - 1:]),
            "gain": sum(x["gain"] for x in rows[len(slots) - 1:])}]
        for slot, x in zip(slots, shown):
            f.put(slot["a"], str(x["description"])[:40]); f.put(slot["b"], mmddyy(x["date_acquired"])); f.put(slot["c"], mmddyy(x["date_sold"]))
            f.amount(slot["d"], x["proceeds"], False); f.amount(slot["e"], x["basis"], False); f.amount(slot["f"], x["gain"], False)
            if x["gain"] < 0:
                f.check(slot["loss"])
        net = sum(x["gain"] for x in rows)
        for k in ("3", "12"):
            f.amount(f.map["lines"][k], net, blank_zero=False)
            if net < 0:
                f.box(f"loss_{k}")
        out.append(f)
    return out


def sched_e(r, facts, Y):
    E = r.get("schedule_e")
    if not E:
        return []
    out = []
    props = E["properties"]
    for start in range(0, len(props), 3):
        f = Form("pa40e", Y); _id(f, facts)
        f.box("broker_no")
        group = props[start:start + 3]
        for slot, p in zip(f.map["properties"], group):
            src = p["lines"]
            f.put(slot["address"], p.get("name")); f.put(slot["type"], {"1": "1", "2": "2", "3": "3", "4": "4", "5": "5", "6": "6"}.get(str(p.get("type")), "1"))
            f.check(slot["for_profit_yes"]); f.check(slot[f"who_{p['owner']}"])
            f.check(slot["in_pa_yes"] if (facts.get("pennsylvania") or {}).get("rental_in_pa", True) and "PA" in str(p.get("name", "")).upper().split()[-2:] else slot["in_pa_no"])
            f.check(slot["short_no"])
            pl = {"1": src.get("3"), "2": src.get("4")}
            for fed_l, pa_l in zip(range(5, 18), range(3, 16)):
                pl[str(pa_l)] = src.get(str(fed_l))
            pl["16"] = src.get("18"); pl["17"] = 0; pl["18"] = src.get("19")
            pl["19"] = sum(int(pl[str(k)] or 0) for k in range(3, 19))
            net = int(pl["1"] or 0) + int(pl["2"] or 0) - pl["19"]
            for k, v in pl.items():
                f.amount(slot["lines"][k], v)
            if net >= 0:
                f.amount(slot["lines"]["20"], net, blank_zero=False)
            else:
                f.amount(slot["lines"]["21"], net); f.check(slot["loss_21"])
        if start + 3 >= len(props):
            tot = sum(p["net"] for p in props)
            for k in ("23", "25"):
                f.amount(f.map["lines"][k], tot, blank_zero=False)
                if tot < 0:
                    f.box(f"loss_{k}")
        out.append(f)
    return out


def sched_t(r, facts, Y):
    T = r.get("schedule_t")
    if not T:
        return None
    f = Form("pa40t", Y); _id(f, facts)
    for p in ("taxpayer", "spouse"):
        for k, v in T[p].items():
            f.amount(f.map[p][k], v)
    f.amount(f.map["lines"]["6"], r["lines"]["8"], blank_zero=False)
    f.amount(f.map["lines"]["7"], dollars((facts.get("pennsylvania") or {}).get("gambling_withholding")))
    return f


def dollars(v):
    return SC.dollars(v)


def sched_o(r, facts, Y):
    O = r.get("schedule_o")
    if not O:
        return None
    f = Form("pa40o", Y); _id(f, facts)
    for slots, rows in ((f.map["r529"], O["1"]), (f.map["able"], O["3"])):
        for s, x in zip(slots, rows):
            f.put(s["name"], x["beneficiary"]); f.put(s["ssn"], x.get("ssn"))
            f.amount(s["taxpayer"], x["taxpayer"]); f.amount(s["spouse"], x["spouse"])
    for p in ("taxpayer", "spouse"):
        for k, v in O["cols"][p].items():
            if k in f.map[p]:
                f.amount(f.map[p][k], v)
    f.amount(f.map["lines"]["11"], O["11"], blank_zero=False)
    return f


def sched_sp(r, facts, Y):
    S = r.get("schedule_sp")
    if not S:
        return None
    f = Form("pa40sp", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    f.put(h["name"], f"{first} {last}".strip()); f.put(h["ssn"], ssn); f.put(h["p2_name"], f"{first} {last}".strip()); f.put(h["p2_ssn"], ssn)
    f.box("q1_no")
    if S["status_code"] == "M":
        f.put(h["sp_name"], f"{sfirst} {slast}".strip()); f.put(h["sp_ssn"], sssn); f.box("s3"); f.box("s3a")
    else:
        f.box("s1"); f.box("s1a")
    yend = date(Y, 12, 31)
    for slot, d in zip(f.map["dependents"], S["children"][:9]):
        dob = d.get("date_of_birth")
        age = (yend.year - date.fromisoformat(dob).year) if dob else ""
        f.put(slot["name"], f"{d.get('first_name', '')} {d.get('last_name', '')}".strip()); f.put(slot["age"], str(age))
        f.put(slot["relationship"], (d.get("relationship") or "").upper()); f.put(slot["ssn"], d.get("ssn"))
    f.put(h["dependents_2"], str(S["2"]))
    A = f.map["colA"]
    f.amount(A["1"], S["1"], False)
    for k in ("2", "3", "4", "5", "6", "7", "8", "9", "10"):
        f.amount(A[k], S[k + "x"], False)
    f.amount(A["11"], S["11"], False)
    for k in ("12", "13", "14", "16"):
        f.amount(f.map["lines"][k], S[k], False)
    f.put(f.map["lines"]["15"], f"{S['15']:.2f}".lstrip("0") if S["15"] < 1 else "1.00")
    return f


def sched_dc(r, facts, Y):
    DC = r.get("schedule_dc")
    if not DC:
        return None
    f = Form("pa40dc", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    f.put(h["name"], full); f.put(h["ssn"], ssn)
    if facts.get("filing_status") == "mfj":
        f.put(h["sp_name"], f"{sfirst} {slast}".strip()); f.put(h["sp_ssn"], sssn)
    cc = facts.get("child_care") or {}
    for slot, pv in zip(f.map["providers"], cc.get("providers") or []):
        f.put(slot["name"], pv.get("name")); f.put(slot["address"], pv.get("address")); f.put(slot["tin"], pv.get("tin") or pv.get("ssn"))
        f.amount(slot["amount"], pv.get("amount") or (cc.get("expenses_paid") if len(cc.get("providers") or []) == 1 else None))
        if pv.get("tin") and "-" in str(pv.get("tin"))[:3]:
            f.check(slot["ein"])
    kids = [d for d in facts.get("dependents") or [] if d.get("date_of_birth") and date.fromisoformat(d["date_of_birth"]) > date(Y - 13, 12, 31)]
    for slot, d in zip(f.map["persons"], kids[:DC["1"]]):
        f.put(slot["first"], d.get("first_name")); f.put(slot["last"], d.get("last_name"))
        f.put(slot["dob"], date.fromisoformat(d["date_of_birth"]).strftime("%m/%d/%Y")); f.put(slot["ssn"], d.get("ssn"))
        f.check(slot["ssn_box"]); f.put(slot["relationship"], (d.get("relationship") or "").upper())
    if DC["1"] == 1 and kids:
        f.amount(f.map["persons"][0]["expenses"], dollars(cc.get("expenses_paid")))
    f.put(f.map["lines"]["1"], str(DC["1"]))
    f.amount(f.map["lines"]["2"], DC["2"], False)
    return f


def sched_gl(r, facts, Y):
    out = []
    for G in r.get("schedule_gl") or []:
        f = Form("pa40gl", Y)
        h = f.map["header"]
        first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
        f.put(h["year"], str(Y)[-2:]); f.put(h["name"], full); f.put(h["ssn"], ssn); f.put(h["state"], G["state"].upper())
        lm = f.map["lines"]
        for col in ("A", "B", "C"):
            for k, v in G[col].items():
                if f"{col}{k}" in lm:
                    f.amount(lm[f"{col}{k}"], v, False)
            if "2c" in G[col] and col in "AB" and f"{col}2a" in lm:
                f.amount(lm[f"{col}2a"], G[col]["2c"], False)
        for k in ("3", "4a", "4b", "4c", "4d", "4e", "5", "6"):
            f.amount(lm[k], G[k], blank_zero=k != "4d")
        f.amount(lm["s3_1"], G["s3_1"], False); f.amount(lm["s3_2"], G["s3_2"], False)
        i3, d3 = f"{G['s3_3']:.6f}".split(".")
        f.put(lm["s3_3i"], i3); f.put(lm["s3_3"], d3)
        if G["s3_3"] < 1:
            i4, d4 = f"{G['s3_4']:.6f}".split(".")
            f.put(lm["s3_4i"], i4); f.put(lm["s3_4"], d4); f.amount(lm["s3_5"], G["4d"], False)
        out.append(f)
    return out


def fill(r, facts, tax_year, out_dir, stem="return-pa"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Pennsylvania forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    built = [("pa40", [pa40(r, facts, tax_year)]), ("pa40a", [sched_a(r, facts, tax_year)]), ("pa40b", [sched_b(r, facts, tax_year)]),
             ("pa40d", sched_d(r, facts, tax_year)), ("pa40e", sched_e(r, facts, tax_year)), ("pa40t", [sched_t(r, facts, tax_year)]),
             ("pa40o", [sched_o(r, facts, tax_year)]), ("pa40gl", sched_gl(r, facts, tax_year)), ("pa40sp", [sched_sp(r, facts, tax_year)]),
             ("pa40dc", [sched_dc(r, facts, tax_year)])]
    for key, forms in built:
        forms = [x for x in forms if x is not None]
        for i, form in enumerate(forms):
            name = f"{stem}-{key}" + (f"-{i + 1}" if len(forms) > 1 else "") + ".pdf"
            files.append((form.write(os.path.join(out_dir, name)), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
