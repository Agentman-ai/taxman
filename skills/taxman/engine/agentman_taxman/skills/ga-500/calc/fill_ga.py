"""Fill the Georgia Department of Revenue's 2025 Form 500 (pages 1-5), Schedule 1 (pages 1-2) and Form IND-CR 202
from ga_500.run(). Georgia publishes Form 500 only as a blank form to print and fill by hand (its fillable version is
online-only), so this writes each character into its printed box: forms/2025/maps.json holds the box positions, found
from the drawn box borders. Amounts are whole dollars, right-aligned (the cents are printed); a negative amount gets
a minus sign before it, as the form asks. Nothing here computes tax.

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


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    return SC.check_forms(_FORMS, tax_year, maps(tax_year))


def digits(s):
    return "".join(ch for ch in str(s or "") if ch.isdigit())


class Overlay:
    """Characters to draw into the cells of the printed boxes, by page."""

    def __init__(self, mp, tax_year):
        self.map, self.year = mp, tax_year
        self.marks = {}     # page -> [(x, baseline_from_top, text)]

    def text(self, key, s, spec=None):
        f = spec or self.map["fields"].get(key)
        if f is None or s in (None, ""):
            return
        s = str(s).upper()
        cells = [c for i, c in enumerate(f["cells"]) if i not in f["skip"]]
        if f["align"] == "right":
            s = s[-len(cells):]
            cells = cells[len(cells) - len(s):]
        else:
            s = s[:len(cells)]
        for ch, (x0, x1) in zip(s, cells):
            if ch != " ":
                self.marks.setdefault(f["page"], []).append(((x0 + x1) / 2, f["bottom"] - 4.5, ch))

    def amount(self, key, v, blank_zero=True, spec=None):
        if v is None or (v == 0 and blank_zero):
            return
        v = int(v)
        self.text(key, ("-" if v < 0 else "") + str(abs(v)), spec)

    def box(self, key):
        b = self.map["boxes"][key]
        self.marks.setdefault(b["page"], []).append((b["x"] + b["size"] / 2, b["top"] + b["size"] - 1.2, "X"))

    def write(self, pages, path):
        """Draw the characters in Courier-Bold (a standard PDF font: monospaced, 0.6 em wide) onto the kept pages."""
        import pikepdf
        size = self.map.get("font_size", 10)
        src = pikepdf.Pdf.open(os.path.join(_FORMS, str(self.year), self.map["pdf"]))
        font = src.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name("/Courier-Bold"),
                                                    Encoding=pikepdf.Name.WinAnsiEncoding))
        with pikepdf.Pdf.new() as out:
            for pg in pages:
                page = src.pages[pg]
                h = float(page.mediabox[3])
                ops = ["q", "BT", f"/TxCoB {size} Tf"]
                for x, top, ch in self.marks.get(pg, []):
                    esc = ch.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                    ops.append(f"1 0 0 1 {x - 0.3 * size:.2f} {h - top:.2f} Tm ({esc}) Tj")
                ops += ["ET", "Q"]
                page.contents_coalesce()
                page.contents_add(src.make_stream(("\n".join(ops)).encode("latin-1")), prepend=False)
                page.add_resource(font, pikepdf.Name.Font, pikepdf.Name("/TxCoB"), replace_existing=True)
                out.pages.append(page)
            out.save(path)
        return path


def _mmddyyyy(d):
    return date.fromisoformat(d).strftime("%m%d%Y") if d else ""


def ga500(r, facts, Y):
    mp = maps(Y)["forms"]["ga500"]
    o = Overlay(mp, Y)
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    ga = facts.get("georgia") or {}
    L = r["lines"]
    ss = digits(ssn)
    for k, v in (("first", first), ("last", last), ("ssn", ss), ("dob", _mmddyyyy(facts.get("taxpayer_date_of_birth"))),
                 ("street", addr.get("street")), ("street2", addr.get("apt")), ("city", addr.get("city")), ("state", addr.get("state")),
                 ("zip", digits(addr.get("zip"))), ("L4", "1"), ("L5", L["5"])):
        o.text(k, v)
    if facts.get("filing_status") in ("mfj", "mfs"):
        o.text("sp_first", sfirst); o.text("sp_last", slast or last); o.text("sp_ssn", digits(sssn))
        o.text("sp_dob", _mmddyyyy(facts.get("spouse_date_of_birth")))
    for pg in (1, 2, 3, 4, 5, 6, 16):
        o.text(f"ssn_p{pg}", ss)
    for k in ("7a", "7b", "7c"):
        o.amount("L" + k, L[k])
    for i, d in enumerate((facts.get("dependents") or [])[:4]):
        nm = " ".join(x for x in (d.get("first_name"), d.get("middle_initial")) if x)
        o.text(f"dep{i+1}_first", nm); o.text(f"dep{i+1}_last", d.get("last_name"))
        o.text(f"dep{i+1}_ssn", digits(d.get("ssn"))); o.text(f"dep{i+1}_rel", d.get("relationship"))
    shown = ("8", "10", "13", "14", "15a", "15c", "16", "22", "23", "28")
    for k in ("8", "9", "10", "11", "12a", "12b", "12c", "13", "14", "15a", "15b", "15c", "16", "17a", "17b", "17c", "18", "19", "20",
              "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "45", "46"):
        if k == "11" and r.get("itemized"):
            continue
        o.amount("L" + k, L.get(k), blank_zero=k not in shown)
    if L["14"]:
        o.amount("L14_count", L["14_count"])
    for key, w in zip("ABCDEF", r.get("ga_withholding") or []):
        st = mp["statements"][key]
        o.box(f"stmt{key}_w2"); o.box(f"stmt{key}_fein")
        o.text(None, digits(w.get("ein") or w.get("employer_ein")), st["ein"]); o.text(None, w.get("state_id") or w.get("box15_state_id"), st["state_id"])
        o.amount(None, w.get("box16_state_wages"), spec=st["wages"]); o.amount(None, w.get("box17_state_tax"), spec=st["tax"])
    dd = ga.get("direct_deposit") or {}
    if L["46"] and dd.get("routing") and dd.get("account"):
        o.text("routing", digits(dd["routing"])); o.text("account", digits(dd["account"]))
        o.box("dd_savings" if str(dd.get("type", "")).lower().startswith("s") else "dd_checking")
    pages = list(mp["pages"]["form500"])
    S1 = r.get("schedule_1")
    if S1:
        for k, v in S1.items():
            o.amount("S1_" + k, v, blank_zero=k not in ("6", "13", "14"))
        pages += mp["pages"]["schedule_1"]
    RE = r.get("retirement_exclusion")
    if RE:
        for who, p in (("t", "taxpayer"), ("s", "spouse")):
            for k, v in (RE.get(p) or {}).items():
                if k != "age" and k != "4":
                    o.amount(f"RE_{who}{k}", v, blank_zero=k not in ("3", "5", "14", "15", "16", "17"))
        pages += mp["pages"]["retirement_exclusion"]
    if r.get("ind_cr_202"):
        o.amount("CR202_1", r.get("federal_child_care_credit"))
        o.amount("CR202_3", r["ind_cr_202"]); o.amount("CR202_4", L["20"], blank_zero=False)
        pages += mp["pages"]["ind_cr_202"]
    return o, pages


def fill(r, facts, tax_year, out_dir, stem="return-ga"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("Georgia forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    o, pages = ga500(r, facts, tax_year)
    p = o.write(pages, os.path.join(out_dir, f"{stem}-ga500.pdf"))
    packet = SC.packet([(p, None)], os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p]}
