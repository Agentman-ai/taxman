"""Fill the Indiana Department of Revenue's 2025 IT-40 and its schedules from in_it40.run(). Fields are mapped by name in
forms/2025/maps.json. As the booklet asks: capital letters, whole dollars with no commas, and lines that don't apply left
blank. Nothing here computes tax.

fill(r, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
"""
import importlib.util, json, os

from pypdf.generic import NameObject, TextStringObject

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
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))

    def amount(self, field, v, shown=False):
        if v is None or isinstance(v, bool) or (v == 0 and not shown):
            return
        self.put(field, ("-" if v < 0 else "") + str(abs(int(v))))

    def lines(self, vals, shown=()):
        for k, fld in self.map["lines"].items():
            v = vals.get(k)
            if isinstance(v, int) and not isinstance(v, bool):
                self.amount(fld, v, k in shown)

    def small(self, field, text, size=10):
        """Text that may be too long for its box, in type just small enough to fit (no smaller than 4.5 points)."""
        text = str(text or "").upper()
        if not text:
            return
        self.put(field, text)
        for page in self.reader.pages:
            for a in page.get("/Annots") or []:
                a = a.get_object()
                if a.get("/T") == field:
                    x0, _, x1, _ = [float(v) for v in a["/Rect"]]
                    fit = (x1 - x0 - 5) / (0.62 * len(text))
                    if fit < size:
                        a[NameObject("/DA")] = TextStringObject(f"/Helv {max(4.5, fit):.1f} Tf 0 g")

    def parts(self, fields, number):
        d = digits(number)
        if len(d) == 9:
            for fld, part in zip(fields, (d[:3], d[3:5], d[5:])):
                self.put(fld, part)

    def dob(self, fields, iso):
        if iso and len(iso) == 10:
            y, m, d = iso.split("-")
            for fld, part in zip(fields, (m, d, y)):
                self.put(fld, part)

    def who(self, facts):
        first, last, _, _, full, ssn, _ = SC.names(facts)
        self.small(self.map["header"]["name"], full)
        self.parts(self.map["header"]["ssn"], ssn)

    def coded(self, rows):
        for m, row in zip(self.map["others"], rows):
            self.small(m[0], row["name"]); self.put(m[1], row["code"]); self.amount(m[2], row["amount"])


def _split(first):
    """(first name, middle initial) when the given name ends in a single letter."""
    p = str(first or "").split()
    return (" ".join(p[:-1]), p[-1].strip(".")) if len(p) > 1 and len(p[-1].strip(".")) == 1 else (str(first or ""), "")


def it40(r, facts, Y):
    f = Form("it40", Y); h, L = f.map["header"], r["lines"]
    first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
    a = facts.get("address") or {}
    fn, mi = _split(first)
    f.small(h["first"], fn); f.put(h["mi"], mi.upper()); f.small(h["last"], last); f.parts(h["ssn"], ssn)
    if facts.get("filing_status") == "mfj":
        fn, mi = _split(sfirst)
        f.small(h["sp_first"], fn); f.put(h["sp_mi"], mi.upper()); f.small(h["sp_last"], slast); f.parts(h["sp_ssn"], sssn)
    if facts.get("filing_status") == "mfs":
        f.box("mfs")
    f.small(h["street"], " ".join(str(x) for x in (a.get("street"), a.get("apt")) if x))
    for k in ("city", "state", "zip"):
        f.small(h[k], a.get(k))
    CT, W = r["ct40"], r["counties_worked"]
    if CT.get("county"):
        f.put(h["county"], CT["county"][0])
    f.put(h["work"], W["taxpayer"])
    if facts.get("filing_status") == "mfj":
        if CT.get("spouse_county"):
            f.put(h["sp_county"], CT["spouse_county"][0])
        f.put(h["sp_work"], W["spouse"])
    f.lines(L, shown=("1",))
    return f


def sch1(r, facts, Y):
    S = r["schedule_1"]
    if not S:
        return None
    f = Form("sch1", Y); f.who(facts); f.lines(S); f.coded(S["other"])
    return f


def sch2(r, facts, Y):
    S = r["schedule_2"]
    if not S:
        return None
    ind = facts.get("indiana") or {}
    f = Form("sch2", Y); f.who(facts); f.lines(S); f.coded(S["other"][:3]); m = f.map["home"]
    a = facts.get("address") or {}
    same = lambda s: digits(s) and str(s).strip().lower().startswith(str(a.get("street") or "-").strip().lower())
    rents = ind.get("rentals") or []
    if S["1"] and rents:
        x = rents[0]
        if x.get("address") and not same(x["address"]):
            f.small(m["rent_address"], x["address"])
        f.small(m["landlord"], x.get("landlord"))
        f.put(m["rent_months"], str(sum(int(q.get("months") or 0) for q in rents) or "")); f.amount(m["rent_paid"], S["rent_paid"])
    home = ind.get("homeowner") or {}
    if S["2"]:
        if home.get("address") and not same(home["address"]):
            f.small(m["home_address"], home["address"])
        f.put(m["home_months"], str(home.get("months") or 12)); f.amount(m["tax_paid"], S["tax_paid"])
    return f


def sch3(r, facts, Y):
    S = r["schedule_3"]
    f = Form("sch3", Y); f.who(facts); f.lines({**S, "agi": r["lines"]["1"] if S["old"] else 0})
    for p, k in (("taxpayer", "you"), ("spouse", "sp")):
        if p in S["old"]:
            f.box(f"{k}_65")
            if S["x5"]:
                f.box(f"{k}_65_low")
        if p in S["blind"]:
            f.box(f"{k}_blind")
    return f


def in_dep(r, facts, Y):
    D, out = r["in_dep"], []
    for i in range(0, len(D), 4):
        f = Form("dep", Y); f.who(facts)
        for row, m in zip(D[i:i + 4], f.map["rows"]):
            f.small(m["first"], row["first"]); f.small(m["last"], row["last"]); f.parts(m["ssn"], row["ssn"]); f.dob(m["dob"], row["dob"])
            for b in ("E", "F"):
                if row[b]:
                    f.checks.append(tuple(m[b]))
        if i == 0:
            f.lines({"box5": r["schedule_3"]["box5"], "box6": r["schedule_3"]["box6"]})
        out.append(f)
    return out


def in_dep_a(r, facts, Y):
    D = r["in_dep_a"]
    if not D:
        return None
    f = Form("depa", Y); f.who(facts)
    for row, m in zip(D[:5], f.map["rows"]):
        f.small(m["first"], row["first"]); f.small(m["last"], row["last"]); f.parts(m["ssn"], row["ssn"]); f.dob(m["dob"], row["dob"])
        f.checks.append(tuple(m["E"]))
        if facts.get("filing_status") == "mfj" and row["first"].lower() not in {str(x).lower() for x in (facts.get("indiana") or {}).get("adopted_by_taxpayer_only") or []}:
            f.checks.append(tuple(m["F"]))
    f.lines({"box6": r["schedule_3"]["box6a"]})
    return f


def plain(key, field):
    def make(r, facts, Y):
        S = r[field]
        if not S:
            return None
        f = Form(key, Y); f.who(facts); f.lines(S)
        if "others" in f.map:
            f.coded(S.get("other") or [])
        return f
    return make


sch4, sch5, sch6 = plain("sch4", "schedule_4"), plain("sch5", "schedule_5"), plain("sch6", "schedule_6")


def sch7(r, facts, Y):
    f = Form("sch7", Y); f.who(facts); f.box("federal_yes"); L = f.map["lines"]
    for p, k in (("taxpayer", ""), ("spouse", "sp_")):
        x = r["out_of_state_wages"].get(p)
        if x:
            f.put(L[k + "state"], x["state"]); f.amount(L[k + "income"], x["income"])
    if facts.get("extension_filed"):
        f.box("extension")
    return f


def ct40(r, facts, Y):
    f = Form("ct40", Y); f.who(facts); h, CT, a = f.map["header"], r["ct40"], facts.get("address") or {}
    ind = facts.get("indiana") or {}
    people = [("january_1_address", "")] + ([("spouse_january_1_address", "sp_")] if facts.get("filing_status") == "mfj" else [])
    for key, k in people:
        x = ind.get(key) or a
        f.small(h[k + "street"], " ".join(str(q) for q in (x.get("street"), x.get("apt")) if q))
        for z in ("city", "state", "zip"):
            f.small(h[k + z], x.get(z))
    f.lines(CT)
    for k in ("2A", "2B"):
        if CT.get(k):
            f.put(f.map["lines"][k], CT[k].split(".")[1])
    return f


def in_w(r, facts, Y):
    W, out = r["in_w"], []
    _, _, _, _, _, ssn, sssn = SC.names(facts)
    for i in range(0, len(W), 25):
        f = Form("inw", Y); f.who(facts)
        for row, m in zip(W[i:i + 25], f.map["rows"]):
            f.put(m["ssn"], digits(sssn if row["who"] == "spouse" else ssn)); f.put(m["form"], row["form"]); f.put(m["ein"], digits(row["ein"])); f.put(m["county"], row["county"])
            for k in ("state_income", "state_tax", "local_income", "local_tax"):
                f.amount(m[k], row[k])
        if i == 0:
            f.lines({"26": sum(w["state_tax"] for w in W), "27": sum(w["local_tax"] for w in W)})
        out.append(f)
    return out


def in_eic(r, facts, Y):
    E = r["in_eic"]
    if not E:
        return None
    f = Form("ineic", Y); f.who(facts); f.lines(E)
    for row, m in zip(E["children"], f.map["children"]):
        f.small(m["first"], row["first"]); f.small(m["last"], row["last"]); f.parts(m["ssn"], row["ssn"])
        for b in ("B1", "B2", "B3"):
            f.put(m[b], row[b])
    return f


def in_529(r, facts, Y):
    P = r["in_529"]
    if not P:
        return None
    f = Form("in529", Y); f.who(facts); f.lines(P)
    for row, m in zip(P["rows"][:9], f.map["rows"]):
        if row.get("not_owner"):
            f.checks.append(tuple(m["not_owner"]))
        f.amount(m["higher_education"], SC.dollars(row.get("higher_education"))); f.amount(m["k12"], SC.dollars(row.get("k12")))
    return f


def cc_40(r, facts, Y):
    C = r["cc_40"]
    if not C:
        return None
    f = Form("cc40", Y); f.who(facts); f.box("individual")
    col = "B" if facts.get("filing_status") == "mfj" else "A"
    f.lines({k + col: C[k] for k in ("1", "2", "4", "5", "6")})
    for row, m in zip(C["rows"][:5], f.map["rows"]):
        f.small(m["name"], row.get("name")); f.put(m["code"], str(row.get("code") or "")); f.amount(m["amount"], SC.dollars(row.get("amount")))
        d = str(row.get("date") or "")
        if len(d) == 10:
            f.put(m["date"], f"{d[5:7]}/{d[8:]}/{d[:4]}")
    return f


def fill(r, facts, tax_year, out_dir, stem="return-in"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Indiana forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    one = lambda key, fn: [(key, fn(r, facts, tax_year))]
    many = lambda key, fn: [(f"{key}{i + 1 if i else ''}", f) for i, f in enumerate(fn(r, facts, tax_year))]
    parts = one("it40", it40) + one("sch1", sch1) + one("sch2", sch2) + one("sch3", sch3) + many("indep", in_dep) + one("indepa", in_dep_a) + one("sch4", sch4) + one("sch5", sch5) + one("sch6", sch6) + \
        one("sch7", sch7) + one("ct40", ct40) + one("ineic", in_eic) + one("in529", in_529) + one("cc40", cc_40) + many("inw", in_w)
    pages = {"ct40": [0], "ineic": [0], "in529": [0], "cc40": [0]}       # the back of these is instructions or a rate chart
    files = [(f.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), pages.get(key)) for key, f in parts if f is not None]
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
