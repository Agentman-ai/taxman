"""Fill the Arizona Department of Revenue's 2025 Form 140, Schedule A, Forms 301, 309, 321, 322, 323, 352 and 140PTC from
az_140.run(). Fields are mapped by name in forms/2025/maps.json. Whole dollars; lines that don't apply are left blank.
Nothing here computes tax.

fill(r, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
"""
import importlib.util, json, os

from pypdf.generic import NameObject, NumberObject, TextStringObject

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


def _root_name(a):
    """The top name of a field whose own name has periods in it, which PDF treats as nested fields."""
    while "/Parent" in a:
        a = a["/Parent"].get_object()
    return str(a.get("/T") or "")


class Form(_StateForm):
    def __init__(self, key, tax_year):
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))
        for page in self.reader.pages:
            for ref in page.get("/Annots") or []:
                a = ref.get_object()
                if _root_name(a) == "Lines 10 and 15":
                    a[NameObject("/F")] = NumberObject(2)       # hidden: Form 309's on-screen hint box, not part of the form
                if key == "scha" and "/T" in a and "/Parent" in a:
                    # The name boxes are children called "1" and "2" (Name_TP.1), the same names as lines 1 and 2: give each its own
                    par = a["/Parent"].get_object()
                    a[NameObject("/T")] = TextStringObject(f"{par['/T']}_{a['/T']}")
                    for k in ("/FT", "/DA", "/Ff", "/MaxLen"):
                        if k in par and k not in a:
                            a[NameObject(k)] = par[k]
                    del a["/Parent"]

    def amount(self, field, v, shown=False):
        if v is None or isinstance(v, bool) or (v == 0 and not shown):
            return
        self.put(field, ("-" if v < 0 else "") + f"{abs(int(v)):,}")

    def lines(self, vals, shown=()):
        for k, fld in self.map["lines"].items():
            v = vals.get(k)
            if isinstance(v, int) and not isinstance(v, bool):
                self.amount(fld, v, k in shown)

    def small(self, field, text, size=9):
        """Text that may be too long for its box, in type just small enough to fit (no smaller than 4.5 points)."""
        text = str(text or "")
        if not text:
            return
        self.put(field, text)
        for page in self.reader.pages:
            for a in page.get("/Annots") or []:
                a = a.get_object()
                if a.get("/T") == field:
                    x0, _, x1, _ = [float(v) for v in a["/Rect"]]
                    fit = (x1 - x0 - 4) / (0.55 * len(text))
                    a[NameObject("/DA")] = TextStringObject(f"/Helv {max(4.5, min(size, fit)):.1f} Tf 0 g")

    def who(self, facts):
        """Name and SSN lines of a schedule or credit form."""
        h = self.map["header"]
        first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
        name = f"{first} {last}".strip()
        self.put(h["name"], name); self.put(h["ssn"], digits(ssn))
        if facts.get("filing_status") == "mfj":
            self.put(h["sp_name"], f"{sfirst} {slast}".strip()); self.put(h["sp_ssn"], digits(sssn))
        if "name2" in h:
            self.put(h["name2"], name); self.put(h["ssn2"], digits(ssn))

    def taxpayer(self, facts):
        """The name and address block of Form 140 and Form 140PTC."""
        h, a = self.map["header"], facts.get("address") or {}
        first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
        self.put(h["first"], first); self.put(h["last"], last); self.put(h["ssn"], digits(ssn))
        if facts.get("filing_status") == "mfj":
            self.put(h["sp_first"], sfirst); self.put(h["sp_last"], slast); self.put(h["sp_ssn"], digits(sssn))
        for k in ("street", "apt", "city", "state", "zip"):
            self.put(h[k], str(a.get(k) or ""))


def f140(r, facts, Y):
    f = Form("140", Y); L = dict(r["lines"]); az = facts.get("arizona") or {}
    f.taxpayer(facts)
    first, last, _, _, _, ssn, _ = SC.names(facts)
    for fld in f.map["pages"]["name"]:
        f.put(fld, f"{first} {last}".strip())
    for fld in f.map["pages"]["ssn"]:
        f.put(fld, digits(ssn))
    status = facts.get("filing_status", "single")
    f.box({"qss": "hoh"}.get(status, status))
    if status in ("hoh", "qss") and (r["dependents"] or r["parents"]):
        d = (r["dependents"] or r["parents"])[0]
        f.small(f.map["header"]["hoh_name"], f"{d['first']} {d['last']}".strip())
    for row, m in zip(r["dependents"], f.map["dependents"]):
        for k in ("first", "last", "relationship", "months"):
            f.small(m[k], row.get(k))
        f.put(m["ssn"], digits(row["ssn"]))
        f.checks.append(tuple(m["a" if row["under_17"] else "b"]))
    if len(r["dependents"]) > 3:
        f.box("more_deps")
    for row, m in zip(r["parents"], f.map["parents"]):
        for k in ("first", "last", "relationship", "months"):
            f.small(m[k], row.get(k))
        f.put(m["ssn"], digits(row["ssn"])); f.checks.append(tuple(m["over"]))
    if len(r["parents"]) > 2:
        f.box("more_parents")
    for row, m in zip(az.get("other_exemptions") or [], f.map["others"]):
        f.small(m["first"], row.get("first_name")); f.small(m["last"], row.get("last_name"))
        kind = {"nursing_care": "c1", "home_care": "c2", "stillborn": "stillborn"}.get(row.get("kind"))
        if kind:
            f.checks.append(tuple(m[kind]))
    f.box("itemized" if r["itemized"] else "standard")
    vals = {**L, **{k: v for k, v in r["other_subtractions"].items()}}
    vals["add_529"] = SC.dollars(az.get("nonqualified_529_withdrawals")); vals["add_other"] = SC.dollars(az.get("other_additions"))
    vals["add_total"], vals["sub_total"] = L["18"], L["36"]
    if r["charitable"]:
        vals.update(r["charitable"]); f.box("44C")
    f.lines(vals, shown=("12", "14", "19", "35", "37", "42", "45", "46", "48", "52", "59"))
    return f


def scha(r, facts, Y):
    A = r.get("schedule_a")
    if not (r["itemized"] and A and (A["9"] or A["10"])):
        return None
    f = Form("scha", Y); h = f.map["header"]
    first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
    f.put(h["name"].replace(".", "_"), f"{first} {last}".strip()); f.put(h["ssn"].replace(".", "_"), digits(ssn))
    if facts.get("filing_status") == "mfj":
        f.put(h["sp_name"], f"{sfirst} {slast}".strip()); f.put(h["sp_ssn"], digits(sssn))
    f.lines(A)
    return f


def f301(r, facts, Y):
    T = r.get("form_301")
    if not T:
        return None
    f = Form("301", Y); f.who(facts); f.lines(T, shown=("33",))
    for k, row in T["available"].items():
        for col, v in row.items():
            f.amount(f.map["available"][k][col], v)
    for k, v in T["used"].items():
        f.amount(f.map["used"][k], v)
    return f


def f309(row, facts, Y):
    f = Form("309", Y); f.who(facts)
    f.put(f.map["state"], row["state"]); f.put(f.map["state2"], row["state"])
    f.small(f.map["lines"]["1"], row["description"])
    f.lines(row, shown=("7", "11", "16", "17"))
    for k, (whole, dec) in f.map["decimals"].items():
        a, b = row[k].split(".")
        f.put(whole, a); f.put(dec, b)
    return f


def _mmdd(s):
    d = digits(s)
    return d[4:8] if len(d) == 8 else ""


def gift(key, r, facts, Y):
    G = r["gift_credits"][key]
    f = Form(key, Y); f.who(facts)
    for part in ("2025", "2026"):
        rows = G[f"rows_{part}"]
        for g, m in zip(rows[:3], f.map[f"rows_{part}"]):
            for k in ("code", "name", "district", "street", "city"):
                if k in m:
                    f.small(m[k], g.get(k))
            f.put(m["date"], _mmdd(g.get("date"))); f.amount(m["amount"], SC.dollars(g["amount"]))
    rest = lambda p: sum(SC.dollars(g["amount"]) for g in G[f"rows_{p}"][3:])
    vals = {"4": rest("2025"), "5": G["total_2025"], "9": rest("2026"), "10": G["total_2026"], "11": G["total"], "12": G["limit"], "13": G["current"], "19": G["carryover"], "20": G["current"], "21": G["carryover"], "22": G["available"]}
    if key == "323" and G["total"] > G["limit"]:
        vals.update({"23": G["total"], "24": G["limit"], "25": G["total"] - G["limit"]})
    f.lines(vals)
    for row in G["carryover_rows"]:
        m = f.map["carry"][str(row["year"])]
        f.amount(m["b"], row["original"]); f.amount(m["c"], row["used"]); f.amount(m["d"], row["available"])
    return f


def ptc(r, facts, Y):
    P = r.get("ptc")
    if not P:
        return None
    f = Form("ptc", Y); f.taxpayer(facts); h = f.map["header"]
    first, last, _, _, _, ssn, _ = SC.names(facts)
    f.put(h["name2"], f"{first} {last}".strip()); f.put(h["ssn2"], digits(ssn))
    dobs = sorted(d for d in (facts.get("taxpayer_date_of_birth"), facts.get("spouse_date_of_birth") if facts.get("filing_status") == "mfj" else None) if d)
    if dobs:
        y, m, d = dobs[0].split("-")
        f.put(h["dob"], m + d + y)
    f.box("own" if P["own"] else "rent")
    senior = bool(r["lines"]["8"]) or bool(dobs and SC.age_at(dobs[0], f"{Y + 1}-01-01") >= 65)
    for b in ("5_yes", "6_yes", "7_yes", "8_yes" if senior else "8_no", "9_yes" if P["ssi"] else "9_no", "alone" if P["alone"] else "with_others"):
        f.box(b)
    f.lines({**P, "J": P["10"]}, shown=("10", "J"))
    for k, cols in f.map["income"].items():
        vals = [P["you"][k], P["spouse"][k], P["others"][k]]
        for fld, v in zip(cols, vals + [sum(vals)]):
            f.amount(fld, v)
    return f


def fill(r, facts, tax_year, out_dir, stem="return-az"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Arizona forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    parts = [("140", f140(r, facts, tax_year), None), ("140ptc", ptc(r, facts, tax_year), None), ("301", f301(r, facts, tax_year), None)]
    parts += [(f"309{i + 1 if i else ''}", f309(row, facts, tax_year), [0]) for i, row in enumerate(r["form_309"])]
    parts += [(k, gift(k, r, facts, tax_year), [0, 1]) for k in r["gift_credits"]]
    sa = scha(r, facts, tax_year)
    parts.append(("140scha", sa, [0]))
    files = [(f.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), pages) for key, f, pages in parts if f is not None]
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
