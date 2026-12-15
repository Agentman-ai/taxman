"""Fill the FTB's fillable 2025 PDFs (Form 540, Schedule CA (540), Schedule P (540), FTB 3514) from ca_540.run().

fill(ca, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
Amounts in whole dollars, zeros blank (line 91 shows 0: it can't be left blank). Nothing here computes tax.
The PDFs and their field maps are in forms/{year}/; the writer is the federal filler's (irs-pdf-output).
"""
import importlib.util, json, os
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))
_FORMS = os.path.join(_HERE, "..", "forms")


def _federal_filler():
    p = os.path.join(_HERE, "..", "..", "irs-pdf-output", "calc", "fill_pdf.py")
    spec = importlib.util.spec_from_file_location("fill_pdf", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


FP = _federal_filler()
money, mmddyyyy = FP.money, FP.mmddyyyy


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    import hashlib
    problems = []
    for name, s in maps(tax_year)["sources"]["forms"].items():
        p = os.path.join(_FORMS, str(tax_year), name)
        if not os.path.exists(p):
            problems.append(f"{name}: missing; download {s['url']}")
        elif hashlib.sha256(open(p, "rb").read()).hexdigest() != s["sha256"]:
            problems.append(f"{name}: a different revision than the one mapped")
    return problems


class Form(FP.Form):
    def __init__(self, mp, tax_year):
        self.map = mp
        self.reader = FP.PdfReader(os.path.join(_FORMS, str(tax_year), mp["pdf"]))
        self.text, self.checks, self.pages = {}, [], None

    def box(self, key):
        cb = self.map["checkboxes"].get(key)
        if cb:
            self.checks.append(tuple(cb))


def _names(facts):
    nm, ss = facts.get("names") or {}, facts.get("ssns") or {}
    first, last = nm.get("taxpayer_first") or "", nm.get("taxpayer_last") or ""
    sfirst, slast = nm.get("spouse_first") or "", nm.get("spouse_last") or (last if nm.get("spouse_first") else "")
    full = " ".join(x for x in (first, last) if x)
    if facts.get("filing_status") == "mfj" and sfirst:
        full = f"{first} & {sfirst} {slast}".strip()
    return first, last, sfirst, slast, full, ss.get("taxpayer", ""), ss.get("spouse", "")


def form_540(ca, facts, Y):
    f = Form(maps(Y)["forms"]["form_540"], Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = _names(facts)
    addr = facts.get("address") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("name_first", first), ("name_last", last), ("ssn", ssn), ("street", addr.get("street")), ("apt", addr.get("apt")),
                 ("city", addr.get("city")), ("state", addr.get("state")), ("zip", addr.get("zip")),
                 ("dob", mmddyyyy(facts.get("taxpayer_date_of_birth"))), ("county", (facts.get("california") or {}).get("county")),
                 ("page_name", full), ("page_ssn", ssn)):
        f.put(h[k], v)
    if status in ("mfj", "mfs"):
        f.put(h["spouse_first"], sfirst); f.put(h["spouse_last"], slast); f.put(h["spouse_ssn"], sssn)
        if status == "mfj":
            f.put(h["spouse_dob"], mmddyyyy(facts.get("spouse_date_of_birth")))
        else:
            f.put(h["mfs_spouse_name"], " ".join(x for x in (sfirst, slast) if x))
    f.box("status_" + ("qss" if status in ("qss", "qw") else status))
    if addr and not (facts.get("california") or {}).get("physical_address"):
        f.box("same_address")
    L = ca["lines"]
    if L.get("6"):
        f.box("6")
    for k, fld in f.map["counts"].items():
        if L.get(f"{k}_count"):
            f.put(fld, str(L[f"{k}_count"]))
    deps = [d for d in facts.get("dependents") or []]
    for row, d in zip(f.map["dependents"], deps[:3]):
        nm = (d.get("name") or "").split(" ", 1)
        f.put(row[0], d.get("first_name") or nm[0]); f.put(row[1], d.get("last_name") or (nm[1] if len(nm) > 1 else ""))
        f.put(row[2], d.get("ssn") or ""); f.put(row[3], d.get("relationship") or "")
    f.lines({k: v for k, v in L.items() if not k.endswith("_count") and k != "6"})
    f.put(f.map["lines"]["91"], money(L.get("91"), blank_zero=False))
    f.box("31_table" if ca["tax_method"] == "tax_table" else "31_schedule") if L.get("31") else None
    if L.get("91_none"):
        f.box("91_none")
    if L.get("92_box"):
        f.box("92")
    return f


def schedule_ca(ca, facts, Y):
    sc = ca["schedule_ca"]
    if not sc["required"]:
        return None
    f = Form(maps(Y)["forms"]["schedule_ca"], Y)
    fl = f.map["fields"]
    *_, full, ssn, _ = _names(facts)
    f.put(f.map["header"]["name"], full); f.put(f.map["header"]["ssn"], ssn)
    p1 = sc["part_i"]
    for col in ("A", "B", "C"):
        for k, v in p1[col].items():
            f.put(fl.get(col + k), money(v))
    p2 = sc["part_ii"]
    if p2 and ca["itemized"]:
        if not ca.get("federal_itemized", True):
            f.box("not_itemized_federal")
        for col in ("A", "B", "C"):
            for k, v in p2[col].items():
                f.put(fl.get(f"p2{col}{k}"), money(v))
        for k, v in p2["lines"].items():
            f.put(fl.get(f"p2{k}"), money(v))
        f.put(fl.get("p223"), money(ca["lines"]["13"]))
    return f


def schedule_p(ca, facts, Y):
    sp = ca.get("schedule_p")
    if not sp or not sp["required"]:
        return None
    f = Form(maps(Y)["forms"]["schedule_p"], Y)
    *_, full, ssn, _ = _names(facts)
    f.put(f.map["header"]["name"], full); f.put(f.map["header"]["ssn"], ssn)
    f.lines(sp["lines"])
    f.pages = [0, 1]
    return f


def ftb_3514(ca, facts, Y):
    e = ca.get("ftb_3514")
    if not e or not (e["credit"] or e["yctc"]):
        return None
    f = Form(maps(Y)["forms"]["ftb_3514"], Y)
    *_, full, ssn, _ = _names(facts)
    f.put(f.map["header"]["name"], full); f.put(f.map["header"]["ssn"], ssn)
    for k in ("1a", "1b"):
        f.checks.append(tuple(f.map["radios_no"][k]))
    f.lines({k: v for k, v in e["lines"].items() if not isinstance(v, Decimal)})
    for k, (whole, frac) in f.map["decimals"].items():
        if k in e["lines"]:
            w, _, d = str(e["lines"][k]).partition(".")
            f.put(whole, w); f.put(frac, (d + "00")[:2])
    by = {d.get("name"): d for d in facts.get("dependents") or []}
    for row, ch in zip(f.map["children"], e.get("children") or []):
        d = by.get(ch["name"], {})
        nm = (ch.get("name") or "").split(" ", 1)
        f.put(row["first"], d.get("first_name") or nm[0]); f.put(row["last"], d.get("last_name") or (nm[1] if len(nm) > 1 else ""))
        f.put(row["ssn"], d.get("ssn") or ""); f.put(row["dob"], mmddyyyy(ch.get("date_of_birth"))); f.put(row["rel"], ch.get("relationship") or "")
        f.put(row["days"], str(min(365, round((ch.get("months_lived_with_you") or 12) * 365 / 12))))
    return f


ORDER = (("form_540", form_540), ("schedule_ca", schedule_ca), ("schedule_p", schedule_p), ("ftb_3514", ftb_3514))


def fill(ca, facts, tax_year, out_dir, stem="return-ca"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("California forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, build in ORDER:
        form = build(ca, facts, tax_year)
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    packet = os.path.join(out_dir, f"{stem}-packet.pdf")
    import pikepdf
    with pikepdf.Pdf.new() as out:
        for p, pages in files:
            src = pikepdf.Pdf.open(p)
            src.generate_appearance_streams()
            src.flatten_annotations("all")
            out.pages.extend([src.pages[i] for i in pages] if pages else src.pages)
        out.save(packet)
    return {"packet": packet, "files": [p for p, _ in files]}
