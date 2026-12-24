"""Fill the Michigan Department of Treasury's 2025 MI-1040, Schedule 1, Schedule W, Form 4884 and MI-1040CR from
mi_1040.run(). Fields are mapped by name in forms/2025/maps.json. As the book asks: capital letters, whole dollars with
no commas, and lines that don't apply left blank. Nothing here computes tax.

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


def _year(facts, p):
    return (facts.get(f"{p}_date_of_birth") or "")[:4]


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

    def ssn(self, key, number):
        d = digits(number)
        if len(d) == 9:
            for fld, part in zip(self.map["header"][key], (d[:3], d[3:5], d[5:])):
                self.put(fld, part)

    def who(self, facts, spouse=True):
        h = self.map["header"]
        first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
        self.put(h["first"], first.upper()); self.put(h["last"], last.upper()); self.ssn("ssn", ssn)
        if spouse and "sp_first" in h and facts.get("filing_status") == "mfj":
            self.put(h["sp_first"], sfirst.upper()); self.put(h["sp_last"], slast.upper()); self.ssn("sp_ssn", sssn)

    def address(self, facts, r):
        h, a = self.map["header"], facts.get("address") or {}
        street = " ".join(str(x) for x in (a.get("street"), a.get("apt")) if x)
        for k, v in (("street", street), ("city", a.get("city")), ("state", a.get("state")), ("zip", a.get("zip"))):
            self.put(h[k], str(v or "").upper())
        self.put(h["school"], r["lines"].get("school_district") or "")


def mi1040(r, facts, Y):
    f = Form("mi1040", Y); L = r["lines"]
    f.who(facts); f.address(facts, r)
    status = facts.get("filing_status", "single")
    f.box(status if status in ("mfj", "mfs") else "single")      # Michigan has no head of household status
    if status == "mfs":
        _, _, sfirst, slast, _, _, sssn = SC.names(facts)
        f.put(f.map["header"]["mfs_name"], f"{sfirst} {slast}".strip().upper()); f.ssn("sp_ssn", sssn)
    f.box("resident")
    if L["9e"]:
        f.box("dependent")
    if L["40"]:
        f.box("digital")
    f.lines(L, shown=("9a_n", "10", "14", "16", "17", "21", "24", "25") + (("9a",) if L["9e"] else ()))
    return f


def sch1(r, facts, Y):
    S = r.get("schedule_1")
    if not S:
        return None
    f = Form("sch1", Y); f.who(facts); f.lines(S)
    mi = facts.get("michigan") or {}
    if S["8"]:
        f.put(f.map["lines"]["8_desc"], str(mi.get("other_additions_description") or "").upper()[:40])
    if S["13"]:
        f.small(f.map["lines"]["13_desc"], mi.get("out_of_state_income_description") or "RENT OR BUSINESS INCOME, OTHER STATE")
    if S["23"]:
        f.put(f.map["lines"]["23_desc"], str(mi.get("other_subtractions_description") or ("WAGERING LOSSES" if mi.get("wagering_losses_deducted") else "")).upper()[:30])
    if any(S[k] for k in ("25", "26", "27", "28")):
        for p, boxes in (("taxpayer", ("24A", "24B", "C", "D")), ("spouse", ("24E", "24F", "G", "H"))):
            if p == "spouse" and facts.get("filing_status") != "mfj" or not _year(facts, p):
                continue
            f.put(f.map["lines"][boxes[0]], _year(facts, p))
            f.put(f.map["lines"][boxes[1]], str(Y - int(_year(facts, p))))
            if r["box_24"]["C"].get(p):
                f.box(boxes[2])
            if r["box_24"]["D"].get(p):
                f.box(boxes[3])
    return f


def schw(r, facts, Y):
    """One Schedule W for every five W-2s and five other statements; the last one carries the totals."""
    W = r.get("schedule_w")
    if not W:
        return []
    n = max(1, -(-len(W["t1"]) // 5), -(-len(W["t2"]) // 5))
    out = []
    for i in range(n):
        f = Form("schw", Y); f.who(facts)
        for t in ("t1", "t2"):
            for j, row in enumerate(W[t][i * 5:i * 5 + 5]):
                m = f.map[t][j]
                f.box(f"{t}_{j + 1}_{row['who']}")
                f.put(m["ein"], row["ein"]); f.small(m["name"], row["name"])
                f.amount(m["amount"], row["amount"]); f.amount(m["tax"], row["tax"], shown=True)
        if n == i + 1:
            more = {f"{t}_more": sum(row["tax"] for row in W[t][:i * 5]) for t in ("t1", "t2")}     # subtotals of the earlier Schedules W
            f.lines({**W, **more})
        out.append(f)
    return out


def f4884(r, facts, Y):
    P = r.get("form_4884")
    if not P:
        return None
    f = Form("4884", Y); f.who(facts); h = f.map["header"]
    f.put(h["born"], _year(facts, "taxpayer"))
    if facts.get("filing_status") == "mfj":
        f.put(h["sp_born"], _year(facts, "spouse"))
    if P["police_fire"]:
        f.box("6a")
    if P["box_6b"]:
        f.box("6b")
    for i, row in enumerate(P["rows"][:8]):
        m = f.map["rows"][i]
        f.box(("private_" if row["type"] == "private" else "public_") + str(i + 1))
        f.put(m["ein"], row["ein"]); f.put(m["code"], row["code"]); f.small(m["payer"], row["payer"]); f.amount(m["amount"], row["amount"])
    f.lines(P, shown=("10", "12", "14") if P["section"] == "A" else ())
    return f


def cr(r, facts, Y):
    R = r.get("cr")
    if not R:
        return None
    f = Form("cr", Y); f.who(facts); f.address(facts, r)
    f.box("mfj" if facts.get("filing_status") == "mfj" else "single"); f.box("resident")
    for k in ("5a", "5b"):
        if R[k]:
            f.box(k)
    f.lines(R, shown=("33", "34", "35"))
    H = (facts.get("michigan") or {}).get("household") or {}
    if R["25"]:
        f.put(f.map["lines"]["25_desc"], str(H.get("other_nontaxable_description") or "").upper()[:20])
    if R["30"]:
        f.put(f.map["lines"]["30_desc"], "FEDERAL SCHEDULE 1 ADJUSTMENTS")
    if R["rentals"]:
        for i, row in enumerate(R["rentals"][:2]):
            m = f.map["rentals"][i]
            f.small(m["address"], row.get("address")); f.small(m["landlord"], row.get("landlord"))
            f.put(m["months"], str(row.get("months") or "")); f.amount(m["rent"], SC.dollars(row.get("monthly_rent"))); f.amount(m["total"], row["total"])
        f.amount(f.map["lines"]["53"], R["11"])
    return f


def fill(r, facts, tax_year, out_dir, stem="return-mi"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Michigan forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    parts = [("mi1040", mi1040(r, facts, tax_year), None), ("sch1", sch1(r, facts, tax_year), None), ("4884", f4884(r, facts, tax_year), None)]
    parts += [(f"schw{i + 1 if i else ''}", f, [0]) for i, f in enumerate(schw(r, facts, tax_year))]     # page 2 is instructions
    parts += [("mi1040cr", cr(r, facts, tax_year), None)]
    files = [(f.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), pages) for key, f, pages in parts if f is not None]
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
