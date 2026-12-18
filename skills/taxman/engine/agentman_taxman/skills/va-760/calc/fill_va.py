"""Fill Virginia Tax's 2025 fillable Form 760, Schedule ADJ, Virginia Schedule A and Schedule OSC from va_760.run().
Fields are mapped by name in forms/2025/maps.json. Amounts are whole dollars (the forms print the cents), a loss
with its loss oval. Nothing here computes tax.

fill(r, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
"""
import importlib.util, json, os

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


def mmddyyyy(iso):
    return f"{iso[5:7]}{iso[8:10]}{iso[:4]}" if iso else ""


class Form(_StateForm):
    def __init__(self, key, tax_year):
        self.key = key
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))

    def amount(self, field, v, blank_zero=True):
        if v is None or isinstance(v, bool) or (v == 0 and blank_zero) or not field:
            return
        self.put(field, str(abs(int(v))))

    def lines(self, vals, shown=(), table="lines"):
        for k, fld in self.map[table].items():
            v = vals.get(k)
            if isinstance(v, str) and k.endswith("_code"):
                self.put(fld, v)
            elif isinstance(v, int) and not isinstance(v, bool):
                self.amount(fld, v, blank_zero=k not in shown)


def _names(facts):
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    return full.upper(), digits(ssn)


def f760(r, facts, Y):
    f = Form("f760", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    status = facts.get("filing_status", "single")
    L = r["lines"]
    for k, v in (("first", first.upper()), ("last", last.upper()), ("last4", last[:4].upper()), ("ssn", digits(ssn)), ("ssn2", digits(ssn)),
                 ("street", " ".join(x for x in (addr.get("street"), addr.get("apt")) if x).upper()), ("city", (addr.get("city") or "").upper()),
                 ("state", (addr.get("state") or "").upper()), ("zip", digits(addr.get("zip"))[:9]), ("dob", mmddyyyy(facts.get("taxpayer_date_of_birth"))),
                 ("locality", L.get("locality_code")), ("status", str(r["va_status"]))):
        f.put(h[k], v)
    if status in ("mfj", "mfs") and sfirst:
        f.put(h["sp_ssn"], digits(sssn)); f.put(h["sp_dob"], mmddyyyy(facts.get("spouse_date_of_birth")))
        if status == "mfj":
            f.put(h["sp_first"], sfirst.upper()); f.put(h["sp_last"], (slast or last).upper()); f.put(h["sp_last4"], (slast or last)[:4].upper())
        else:
            f.put(h["mfs_name"], f"{sfirst} {slast}".strip().upper())
    if status == "hoh":
        f.box("fed_hoh")
    if any((b.get("gross_receipts") for b in facts.get("businesses") or [])):
        f.box("sched_c")
    adj = r.get("adj_credit") or {}
    if adj.get("14"):
        f.box("eic"); f.put(h["eic_amount"], str(adj["14"]))
    f.put(h["ex_spouse"], "1" if L["ex_spouse"] else None)
    f.put(h["ex_deps"], str(L["ex_deps"]) if L["ex_deps"] else None)
    f.put(h["exA_n"], str(L["exA_n"])); f.put(h["exA"], str(L["exA"]))
    for key, who, d in (("you65", "taxpayer", "over65"), ("sp65", "spouse", "over65"), ("youblind", "taxpayer", "blind"), ("spblind", "spouse", "blind")):
        if L[d][who]:
            f.put(h[key], "1")
    if L["exB_n"]:
        f.put(h["exB_n"], str(L["exB_n"])); f.put(h["exB"], str(L["exB"]))
    if L["4"]:
        f.amount(h["age_you"], L["4_you"]); f.amount(h["age_spouse"], L["4_spouse"])
    if L["17"]:
        f.put(h["sta_amount"], str(L["17"])); f.amount(h["sp_vagi"], L["17_spouse_vagi"])
    for k in ("1", "3", "9", "15"):
        if L[k] < 0:
            f.box(f"loss{k}")
    if L.get("33_none"):
        f.box("no_use_tax")
    f.lines(L, shown=("1", "3", "9", "14", "15", "16", "18", "26"))
    return f


def adj(r, facts, Y):
    J = r.get("schedule_adj")
    if not J:
        return None
    f = Form("adj", Y)
    h = f.map["header"]
    full, ssn = _names(facts)
    f.put(h["ssn"], ssn); f.put(h["names"], full)
    f.lines(J)
    LI = r.get("adj_credit")
    if LI:
        first, last, sfirst, slast, _, ssn1, sssn = SC.names(facts)
        L = r["lines"]
        f.put(h["p2_name"], f"{first} {last}".upper()); f.put(h["p2_ssn"], digits(ssn1))
        if facts.get("filing_status") in ("mfj", "mfs") and sfirst:
            sp = L.get("17_spouse_vagi") if facts.get("filing_status") == "mfj" else (facts.get("virginia") or {}).get("spouse_vagi")
            f.put(h["p2_sp_name"], f"{sfirst} {slast}".upper()); f.put(h["p2_sp_ssn"], digits(sssn))
            if sp is not None:
                f.amount(h["p2_sp_vagi"], sp, blank_zero=False); f.amount(h["p2_vagi"], L["9"] - sp if facts.get("filing_status") == "mfj" else L["9"], blank_zero=False)
            else:
                f.amount(h["p2_vagi"], L["9"], blank_zero=False)
        else:
            f.amount(h["p2_vagi"], L["9"], blank_zero=False)
        vals = {"c10": LI["10"], "c11": LI["11"], "c12": LI["12"], "c13": LI["13"], "c14": LI["14"], "c16b": LI["16b"], "c17": LI["17"]}
        f.lines(vals, shown=("c10", "c11", "c17"))
    return f


def sa(r, facts, Y):
    A = r.get("schedule_a")
    if not A:
        return None
    f = Form("sa", Y)
    h = f.map["header"]
    full, ssn = _names(facts)
    f.put(h["ssn"], ssn); f.put(h["names"], full)
    f.put(h["status"], str({"single": 1, "mfj": 2, "mfs": 3, "hoh": 4, "qss": 5}.get(facts.get("filing_status"), 1)))
    if A.get("5a_sales"):
        f.box("sales")
    f.lines(A, shown=("2", "17", "19"))
    W = A.get("worksheet")
    if W:
        vals = {k: v for k, v in W.items() if k != "11"}
        f.lines(vals, table="worksheet")
        f.put(f.map["worksheet"]["11"], f"{W['11']:.3f}")
    return f


def osc(r, facts, Y):
    O = r.get("osc")
    if not O:
        return None
    f = Form("osc", Y)
    h = f.map["header"]
    full, ssn = _names(facts)
    f.put(h["ssn"], ssn); f.put(h["names"], full)
    for row, fm in zip(O["rows"], f.map["rows"]):
        whole, dec = f"{row['8']:.1f}".split(".")
        for k in ("3", "4", "5", "7", "9", "10"):
            f.amount(fm[k], row[k], blank_zero=False)
        f.put(fm["1"], str(row["1"])); f.put(fm["2"], str(row["2"])); f.put(fm["6"], row["6"])
        f.put(fm["8"], whole.rjust(3)); f.put(fm["8d"], dec)
    f.amount(f.map["lines"]["21"], O["21"], blank_zero=False)
    return f


_HELV = {**{d: 556 for d in "0123456789"}, " ": 278, "-": 333, ".": 278, "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611,
         "G": 778, "H": 722, "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722, "O": 778, "P": 667, "Q": 778, "R": 722,
         "S": 667, "T": 611, "U": 722, "V": 667, "W": 944, "X": 667, "Y": 667, "Z": 611}


def comb_appearances(path):
    """Virginia's forms use comb fields (one character per box). The PDF libraries draw comb values as ordinary
    left-aligned text, so draw each character centred in its box here, right-aligned when the field asks for it."""
    import pikepdf
    pdf = pikepdf.open(path, allow_overwriting_input=True)
    dr = pdf.Root.AcroForm.get("/DR")
    font = dr.Font.Helv if dr is not None and "/Font" in dr and "/Helv" in dr.Font else pdf.make_indirect(pikepdf.Dictionary(
        Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica, Encoding=pikepdf.Name.WinAnsiEncoding))
    for page in pdf.pages:
        for a in page.obj.get("/Annots") or []:
            fld = a if "/T" in a else a.get("/Parent")
            if fld is None or str(fld.get("/FT", a.get("/FT", ""))) != "/Tx":
                continue
            ff = int(fld.get("/Ff", 0)); n = int(fld.get("/MaxLen", 0)); v = str(fld.get("/V", ""))
            if not (ff & (1 << 24)) or not n or not v:
                continue
            v = v[-n:] if v.strip() else ""
            if not v:
                continue
            x0, y0, x1, y1 = [float(t) for t in a.Rect]
            w, h = x1 - x0, y1 - y0
            size = min(10.0, h * 0.7)
            cell = w / n
            start = n - len(v) if int(fld.get("/Q", 0)) == 2 else 0
            ops = [f"/Tx BMC q BT /Helv {size:.2f} Tf 0 g"]
            for i, ch in enumerate(v):
                cw = _HELV.get(ch.upper(), 600) * size / 1000
                x = (start + i) * cell + (cell - cw) / 2
                esc = ch.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                ops.append(f"1 0 0 1 {x:.2f} {(h - size * 0.72) / 2:.2f} Tm ({esc}) Tj")
            ops.append("ET Q EMC")
            a.AP = pikepdf.Dictionary(N=pdf.make_stream(" ".join(ops).encode("latin-1"), {
                "/Type": pikepdf.Name.XObject, "/Subtype": pikepdf.Name.Form, "/BBox": [0, 0, w, h],
                "/Resources": pikepdf.Dictionary(Font=pikepdf.Dictionary(Helv=font))}))
    pdf.Root.AcroForm.NeedAppearances = False
    pdf.save(path)
    return path


def fill(r, facts, tax_year, out_dir, stem="return-va"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Virginia forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, form, pages in (("760", f760(r, facts, tax_year), [0, 1]), ("adj", adj(r, facts, tax_year), [0, 1]),
                             ("sa", sa(r, facts, tax_year), [0, 1] if (r.get("schedule_a") or {}).get("worksheet") else [0]),
                             ("osc", osc(r, facts, tax_year), [0])):
        if form is not None:
            files.append((comb_appearances(form.write(os.path.join(out_dir, f"{stem}-{key}.pdf"))), pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
