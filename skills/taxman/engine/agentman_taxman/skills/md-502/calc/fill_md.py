"""Fill the Comptroller of Maryland's 2025 Forms 502, 502B, 502SU, 502R, 502CG, 502CR and PV from md_502.run(). Fields are
mapped by name in forms/2025/maps.json. Whole dollars; lines that don't apply are left blank. Nothing here computes tax.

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


def mdy(iso):
    d = digits(iso)
    return f"{d[4:6]}/{d[6:8]}/{d[:4]}" if len(d) == 8 else ""


class Form(_StateForm):
    def __init__(self, key, tax_year):
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))

    def _widgets(self, field):
        for page in self.reader.pages:
            for a in page.get("/Annots") or []:
                a = a.get_object()
                if field in (a.get("/T"), (a["/Parent"].get_object().get("/T") if "/Parent" in a else None)):
                    yield a

    def amount(self, field, v, shown=False):
        if v is None or isinstance(v, bool) or (v == 0 and not shown):
            return
        text = ("-" if v < 0 else "") + f"{abs(int(v)):,}"
        box = next((a["/Rect"] for a in self._widgets(field)), [0, 0, 0, 0])
        # The boxes start over the printed line number, and qpdf draws left-aligned only: pad amounts to the right (Courier, 6 points a character)
        self.put(field, text.rjust(min(12, int((float(box[2]) - float(box[0]) - 4) // 6))))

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
        for a in self._widgets(field):
            x0, _, x1, _ = [float(v) for v in a["/Rect"]]
            a[NameObject("/DA")] = TextStringObject(f"/Helv {max(4.5, min(size, (x1 - x0 - 4) / (0.55 * len(text)))):.1f} Tf 0 g")

    def who(self, facts):
        """The name and SSN block every Maryland form starts with. A middle initial comes from names.taxpayer_middle."""
        h, nm = self.map["header"], facts.get("names") or {}
        first, last, sfirst, slast, _, ssn, sssn = SC.names(facts)
        self.small(h["first"], first); self.small(h["last"], last); self.put(h["ssn"], digits(ssn))
        if nm.get("taxpayer_middle"):
            self.put(h["mi"], str(nm["taxpayer_middle"])[:1])
        if facts.get("filing_status") == "mfj":
            self.small(h["sp_first"], sfirst); self.small(h["sp_last"], slast); self.put(h["sp_ssn"], digits(sssn))
            if nm.get("spouse_middle"):
                self.put(h["sp_mi"], str(nm["spouse_middle"])[:1])
        for k in ("last2", "last3", "last4"):
            if k in h:
                self.small(h[k], last)
        for k in ("ssn2", "ssn3", "ssn4"):
            if k in h:
                self.put(h[k], digits(ssn))

    def mailing(self, facts):
        h, a = self.map["header"], facts.get("address") or {}
        self.small(h["street"], " ".join(str(x) for x in (a.get("street"), a.get("apt")) if x))
        for k in ("city", "state", "zip"):
            self.put(h[k], str(a.get(k) or "") if k != "zip" else digits(a.get("zip")))


def f502(r, facts, Y):
    f = Form("502", Y); L, md, h = r["lines"], facts.get("maryland") or {}, f.map["header"]
    f.who(facts); f.mailing(facts)
    joint = facts.get("filing_status") == "mfj"
    pl, pa = r["place"], md.get("physical_address") or facts.get("address") or {}
    f.put(h["code"], pl["code"]); f.small(h["subdivision"], pl["subdivision"]); f.small(h["p_county"], pl["county"])
    f.small(h["p_street"], pa.get("street")); f.small(h["p_street2"], pa.get("apt")); f.small(h["p_city"], pa.get("city")); f.put(h["p_zip"], digits(pa.get("zip")))
    f.box(r["filing_status"])
    if r["filing_status"] == "mfs":
        f.put(h["mfs_ssn"], digits((facts.get("ssns") or {}).get("spouse")))
    if L["nA"]:
        f.box("self")
        if joint:
            f.box("spouse")
    for k, on in r["exemption_boxes"].items():
        if on:
            f.box(k)
    f.put(h["nA"], str(L["nA"])); f.put(h["nD"], str(L["nD"]))
    for k in ("nB", "nC"):
        if L[k]:
            f.put(h[k], str(L[k]))
    none = {str(x).strip().lower() for x in md.get("no_health_coverage") or []}
    for p, box, dob in (("taxpayer", "you_uninsured", "dob"), ("spouse", "sp_uninsured", "sp_dob")):
        if p in none:
            f.box(box); f.put(h[dob], mdy(facts.get(f"{p}_date_of_birth")))
    if none and md.get("share_with_health_connection"):
        f.box("share"); f.small(h["email"], md.get("email"))
    if L["1e"]:
        f.put(h["y"], "Y")
    for fld, a in zip(f.map["codes5"], r["additions"]):
        f.put(fld, a["code"])
    for fld, code in zip(f.map["codes13"], r["form_502su"]):
        f.put(fld, code)
    if L["10a"]:
        x = r["form_502r"]["exclusion"]
        if x.get("taxpayer"): f.box("10a_you")
        if x.get("spouse"): f.box("10a_sp")
    f.box("itemized" if r["itemized"] else "standard")
    if L["eic_not_federal"]: f.box("eic_not_federal")
    if L["eic_child"]: f.box("eic_child")
    f.lines(L, shown=("1", "7", "16", "18", "20", "21", "27", "28", "33", "34", "40"))
    if L["local_rate"]:
        f.put(h["rate"], L["local_rate"][-3:])          # ".0" is printed on the form
    for k, (whole, cents) in f.map["cents"].items():
        v = L.get(k)
        if v or k == "46":
            f.amount(whole, v, True); f.put(cents, "00")
    return f


def f502b(r, facts, Y):
    if not r["dependents"]:
        return None
    f = Form("502b", Y); f.who(facts)
    none = {str(x).strip().lower() for x in (facts.get("maryland") or {}).get("no_health_coverage") or []}
    D = r["dependents"]
    f.lines({"1": len(D), "2": sum(1 for d in D if d["over_65"]), "3": r["lines"]["nC"]})
    for d, m in zip(D, f.map["rows"]):
        for k in ("first", "last", "relationship"):
            f.small(m[k], d[k])
        f.put(m["ssn"], digits(d["ssn"])); f.put(m["dob"], mdy(d["dob"]))
        f.checks.append(tuple(m["regular"]))
        if d["over_65"]:
            f.checks.append(tuple(m["over_65"]))
        if d["first"].lower() in none or f"{d['first']} {d['last']}".strip().lower() in none:
            f.checks.append(tuple(m["uninsured"]))
    return f


def f502su(r, facts, Y):
    if not r["form_502su"]:
        return None
    f = Form("502su", Y); f.who(facts)
    f.lines({**r["form_502su"], "total": r["lines"]["13"]})
    return f


def f502r(r, facts, Y):
    R = r["form_502r"]
    if not R:
        return None
    f = Form("502r", Y); f.who(facts); h = f.map["header"]
    for p, k in (("taxpayer", "age"), ("spouse", "sp_age")):
        if R["age"].get(p) is not None:
            f.put(h[k], str(R["age"][p]))
    if R["disabled"].get("taxpayer"): f.box("disabled")
    if R["disabled"].get("spouse"): f.box("sp_disabled")
    vals = {"8": R["8"]}
    for p, x in (("taxpayer", "a"), ("spouse", "b")):
        for ln, row in R["rows"].items():
            vals[ln + x] = row.get(p)
        vals["9" + x], vals["10" + x], vals["11" + x] = R["benefits"].get(p), R["uv"].get(p), R["exclusion"].get(p)
    f.lines(vals, shown=("8",))
    return f


def f502cg(r, facts, Y):
    if not r["form_502cg"]:
        return None
    f = Form("502cg", Y); f.who(facts); f.lines(r["form_502cg"], shown=("8", "9"))
    return f


def part_a(f, a):
    f.put(f.map["header"]["state"], a["state"])
    if a["rate"]:
        f.put(f.map["header"]["rate"], a["rate"][-3:])
    f.lines(a, shown=("A3", "A4", "A10", "A12", "A13"))


def f502cr(r, facts, Y):
    C = r["form_502cr"]
    if not C:
        return None
    f = Form("502cr", Y); f.who(facts); h, md = f.map["header"], facts.get("maryland") or {}
    if len(r["part_a"]) == 1:
        part_a(f, r["part_a"][0])
    f.lines(C)
    if C.get("B3"):
        f.put(h["decimal"], C["B3"])
    for p, k in (("taxpayer", "school_a"), ("spouse", "school_b")):
        t = (md.get("teacher_tuition") or {}).get(p)
        if t and C.get("C2" + k[-1]):
            f.small(h[k], t.get("school"), 7); f.small(h["institution"], t.get("institution"), 7)
    for row, m in zip(r["long_term_care"], f.map["care"]):
        for k in ("name", "age", "relationship"):
            f.small(m[k], row.get(k), 8)
        f.amount(m["premium"], SC.dollars(row["premium"])); f.amount(m["credit"], row["credit"])
    if r["long_term_care"]:
        for i in "1234":
            f.box(f"q{i}_no")
    return f


def pv(r, facts, Y):
    if not r["lines"]["47"]:
        return None
    f = Form("pv", Y); f.who(facts); f.mailing(facts)
    f.box("with_return"); f.put(f.map["header"]["year"], str(Y))
    f.amount(f.map["amount"][0], r["lines"]["47"]); f.put(f.map["amount"][1], "00")
    return f


def fill(r, facts, tax_year, out_dir, stem="return-md"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Maryland forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    more = len(r["dependents"]) > 5
    parts = [("pv", pv(r, facts, tax_year), [0]), ("502", f502(r, facts, tax_year), None), ("502b", f502b(r, facts, tax_year), None if more else [0]), ("502su", f502su(r, facts, tax_year), None),
             ("502r", f502r(r, facts, tax_year), [0]), ("502cg", f502cg(r, facts, tax_year), [0]), ("502cr", f502cr(r, facts, tax_year), [0, 1, 2, 3])]
    if len(r["part_a"]) > 1:                    # several states: one Form 502CR page 1 for each, summed on the first form's Parts AA and BB
        for a in r["part_a"]:
            f = Form("502cr", tax_year); f.who(facts); part_a(f, a)
            parts.append((f"502cr-{a['state'].lower()}", f, [0]))
    files = [(f.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), pages) for key, f, pages in parts if f is not None]
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
