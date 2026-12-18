"""Fill the official IRS fillable PDFs from a return-prep pipeline result.

fill_return(result, facts, tax_year, out_dir) -> {"packet": path, "files": [paths], "skipped": [...]}

result is what tax-benchmark/harness/pipeline.py run() returns: "lines" (Form 1040 by line number) and
"forms" (each schedule's own lines). facts is the fixture's "facts" block (names, SSNs, payers, dependents).
Amounts go in as whole dollars (the IRS lets you round every amount on the return to whole dollars), losses in
parentheses, zeros left blank. Nothing here computes tax: a number the skills didn't produce is left empty.
"""
import json, os, re
from decimal import Decimal, ROUND_HALF_UP
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
# The blank IRS PDFs and their field maps live in the irs-forms library skill (a sibling folder), or wherever
# TAXSKILLS_IRS_FORMS_LIBRARY points.
LIBRARY = os.environ.get("TAXSKILLS_IRS_FORMS_LIBRARY") or os.path.join(ROOT, "..", "irs-forms")


def _maps(tax_year):
    return json.load(open(os.path.join(LIBRARY, "maps", str(tax_year), "maps.json")))


def load_map(name, tax_year):
    return _maps(tax_year)["forms"][name]


def _qualified(a):
    """A field's full name: its /T and every parent's, joined by periods."""
    parts, o = [], a
    while o is not None:
        if o.get("/T") is not None:
            parts.append(str(o["/T"]))
        o = o.get("/Parent")
        o = o.get_object() if o is not None else None
    return ".".join(reversed(parts))


def money(v, blank_zero=True):
    """Whole dollars, comma grouped; negatives in parentheses; 0 and None blank."""
    if v is None or v == "" or isinstance(v, bool):
        return ""
    try:
        d = Decimal(str(v)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    except Exception:
        return str(v)
    if d == 0 and blank_zero:
        return ""
    s = f"{abs(int(d)):,}"
    return f"({s})" if d < 0 else s


def days(v):
    return "" if v in (None, 0, "") else str(int(v))


def mmddyyyy(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", str(s or ""))
    return f"{m.group(2)}/{m.group(3)}/{m.group(1)}" if m else str(s or "")


def forms_dir(tax_year):
    return os.environ.get("TAXSKILLS_IRS_FORMS") or os.path.join(LIBRARY, "forms", str(tax_year))


def check_forms(tax_year):
    """Every PDF present and identical to the revision the maps were made from."""
    import hashlib
    src = _maps(tax_year)["sources"]["forms"]
    problems = []
    for name, s in src.items():
        p = os.path.join(forms_dir(tax_year), name)
        if not os.path.exists(p):
            problems.append(f"{name}: missing; download {s['url']}")
        elif hashlib.sha256(open(p, "rb").read()).hexdigest() != s["sha256"]:
            problems.append(f"{name}: a different revision than the one mapped; field positions may differ")
    return problems


class Form:
    """One instance of one IRS PDF."""

    def __init__(self, mp, tax_year):
        self.map = mp
        self.reader = PdfReader(os.path.join(forms_dir(tax_year), mp["pdf"]))
        self.text = {}      # partial field name -> value
        self.checks = []    # (page, partial name, on-state)
        self.pages = None   # page indexes to keep in the packet (None: all)

    def put(self, field, value):
        if field and value not in (None, ""):
            if field in self.map.get("paren_fields", ()) and isinstance(value, str):
                value = value.strip("()")   # the form prints the parentheses
            self.text[field] = value

    def check(self, key):
        cb = self.map.get("checkboxes", {}).get(key) or next(
            (part["checkboxes"][key] for part in (self.map.get("part_v"), self.map.get("part_vi")) if isinstance(part, dict) and key in part.get("checkboxes", {})), None)
        if cb:
            self.checks.append(tuple(cb))

    def check_raw(self, page, name, state):
        self.checks.append((page, name, state))

    def lines(self, values, skip=()):
        for ln, field in self.map.get("lines", {}).items():
            if ln in values and ln not in skip and not isinstance(values[ln], (dict, list, bool)):
                self.put(field, money(values[ln]))

    def write(self, path, flatten=False):
        w = PdfWriter(clone_from=self.reader)
        for i, page in enumerate(w.pages):
            names = set()
            for a in page.get("/Annots") or []:
                a = a.get_object()
                par = a.get("/Parent")
                names.add(str(a.get("/T") or (par.get_object().get("/T") if par else "")))
                names.add(_qualified(a))     # a widget under parent fields (NY IT-203 item I; PA names with periods nest)
            vals = {k: v for k, v in self.text.items() if k in names}
            if vals:
                w.update_page_form_field_values(page, vals, auto_regenerate=False, flatten=False)
        for pg, name, state in self.checks:
            for a in w.pages[pg].get("/Annots") or []:
                a = a.get_object()
                par = a.get("/Parent")
                parent = par.get_object() if par else None
                t = str(a.get("/T") or (parent.get("/T") if parent else ""))
                pt = str(parent.get("/T")) if parent is not None else ""
                q = _qualified(a) if a.get("/T") is not None else _qualified(parent) if parent is not None else ""
                if not (t == name or t.startswith(name + "[") or pt == name or pt.startswith(name + "[") or q == name):
                    continue
                states = [k for k in (a.get("/AP", {}).get("/N", {}) or {}).keys() if k != "/Off"]
                on = state in states
                a[NameObject("/AS")] = NameObject(state if on else "/Off")
                if on:
                    a[NameObject("/V")] = NameObject(state)
                    # The value belongs to the field: the parent only when the widget is an unnamed kid of it. A widget with
                    # its own name is the field, and its parent is a container (Page1[0]) whose /V every empty field inherits.
                    if parent is not None and a.get("/T") is None:
                        parent[NameObject("/V")] = NameObject(state)
        w.set_need_appearances_writer(True)
        if flatten:
            for page in w.pages:
                w.update_page_form_field_values(page, {}, auto_regenerate=False, flatten=True)
        with open(path, "wb") as fh:
            w.write(fh)
        return path


def _header(form, facts, person="taxpayer"):
    h = form.map.get("header", {})
    nm = facts.get("names") or {}
    full = " ".join(x for x in (nm.get("taxpayer_first"), nm.get("taxpayer_last")) if x)
    if facts.get("filing_status") == "mfj" and nm.get("spouse_first"):
        full = f"{nm.get('taxpayer_first', '')} & {nm.get('spouse_first')} {nm.get('spouse_last') or nm.get('taxpayer_last', '')}".strip()
    if person == "spouse":
        full = " ".join(x for x in (nm.get("spouse_first"), nm.get("spouse_last") or nm.get("taxpayer_last")) if x)
    ssn = (facts.get("ssns") or {}).get(person, "")
    for k in ("name", "name_p2"):
        form.put(h.get(k), full)
    for k in ("ssn", "ssn_p2"):
        form.put(h.get(k), ssn)


def form_1040(result, facts, Y):
    f = Form(load_map("form_1040", Y), Y)
    h = f.map["header"]
    nm, ss, ad = facts.get("names") or {}, facts.get("ssns") or {}, facts.get("address") or {}
    for k, src in (("first_name", nm.get("taxpayer_first")), ("last_name", nm.get("taxpayer_last")), ("ssn", ss.get("taxpayer")),
                   ("spouse_first_name", nm.get("spouse_first")), ("spouse_last_name", nm.get("spouse_last") or (nm.get("taxpayer_last") if nm.get("spouse_first") else None)), ("spouse_ssn", ss.get("spouse")),
                   ("street", ad.get("street")), ("apt", ad.get("apt")), ("city", ad.get("city")), ("state", ad.get("state")), ("zip", ad.get("zip"))):
        f.put(h[k], src)
    f.check("filing_status." + facts["filing_status"])
    if facts.get("main_home_in_us"):
        f.check("main_home_in_us")
    f.lines(result["lines"])
    dmap = f.map["dependents"]
    flags = result.get("dependents") or []
    rows = [(d, flags[j] if j < len(flags) else {}) for j, d in enumerate(facts.get("dependents") or [])]
    rows = [(d, g) for d, g in rows if g.get("dependent", True)]   # people listed in the facts who aren't dependents stay off line "Dependents"
    for i, (d, g) in enumerate(rows[:4]):
        f.put(dmap["first_name"][i], d.get("first_name") or d.get("name"))
        f.put(dmap["last_name"][i], d.get("last_name"))
        f.put(dmap["ssn"][i], d.get("ssn"))
        f.put(dmap["relationship"][i], d.get("relationship"))
        # 2025 layout, columns per dependent: (5a) lived with you over half of 2025, (5b) and in the U.S.,
        # (6) full-time student / permanently and totally disabled, (7) child tax credit (/1) or credit for other dependents (/2)
        if g.get("lived_over_half"):
            f.check_raw(0, f"c1_{12 + 2 * i}", "/1")
            if g.get("in_us", True):
                f.check_raw(0, f"c1_{13 + 2 * i}", "/1")
        if g.get("full_time_student"):
            f.check_raw(0, f"c1_{20 + 2 * i}", "/1")
        if g.get("permanently_disabled"):
            f.check_raw(0, f"c1_{21 + 2 * i}", "/1")
        if g.get("child_tax_credit") or g.get("credit_for_other_dependents"):
            f.check_raw(0, f"c1_{28 + i}", "/1" if g.get("child_tax_credit") else "/2")
    if len(rows) > 4:
        f.check_raw(0, "c1_11", "/1")   # more than four dependents: the rest go on a statement
    if facts.get("digital_assets") is not None:
        f.check_raw(0, "c1_10", "/1" if facts["digital_assets"] else "/2")
    sd = result["forms"].get("schedule_d")
    if result["lines"].get("7a") and not (sd and sd.get("required")):
        f.check("7a.schedule_d_not_required")
    if result.get("form_8814"):
        f.check("16.form_8814")
    for who in ("taxpayer", "spouse"):
        dob = facts.get(f"{who}_date_of_birth")
        if dob and str(dob) < f"{Y - 64}-01-02":
            f.check(("12.you" if who == "taxpayer" else "12.spouse") + "_born_before_1961")
        if facts.get(f"{who}_blind"):
            f.check(("12.you" if who == "taxpayer" else "12.spouse") + "_blind")
    return [("form_1040", f)]


def simple(key):
    def build(result, facts, Y):
        v = result["forms"].get(key)
        if not v:
            return []
        f = Form(load_map(key, Y), Y)
        _header(f, facts)
        f.lines(v)
        return [(key, f)]
    return build


def _schedule_b_required(v, facts, Y):
    """Schedule B is filed only when interest (line 4) or dividends (line 6) are over the threshold
    ($1,500 for 2025), or there is a foreign account or trust (Schedule B instructions)."""
    if "required" in v:
        return bool(v["required"])
    path = os.path.join(ROOT, "..", "schedule-b", "rules", str(Y), "constants.json")
    try:
        limit = json.load(open(path))["schedule_b_required_threshold"]["value"]
    except (OSError, KeyError, ValueError):
        return True   # can't tell: include it, which is never wrong
    return (v.get("4") or 0) > limit or (v.get("6") or 0) > limit or bool(facts.get("foreign_account") or facts.get("foreign_trust"))


def schedule_b(result, facts, Y):
    v = result["forms"].get("schedule_b")
    if not v or not any(v.values()):
        return []
    if not _schedule_b_required(v, facts, Y):
        return []
    f = Form(load_map("schedule_b", Y), Y)
    _header(f, facts)
    rows_i = [(i.get("payer"), i.get("box1_interest", i.get("amount"))) for i in facts.get("interest") or []]
    rows_d = [(x.get("payer"), x.get("box1a_ordinary", x.get("amount"))) for x in facts.get("dividends") or []]
    for (pf, af), (p, a) in zip(f.map["interest_rows"], rows_i):
        f.put(pf, p); f.put(af, money(a))
    for (pf, af), (p, a) in zip(f.map["dividend_rows"], rows_d):
        f.put(pf, p); f.put(af, money(a))
    f.lines(v)
    fbar = result.get("fbar")
    foreign = facts.get("foreign_account") or bool(fbar and fbar["by_person"] and any(v["accounts"] for v in fbar["by_person"].values()))
    f.check("7a.yes" if foreign else "7a.no")
    if fbar and foreign:   # line 7a second question and 7b: from the FBAR test (fincen-114)
        f.check("7b_fincen.yes" if fbar["schedule_b"]["7a_required"] else "7b_fincen.no")
        countries = ", ".join(fbar["schedule_b"]["7b_countries"])
        if fbar["schedule_b"]["7a_required"] and countries:
            f1, f2 = f.map.get("line_7b", [None, None])
            first, _, rest = countries.partition(", ") if len(countries) > 60 else (countries, "", "")
            f.put(f1, first); f.put(f2, rest or None)
    f.check("8.yes" if facts.get("foreign_trust") else "8.no")
    out = [("schedule_b", f)]
    if len(rows_i) > len(f.map["interest_rows"]) or len(rows_d) > len(f.map["dividend_rows"]):
        out.append(("schedule_b_overflow", None))
    return out


def schedule_d(result, facts, Y):
    d = result["forms"].get("schedule_d")
    if not d or not d.get("required"):
        return []
    f = Form(load_map("schedule_d", Y), Y)
    _header(f, facts)
    rows = list(d.get("form_8949") or []) + list(d.get("totals_only_sales") or [])
    for ln, cols in f.map["table"].items():
        sel = [r for r in rows if r["schedule_d_line"] == ln]
        if ln == "1a":
            sel = [r for r in rows if r["box"] == "A" and r["totals_only"]]
        elif ln == "1b":
            sel = [r for r in rows if r["schedule_d_line"] == "1b" and not (r["box"] == "A" and r["totals_only"])]
        elif ln == "8a":
            sel = [r for r in rows if r["box"] == "D" and r["totals_only"]]
        elif ln == "8b":
            sel = [r for r in rows if r["schedule_d_line"] == "8b" and not (r["box"] == "D" and r["totals_only"])]
        if not sel:
            continue
        f.put(cols["d"], money(sum(r["proceeds"] for r in sel), False))
        f.put(cols["e"], money(sum(r["basis"] for r in sel), False))
        f.put(cols["g"], money(sum(r.get("adjustment") or 0 for r in sel)))
        f.put(cols["h"], money(sum(r["gain"] for r in sel), False))
    f.lines(d["lines"], skip=("1a", "1b", "2", "3", "8a", "8b", "9", "10", "17", "20", "22"))
    f.check("qof.yes" if facts.get("qualified_opportunity_fund") else "qof.no")
    L = d["lines"]
    if L.get("17"):
        f.check("17.yes" if L["17"] == "yes" else "17.no")
    if L.get("16", 0) > 0 and L.get("15", 0) > 0 and L.get("17") == "yes":
        f.check("20.yes" if not (L.get("18") or L.get("19")) else "20.no")
    return [("schedule_d", f)]


def form_8949(result, facts, Y):
    d = result["forms"].get("schedule_d")
    if not d or not d.get("required") or not d.get("form_8949"):
        return []
    mp = load_map("form_8949", Y)
    out = []
    for term in ("short", "long"):
        part = mp[term]
        for box in part["box_states"]:
            sel = [r for r in d["form_8949"] if r["box"] == box]
            for start in range(0, len(sel), len(part["rows"])):
                chunk = sel[start:start + len(part["rows"])]
                f = Form(mp, Y)
                _header(f, facts)
                f.pages = [part["box_field"][0]]
                f.check_raw(part["box_field"][0], part["box_field"][1], part["box_states"][box])
                for cols, r in zip(part["rows"], chunk):
                    f.put(cols["a"], r.get("description"))
                    f.put(cols["b"], "VARIOUS" if r.get("date_acquired") == "various" else mmddyyyy(r.get("date_acquired")))
                    f.put(cols["c"], mmddyyyy(r.get("date_sold")))
                    f.put(cols["d"], money(r["proceeds"], False))
                    f.put(cols["e"], money(r["basis"], False))
                    f.put(cols["f"], r.get("codes") or "")
                    f.put(cols["g"], money(r.get("adjustment")))
                    f.put(cols["h"], money(r["gain"], False))
                t = part["totals"]
                f.put(t["d"], money(sum(r["proceeds"] for r in chunk), False))
                f.put(t["e"], money(sum(r["basis"] for r in chunk), False))
                f.put(t["g"], money(sum(r.get("adjustment") or 0 for r in chunk)))
                f.put(t["h"], money(sum(r["gain"] for r in chunk), False))
                out.append((f"form_8949_{box}_{start // len(part['rows']) + 1}", f))
    return out


def schedule_c(result, facts, Y):
    out = []
    for i, c in enumerate(result["forms"].get("schedule_c") or []):
        f = Form(load_map("schedule_c", Y), Y)
        _header(f, facts, c.get("owner", "taxpayer"))
        b = next((x for x in facts.get("businesses") or [] if x.get("name") == c.get("name")), {})
        H = f.map["header_c"]
        f.put(H["A_principal_business"], b.get("principal_business"))
        f.put(H["B_code"], b.get("business_code"))
        f.put(H["C_business_name"], c.get("name"))
        f.put(H["D_ein"], b.get("ein"))
        if b.get("accounting_method"):   # never assumed: an unanswered line F is listed by `taxman review`
            f.check("F." + b["accounting_method"])
        if b.get("materially_participates") is not None:
            f.check("G.yes" if b["materially_participates"] else "G.no")
        if b.get("made_1099_payments") is not None:
            f.check("I.yes" if b["made_1099_payments"] else "I.no")
            if b["made_1099_payments"] and b.get("filed_required_1099s") is not None:
                f.check("J.yes" if b["filed_required_1099s"] else "J.no")
        L = dict(c["lines"])
        other = b.get("other_expenses_detail") or []
        for (df, af), row in zip(f.map["part_v_rows"], other):
            f.put(df, row.get("description")); f.put(af, money(row.get("amount")))
        if L.get("27b"):
            L["48"] = L["27b"]   # rows stay blank without a breakdown; `taxman review` asks for it
        if L.get("31", 0) < 0:
            f.check("32b" if b.get("all_investment_at_risk") is False else "32a")
        f.lines(L)
        out.append((f"schedule_c_{i + 1}", f))
    return out


def schedule_se(result, facts, Y):
    out = []
    for r in result["forms"].get("schedule_se") or []:
        f = Form(load_map("schedule_se", Y), Y)
        _header(f, facts, r["person"])
        f.lines(r["lines"], skip=("7",))
        out.append((f"schedule_se_{r['person']}", f))
    return out


def schedule_e(result, facts, Y):
    e = result["forms"].get("schedule_e")
    if not e:
        return []
    mp = load_map("schedule_e", Y)
    out = []
    props = e["part_i"] or [None]
    for start in range(0, len(props), 3):
        f = Form(mp, Y)
        _header(f, facts)
        P = mp["property"]
        for col, p in enumerate(props[start:start + 3]):
            if not p:
                continue
            f.put(P["address"][col], p.get("address") or p.get("name"))
            f.put(P["type"][col], str(p.get("type") or ""))
            two = p.get("2") or {}
            f.put(P["fair_rental_days"][col], days(two.get("fair_rental_days")))
            f.put(P["personal_use_days"][col], days(two.get("personal_use_days")))
            for n in list(range(3, 21)) + [21, 22]:
                if str(n) in P and p.get(str(n)) is not None:
                    v = p[str(n)]
                    f.put(P[str(n)][col], money(v))
        if start == 0:
            L = dict(e["lines"])
            f.lines(L)
            for i, r in enumerate((e.get("line_28") or [])[:4]):
                K = mp["k1_rows"]
                f.put(K["a"][i], r.get("a")); f.put(K["b"][i], r.get("b")); f.put(K["d"][i], r.get("d"))
                for c in "ghijk":
                    v = r.get(c)
                    f.put(K[c][i], money(-abs(v) if c in "gij" and v else v))
            for ln, cols in mp["k1_totals"].items():
                for c, fld in cols.items():
                    v = (L.get(ln) or {}).get(c)
                    f.put(fld, money(-abs(v) if c in "gij" and v else v))
            for ln, cols in mp["trust_totals"].items():
                for c, fld in cols.items():
                    v = (L.get(ln) or {}).get(c)
                    f.put(fld, money(-abs(v) if c in "ce" and v else v))
        out.append((f"schedule_e_{start // 3 + 1}", f))
    return out


def schedule_8812(result, facts, Y):
    v = result["forms"].get("schedule_8812")
    if not v:
        return []
    f = Form(load_map("schedule_8812", Y), Y)
    _header(f, facts)
    if not v.get("16a"):   # line 16a is zero: "stop here", so Part II-A, II-B and II-C stay blank
        v = {k: x for k, x in v.items() if not re.fullmatch(r"(1[6-9]|2[0-7])[a-z]?", str(k)) or k == "16a"}
    f.lines(v)
    if v.get("12") is not None:
        f.check("12.yes" if v.get("12", 0) > 0 else "12.no")
    if v.get("16a", 0) > 0:
        f.put(f.map["inline"]["16b_count"], str(v.get("4") or ""))
        f.check("19.yes" if v.get("18a", 0) > 2500 else "19.no")
        if v.get("16b", 0) >= 5100:
            f.check("20.yes")
        elif v.get("16b"):
            f.check("20.no")
    return [("schedule_8812", f)]


def form_4797(result, facts, Y):
    r = result.get("form_4797")
    if not r or "form-4797" not in (result.get("skills_run") or []):
        return []
    f = Form(load_map("form_4797", Y), Y)
    _header(f, facts)
    mp = f.map
    p1, p2, p3 = r.get("part_i") or [], r.get("part_ii") or [], r.get("part_iii") or []
    if len(p1) > len(mp["part_i_rows"]) or len(p2) > len(mp["part_ii_rows"]) or len(p3) > len(mp["line_19"]):
        return [("form_4797", None)]
    for rows, cells in ((p1, mp["part_i_rows"]), (p2, mp["part_ii_rows"])):
        for c, x in zip(cells, rows):
            f.put(c["a"], x.get("description")); f.put(c["b"], mmddyyyy(x.get("date_acquired"))); f.put(c["c"], mmddyyyy(x.get("date_sold")))
            f.put(c["d"], money(x.get("d"), False)); f.put(c["e"], money(x.get("e"))); f.put(c["f"], money(x.get("f"), False))
            f.put(c["g"], money(x.get("g"), False))
    for i, x in enumerate(p3):
        c = mp["line_19"][i]
        f.put(c["description"], x.get("description")); f.put(c["acquired"], mmddyyyy(x.get("date_acquired"))); f.put(c["sold"], mmddyyyy(x.get("date_sold")))
        for ln, v in x["column"].items():
            if ln in mp["part_iii"]:
                f.put(mp["part_iii"][ln][i], money(v))
    f.lines(r["lines"])
    return [("form_4797", f)]


def form_7206(result, facts, Y):
    out = []
    for i, x in enumerate(result["forms"].get("form_7206") or []):
        f = Form(load_map("form_7206", Y), Y)
        _header(f, facts, x.get("owner", "taxpayer"))
        L = dict(x["lines"])
        for ln in f.map.get("raw_lines", []):
            if ln in L:
                f.put(f.map["lines"][ln], str(L.pop(ln)))
        f.lines(L)
        out.append((f"form_7206_{i + 1}", f))
    return out


def form_8606(result, facts, Y):
    out = []
    for o, L in sorted((result.get("form_8606") or {}).items()):
        f = Form(load_map("form_8606", Y), Y)
        _header(f, facts, o)
        L = dict(L)
        if L.get("10") not in (None, ""):
            whole, _, frac = str(L.pop("10")).partition(".")
            f.put(f.map["ratio_line_10"][0], whole); f.put(f.map["ratio_line_10"][1], frac)
        f.lines(L)
        out.append((f"form_8606_{o}", f))
    return out


def form_8995(result, facts, Y):
    q = result["forms"].get("form_8995")
    if not q:
        return []
    f = Form(load_map("form_8995", Y), Y)
    _header(f, facts)
    rows = q.get("line_1") or []
    if len(rows) > len(f.map["line_1_rows"]):
        return [("form_8995", None)]
    biz = {b.get("name"): b for b in (facts.get("businesses") or []) + (facts.get("farms") or [])}
    for c, x in zip(f.map["line_1_rows"], rows):
        f.put(c["name"], x.get("name")); f.put(c["tin"], (biz.get(x.get("name")) or {}).get("ein"))
        f.put(c["qbi"], money(x.get("qbi"), False))
    f.lines(q["lines"])
    return [("form_8995", f)]


def form_8960(result, facts, Y):
    if "form-8960" not in (result.get("skills_run") or []) or not result.get("form_8960"):
        return []
    f = Form(load_map("form_8960", Y), Y)
    _header(f, facts)
    f.lines(result["form_8960"])
    return [("form_8960", f)]


def form_8582(result, facts, Y):
    r = result.get("form_8582")
    if not r or not r.get("required"):
        return []
    f = Form(load_map("form_8582", Y), Y)
    _header(f, facts)
    f.lines(r["lines"])
    return [("form_8582", f)]


def schedule_eic(result, facts, Y):
    """Schedule EIC: up to three qualifying children (the credit is the same for three or more, so the form holds three).
    Line 4a is asked only for a child born before 2007 (2025 form); 4b only when 4a is No. SSNs come from facts only."""
    kids = (result.get("schedule_eic") or [])[:3]
    if not kids:
        return []
    f = Form(load_map("schedule_eic", Y), Y)
    _header(f, facts)
    c = f.map["children"]
    deps = {(d.get("name") or " ".join(x for x in (d.get("first_name"), d.get("last_name")) if x)): d for d in facts.get("dependents") or []}
    for i, k in enumerate(kids):
        f.put(c["name"][i], k["name"])
        f.put(c["ssn"][i], (deps.get(k["name"]) or {}).get("ssn"))
        for box, digit in zip(c["year_of_birth"][i], k.get("year_of_birth") or ""):
            f.put(box, digit)
        if k.get("year_of_birth") and int(k["year_of_birth"]) < Y - 18:
            f.check_raw(0, c["4a"][i], c["yes"] if k.get("student") else c["no"])
            if not k.get("student"):
                f.check_raw(0, c["4b"][i], c["yes"] if k.get("disabled") else c["no"])
        f.put(c["relationship"][i], k.get("relationship"))
        mo = k.get("months")
        f.put(c["months"][i], None if mo is None else str(7 if 6 < mo < 7 else mo))
    return [("schedule_eic", f)]


def form_8283(result, facts, Y):
    """Form 8283 Section A, one row per item or group of similar items (lines 1A-1D). Section B needs a qualified
    appraisal and its own pages; it is not filled here and is listed as skipped."""
    r = result["forms"].get("form_8283")
    if not r or not r.get("section_a"):
        return []
    gifts = {g.get("description"): g for g in facts.get("noncash_gifts") or []}
    rows = r["section_a"]
    out = []
    for n in range(0, len(rows), 4):
        f = Form(load_map("form_8283", Y), Y)
        _header(f, facts)
        f.pages = [0]
        for slot, grp in zip(f.map["section_a_rows"], rows[n:n + 4]):
            its = [gifts.get(d, {}) for d in grp["items"]]
            same = lambda k: its[0].get(k) if len({str(i.get(k)) for i in its}) == 1 else None
            f.put(slot["donee"], same("donee"))
            if same("kind") == "vehicle":
                f.check_raw(0, slot["vehicle_box"], "/1")
                f.put(slot["vin"], same("vin"))
            f.put(slot["description"], grp["group"] if len(its) > 1 else (same("description") or grp["group"]))
            dc = same("date_contributed")
            f.put(slot["date_contributed"], mmddyyyy(dc) if dc else "Various")
            if grp["deduction"] > 500:   # columns (e)-(g) are not required for an item or group of $500 or less
                da = same("date_acquired")
                f.put(slot["date_acquired"], (f"{da[5:7]}/{da[:4]}" if da and da[:4].isdigit() else "Various"))
                f.put(slot["how_acquired"], (same("how_acquired") or "").capitalize() or None)
                f.put(slot["cost"], money(sum(i.get("basis") or 0 for i in its)))
            f.put(slot["fmv"], money(grp["deduction"]))
            f.put(slot["method"], same("fmv_method"))
        out.append(("form_8283" + (f"_{n // 4 + 1}" if len(rows) > 4 else ""), f))
    return out


def _f8835(L):
    """Form 8835 line 1 comes as {kwh, rate, c} for the facility's kind (line 2a); put it on that kind's row."""
    L = dict(L)
    one = L.pop("1", None)
    if isinstance(one, dict):
        row = {"wind": "1a", "closed_loop_biomass": "1b", "geothermal": "1c", "solar": "1d", "offshore_wind": "1e",
               "open_loop_biomass": "1f", "landfill_gas": "1g", "trash": "1h", "hydropower": "1i",
               "marine_hydrokinetic": "1j"}.get(str(L.get("2a", "")).lower().replace(" ", "_").replace("-", "_"))
        if row:
            L[row], L[row + "_kwh"] = one.get("c"), one.get("kwh")
    return L


def _ran(result, skill):
    return skill in (result.get("skills_run") or [])


def _per_person(v):
    return [(o, o, L) for o, L in sorted((v or {}).items()) if L]


# Forms filled line by line from the skill's own lines. Each source gives [(suffix, person, lines)] for the return.
LINE_SOURCES = {
    "schedule_f": lambda r: [(str(i + 1), "taxpayer", L) for i, L in enumerate(r.get("schedule_f") or [])],
    "schedule_h": lambda r: [("", "taxpayer", r["schedule_h"])] if r.get("schedule_h") and _ran(r, "schedule-h") else [],
    "schedule_j": lambda r: [("", "taxpayer", r["schedule_j"])] if r.get("schedule_j") and r.get("schedule_j_used") else [],
    "schedule_r": lambda r: [("", "taxpayer", r["schedule_r"])] if _ran(r, "schedule-r") else [],
    "form_1116": lambda r: [(c, "taxpayer", L) for c, L in sorted(((r.get("form_1116") or {}).get("forms") or {}).items())],
    "form_8835": lambda r: [(str(i + 1), "taxpayer", _f8835(L)) for i, L in enumerate(r.get("form_8835") or [])] if _ran(r, "form-8835") else [],
    "form_2210": lambda r: [("", "taxpayer", r["form_2210"]["lines"])] if r.get("form_2210") and _ran(r, "form-2210") else [],
    "form_2441": lambda r: [("", "taxpayer", r["forms"]["form_2441"])] if r["forms"].get("form_2441") else [],
    "form_2555": lambda r: _per_person(r.get("form_2555")),
    "form_3800": lambda r: [("", "taxpayer", r["form_3800"])] if r.get("form_3800") else [],
    "form_4137": lambda r: _per_person(r.get("form_4137")),
    "form_4562": lambda r: [(str(i + 1), x.get("owner", "taxpayer"), x["lines"]) for i, x in enumerate(r["forms"].get("form_4562") or [])],
    "form_4684": lambda r: [("", "taxpayer", r["forms"]["form_4684"]["lines"])] if r["forms"].get("form_4684") else [],
    "form_4835": lambda r: [(str(i + 1), "taxpayer", L) for i, L in enumerate(r.get("form_4835") or [])],
    "form_4952": lambda r: [("", "taxpayer", r["forms"]["form_4952"])] if r["forms"].get("form_4952") else [],
    "form_5329": lambda r: _per_person(r.get("form_5329")),
    "form_5695": lambda r: [("", "taxpayer", r["form_5695"])] if r.get("form_5695") and _ran(r, "form-5695") else [],
    "form_6198": lambda r: [(str(i + 1), x.get("owner", "taxpayer"), x["lines"]) for i, x in enumerate(r["forms"].get("form_6198") or [])],
    "form_6251": lambda r: [("", "taxpayer", r["forms"]["form_6251"])] if r["forms"].get("form_6251") else [],
    "form_6252": lambda r: [(str(i + 1), "taxpayer", L) for i, L in enumerate(r.get("form_6252") or [])],
    "form_6781": lambda r: [("", "taxpayer", r["form_6781"])] if r.get("form_6781") and _ran(r, "form-6781") else [],
    "form_7203": lambda r: [(str(i + 1), x.get("owner", "taxpayer"), {**x["lines"], "part_iii": x["part_iii"]}) for i, x in enumerate(r["forms"].get("form_7203") or [])],
    "form_8582_cr": lambda r: [("", "taxpayer", r["form_8582_cr"]["lines"])] if r.get("form_8582_cr") else [],
    "form_8615": lambda r: [("", "taxpayer", r["form_8615"])] if r.get("form_8615") else [],
    "form_8814": lambda r: [(str(i + 1), "taxpayer", L) for i, L in enumerate(r.get("form_8814") or [])],
    "form_8829": lambda r: [(str(i + 1), x.get("owner", "taxpayer"), x["lines"]) for i, x in enumerate(r["forms"].get("form_8829") or [])],
    "form_8839": lambda r: [("", "taxpayer", r["form_8839"])] if r.get("form_8839") and _ran(r, "form-8839") else [],
    "form_8863": lambda r: [("", "taxpayer", r["form_8863"])] if r.get("form_8863") and _ran(r, "form-8863") else [],
    "form_8880": lambda r: [("", "taxpayer", r["forms"]["form_8880"])] if r["forms"].get("form_8880") else [],
    "form_8889": lambda r: _per_person(r.get("form_8889")),
    "form_8911": lambda r: [("", "taxpayer", r["form_8911"])] if r.get("form_8911") and _ran(r, "form-8911") else [],
    "form_8915_f": lambda r: [(str(i + 1), "taxpayer", L) for i, L in enumerate(r.get("form_8915_f") or [])],
    "form_8919": lambda r: _per_person(r.get("form_8919")),
    "form_8936": lambda r: [("", "taxpayer", r["form_8936"])] if r.get("form_8936") and _ran(r, "form-8936") else [],
    "form_8959": lambda r: [("", "taxpayer", r["form_8959"])] if _ran(r, "form-8959") else [],
    "form_8962": lambda r: [("", "taxpayer", r["form_8962"])] if r.get("form_8962") else [],
    "form_8995_a": lambda r: [("", "taxpayer", r["forms"]["form_8995_a"]["lines"])] if r["forms"].get("form_8995_a") else [],
}


def fill_lines(f, L):
    """Lines by number, plus the map's special cases: decimals written as figured (raw_lines), decimals split at the
    point into two boxes (split_decimal), a value repeated in a second box (lines_also), per-person columns
    (column_lines, from L["columns"]) and a row-by-column grid (part_iii, from L["part_iii"])."""
    mp = f.map
    L = dict(L)
    for ln in mp.get("raw_lines", []):
        if L.get(ln) not in (None, ""):
            f.put(mp["lines"][ln], str(L.pop(ln)))
    for ln, (whole, frac) in mp.get("split_decimal", {}).items():
        if L.get(ln) not in (None, ""):
            w, _, fr = str(L.pop(ln)).partition(".")
            if whole: f.put(whole, w)
            f.put(frac, fr or "0")
    for ln, fld in mp.get("text_lines", {}).items():
        if L.get(ln) not in (None, ""):
            f.put(fld, mmddyyyy(L.pop(ln)))   # text or a date; mmddyyyy leaves non-dates unchanged
    for ln in [k for k in L if k.endswith("_kwh")]:
        f.put(mp["lines"].get(ln), money(float(L.pop(ln))))
    f.lines({k: v for k, v in L.items() if not isinstance(v, (dict, list))})
    for ln, fld in mp.get("lines_also", {}).items():
        if ln in L and not isinstance(L[ln], (dict, list)):
            f.put(fld, money(L[ln]))
    for person, cols in mp.get("column_lines", {}).items():
        for ln, fld in cols.items():
            f.put(fld, money(((L.get("columns") or {}).get(person) or {}).get(ln)))
    for row, cells in mp.get("part_iii", {}).items():
        for c, fld in cells.items():
            f.put(fld, money(((L.get("part_iii") or {}).get(row) or {}).get(c)))
    if mp.get("part_iii_total") and L.get("part_iii"):
        for c, fld in mp["part_iii_total"].items():
            f.put(fld, money(sum((v or {}).get(c, 0) for v in L["part_iii"].values())))


def line_form(key):
    def build(result, facts, Y):
        out = []
        for suffix, person, L in LINE_SOURCES[key](result):
            f = Form(load_map(key, Y), Y)
            _header(f, facts, person if person in ("taxpayer", "spouse") else "taxpayer")
            fill_lines(f, L)
            out.append((f"{key}_{suffix or person}" if (suffix or person != "taxpayer") else key, f))
        return out
    return build


def _giin(f, fields, giin):
    """A GIIN (XXXXXX.XXXXX.XX.XXX) goes in four boxes."""
    parts = str(giin or "").split(".")
    if len(parts) == len(fields):
        for fld, part in zip(fields, parts):
            f.put(fld, part)


def form_8938(result, facts, Y):
    """Form 8938: page 1 once; one Part V account and one Part VI asset per copy of page 2, extra copies counted on page 1."""
    r = result.get("form_8938")
    if not r:
        return []
    mp = load_map("form_8938", Y)
    tp = "taxpayer"
    pv, pvi = r["part_v"], r["part_vi"]
    n = max(1, len(pv), len(pvi))
    out = []
    for i in range(n):
        f = Form(mp, Y)
        _header(f, facts, tp)
        if i == 0:
            f.put(mp["calendar_year"], str(Y)[2:])
            f.check("3a")
            if r["additional_statements"]:
                f.check("additional"); f.put(mp["additional_count"], str(r["additional_statements"]))
            L = r["lines"]
            for ln, fld in mp["lines"].items():
                if ln in L and not isinstance(L[ln], bool):
                    f.put(fld, str(L[ln]) if ln in mp["count_lines"] else money(L[ln]))
            if L.get("5") or L.get("7"):
                f.check("9.yes" if L.get("9") else "9.no")
            if L.get("10"):
                f.check("12.yes" if L.get("12") else "12.no")
            for row, cells in mp["part_iii"].items():
                v = (r.get("part_iii") or {}).get(row)
                if v:
                    f.put(cells["amount"], money(v["amount"])); f.put(cells["form_line"], v["form_line"]); f.put(cells["schedule_line"], v["schedule_line"] or None)
        else:
            f.pages = [1]
        if i < len(pv):
            a, m5 = pv[i], mp["part_v"]
            f.check("20." + ("custodial" if a["20"] == "custodial" else "deposit"))
            for k in ("22a", "22b", "22c", "22d"):
                if a[k]: f.check(k)
            f.check("24.yes" if a["24"] else "24.no")
            for k in ("21", "25a", "25b", "25c", "26a", "27", "28"):
                f.put(m5["text"][k], a.get(k))
            f.put(m5["text"]["23"], money(a["23"]))
            _giin(f, m5["text"]["26b"], a.get("26b"))
        if i < len(pvi):
            a, m6 = pvi[i], mp["part_vi"]
            for k in ("31c", "31d"):
                if a[k]: f.check(k)
            if a["32"] != "32e": f.check(a["32"])
            else: f.put(m6["text"]["32e"], money(a["32e"]))
            f.check("33.yes" if a["33"] else "33.no")
            for k in ("29", "30", "34a", "34b", "34c", "35a", "35d", "35e", "36a", "36d", "36e"):
                f.put(m6["text"][k], a.get(k))
            for k in ("31a", "31b"):
                f.put(m6["text"][k], mmddyyyy(a[k]) if a.get(k) else None)
            _giin(f, m6["text"]["35b"], a.get("35b"))
            if a.get("35c"): f.check("35c." + str(a["35c"]).lower())
            if a.get("36a") and a.get("36a_role"): f.check("36a." + a["36a_role"])
            if a.get("36b"): f.check("36b." + str(a["36b"]).lower())
            if a.get("36c") is not None: f.check("36c." + ("us" if a["36c"] else "foreign"))
        out.append(("form_8938" + (f"_page2_copy{i}" if i else ""), f))
    return out


# attachment sequence order (each form's "Attachment Sequence No."): 1040, Schedules 1, 1-A, 2, 3, then 2210 (06), A (07),
# B (08), C (09), D (12), 8949 (12A), E (13), F (14), R (16), SE (17), 1116 (19), J (20), 2441 (21), 3800 (22), 4137 (24),
# 4684 (26), 4797 (27), 5329 (29), 6198 (31), 6251 (32), 8615 (33), 2555 (34), 8283 (36), 4835 (37), 8839 (38), 8814 (40), EIC (43), H (44),
# 8812 (47), 8606 (48), 8863 (50), 4952 (51), 8889 (52), 8880 (54), 8995 (55), 8995-A (55A), 8919 (61), 6252 (67),
# 8936 (69), 8959 (71), 8960 (72), 8962 (73), 5695 (75), 6781 (82), 8582-CR (89), 8911 (151), 8829 (176), 4562 (179),
# 7203 (203), 7206 (206), 8835 (835), 8582 (858), 8915-F (915), 8938 (938)
L_ = line_form
ORDER = [form_1040, simple("schedule_1"), simple("schedule_1a"), simple("schedule_2"), simple("schedule_3"), L_("form_2210"),
         simple("schedule_a"), schedule_b, schedule_c, schedule_d, form_8949, schedule_e, L_("schedule_f"), L_("schedule_r"),
         schedule_se, L_("form_1116"), L_("schedule_j"), L_("form_2441"), L_("form_3800"), L_("form_4137"), L_("form_4684"),
         form_4797, L_("form_5329"), L_("form_6198"), L_("form_6251"), L_("form_8615"), L_("form_2555"), form_8283, L_("form_4835"),
         L_("form_8839"), L_("form_8814"), schedule_eic, L_("schedule_h"), schedule_8812, form_8606, L_("form_8863"), L_("form_4952"),
         L_("form_8889"), L_("form_8880"), form_8995, L_("form_8995_a"), L_("form_8919"), L_("form_6252"), L_("form_8936"),
         L_("form_8959"), form_8960, L_("form_8962"), L_("form_5695"), L_("form_6781"), L_("form_8582_cr"), L_("form_8911"),
         L_("form_8829"), L_("form_4562"), L_("form_7203"), form_7206, L_("form_8835"), form_8582, L_("form_8915_f"), form_8938]
BUILT = {"schedule_1", "schedule_1a", "schedule_2", "schedule_3", "schedule_a", "schedule_b", "schedule_c", "schedule_d",
         "schedule_e", "schedule_se", "schedule_8812", "form_4797", "form_8606", "form_8995", "form_8960", "form_7206", "form_8582", "schedule_eic", "form_8283", "form_8938"} | set(LINE_SOURCES)


def fill_return(result, facts, tax_year, out_dir, stem="return"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("IRS forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files, skipped, records = [], [], []
    for build in ORDER:
        for key, form in build(result, facts, tax_year):
            if form is None:
                skipped.append({"form": key, "why": "more rows than the form holds; attach a continuation statement"})
                continue
            if key == "form_2210" and not (result.get("form_2210") or {}).get("file_form_2210"):
                # No Part II box applies: the penalty goes on line 38 and Form 2210 isn't filed (Form 2210 instructions).
                # The filled copy is kept with the person's records, outside the packet.
                records.append(form.write(os.path.join(out_dir, f"{stem}-{key}-keep-with-records.pdf")))
                continue
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    other = sorted(set(s.replace("-", "_") for s in result.get("skills_run", []))
                   - {"form_1040.income", "form_1040.totals", "tax_computation", "filing_status_dependents", "dependents", "form_6251",
                      "earned_income_credit", "retirement_distributions", "social_security_benefits", "foreign_tax_credit",
                      "ira_deduction", "education_adjustments", "fincen_114",   # the FBAR is filed online with FinCEN, not in the packet
                      "self_employed_retirement"} - BUILT)   # the Pub. 560 worksheet is kept with your records, not filed
    if ((result.get("form_6251") or {}).get("11") or (result["values"].get("form_6251") or {}).get("11")) and not result["forms"].get("form_6251"):
        other.append("form_6251")
    if result["lines"].get("27a") and facts.get("dependents") and not result.get("schedule_eic"):
        other.append("schedule_eic")
    skipped += [{"form": s, "why": "PDF not added yet; the figures are in the result"} for s in sorted(set(other))]
    if (result["forms"].get("form_8283") or {}).get("section_b"):
        skipped.append({"form": "form_8283 Section B", "why": "appraised property over $5,000; Section B is not filled yet, the figures are in the result"})
    packet = os.path.join(out_dir, f"{stem}-packet.pdf")
    import shutil, subprocess
    if not shutil.which("qpdf"):   # no qpdf binary (e.g. a Claude sandbox): pikepdf bundles the same library
        import pikepdf
        with pikepdf.Pdf.new() as out:
            for p, pages in files:
                src = pikepdf.Pdf.open(p)
                src.generate_appearance_streams()
                src.flatten_annotations("all")
                out.pages.extend([src.pages[i] for i in pages] if pages else src.pages)
            out.save(packet)
        return {"packet": packet, "files": [p for p, _ in files], "skipped": skipped, "records": records}
    flats = []
    sel = []
    for p, pages in files:
        tmp = p[:-4] + ".flat.pdf"
        rc = subprocess.run(["qpdf", "--generate-appearances", "--flatten-annotations=all", p, tmp]).returncode
        if rc not in (0, 3):   # 3: finished with warnings
            raise RuntimeError(f"qpdf failed on {p}")
        flats.append(tmp)
        sel += [tmp] + ([",".join(str(i + 1) for i in pages)] if pages else [])
    if flats:
        subprocess.run(["qpdf", "--empty", "--pages", *sel, "--", packet], check=True)
    for t in flats:
        os.remove(t)
    return {"packet": packet, "files": [p for p, _ in files], "skipped": skipped, "records": records}
