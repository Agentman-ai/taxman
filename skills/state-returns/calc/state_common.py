"""What every state return shares: money rounding, rules files, W-2 state and local boxes, the federal Schedule A a state
starts from, the PDF writer, and the registry of states (states.json) that taxman prepare and review walk.

A state skill (skills/<state skill>/calc/<module>.py) provides:
  run(facts, fed, tax_year) -> {"summary": {...}, "open_items": [{"gap_id", "question"}], "out_of_scope": [...], "notes": [...], ...}
  review_checklist(result, facts) -> [str]          what to check, sign, attach and where to mail
and a filler module with fill(result, facts, tax_year, out_dir) -> {"packet": path, "files": [...]}.
Nothing here computes a state's tax.
"""
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
import importlib.util, json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(_HERE, "..", ".."))


def registry():
    with open(os.path.join(_HERE, "..", "states.json")) as fh:
        return json.load(fh)["states"]


def load_module(skill, mod):
    """Import skills/<skill>/calc/<mod>.py by path (the skills are folders, not a package)."""
    spec = importlib.util.spec_from_file_location(f"{skill.replace('-', '_')}_{mod}", os.path.join(SKILLS, skill, "calc", mod + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_rules(skill, tax_year, name="constants.json", label=None):
    p = os.path.join(SKILLS, skill, "rules", str(tax_year), name)
    if not os.path.exists(p):
        raise ValueError(f"No {label or skill} rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def residence_state(facts):
    return str((facts.get("address") or {}).get("state") or "").upper()


def residency(facts, s):
    """full_year, part_year or nonresident for a registered state: the state block's residency if given; otherwise
    full_year when the address is in that state and nonresident when it isn't."""
    blk = facts.get(s["facts_key"]) or {}
    return blk.get("residency") or ("full_year" if residence_state(facts) == s["state"] else "nonresident")


def states_for(facts):
    """The registered states whose return goes with the federal one: the person's state block is present, or the
    address is in that state. A state with more than one form (New York IT-201 and IT-203) picks by residency."""
    st = residence_state(facts)
    return [s for s in registry() if (facts.get(s["facts_key"]) is not None or st == s["state"])
            and residency(facts, s) in s.get("residency", ["full_year"])]


def run_state(s, facts, fed, tax_year, done=None):
    """Run one state's module. A module whose run() takes `others` gets the returns already prepared, by state
    (New Jersey reads the New York nonresident tax for its credit)."""
    import inspect
    mod = load_module(s["skill"], s["module"])
    if "others" in inspect.signature(mod.run).parameters:
        return mod.run(facts, fed, tax_year, others=done or {})
    return mod.run(facts, fed, tax_year)


def fact_paths():
    """Every facts path a registered state reads (taxman check accepts them)."""
    out, dynamic = set(), set()
    for s in registry():
        with open(os.path.join(SKILLS, s["skill"], "fact_paths.json")) as fh:
            j = json.load(fh)
        k = s["facts_key"]
        out.add(k)
        out.update(f"{k}.{p}" for p in j["paths"])
        out.update(j.get("federal_paths", []))          # facts outside the state block that only the state reads
        dynamic.update(f"{k}.{p}" for p in j.get("open_keys", []))
    return out, dynamic


# ---------------------------------------------------------------- money
def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    """Whole dollars, half up (50 cents or more rounds up)."""
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def round4(x):
    return D(x).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def trunc2(x):
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def bracket_tax(x, brackets):
    """Tax from a rate schedule given as [{over, not_over, base, rate}], not rounded."""
    x = D(x)
    if x <= 0:
        return Decimal(0)
    for b in brackets:
        if b["not_over"] is None or x <= b["not_over"]:
            return D(b["base"]) + (x - D(b["over"])) * D(b["rate"])


def age_at(dob, on):
    d, o = date.fromisoformat(dob), date.fromisoformat(on)
    return o.year - d.year - ((o.month, o.day) < (d.month, d.day))


def walk(v, key):
    """Every non-empty value under `key` anywhere in a nested facts structure."""
    if isinstance(v, dict):
        for k, x in v.items():
            if k == key and x:
                yield x
            yield from walk(x, key)
    elif isinstance(v, list):
        for x in v:
            yield from walk(x, key)


def is_ira(r):
    """Whether a 1099-R is an IRA, SEP or SIMPLE, told the way the federal rules do (retirement-distributions): the box 7
    checkbox (ira_sep_simple), a Roth IRA code (Q, T, J) or a SIMPLE code (S)."""
    codes = set(str(r.get("box7_codes") or "").upper())
    return bool(r.get("ira_sep_simple")) or bool(codes & set("QTJS"))


# ---------------------------------------------------------------- W-2 state and local boxes
def w2_state(facts, code):
    """(state wages from W-2 box 16, state tax from box 17, W-2s with no state boxes at all) for one state."""
    rows = facts.get("w2s") or []
    mine = [r for r in rows if str(r.get("box15_state") or "").upper() == code]
    missing = [r for r in rows if r.get("box15_state") is None and r.get("box16_state_wages") is None]
    return sum(dollars(r.get("box16_state_wages")) for r in mine), sum(dollars(r.get("box17_state_tax")) for r in mine), missing


def w2_local(facts, match):
    """Local tax withheld (box 19) on W-2s whose box 20 locality name contains one of `match` (case-insensitive)."""
    rows = facts.get("w2s") or []
    hit = lambda r: any(m in str(r.get("box20_locality") or "").upper() for m in match)
    return sum(dollars(r.get("box19_local_tax")) for r in rows if hit(r))


def other_state_w2s(facts, code):
    """W-2 states other than the home state (wages the home state taxes; the other state may want a return too)."""
    return sorted({str(r.get("box15_state")).upper() for r in facts.get("w2s") or []
                   if r.get("box15_state") and str(r.get("box15_state")).upper() != code})


def fed_earned(facts):
    return dollars(facts.get("wages_w2")) + sum(dollars(r.get("box1")) for r in facts.get("w2s") or [] if not facts.get("wages_w2"))


# ---------------------------------------------------------------- federal Schedule A
def federal_schedule_a(facts, fed, tax_year, oos, gap_prefix, state_name):
    """Federal Schedule A lines: from the federal return when it itemized, else figured the same way (states that let you
    itemize when the federal return didn't start from these amounts)."""
    sa = (fed.get("forms") or {}).get("schedule_a")
    if sa:
        return dict(sa)
    it = facts.get("itemized_facts")
    if not it:
        return None
    if facts.get("noncash_gifts") or any(walk(facts, "home_office")):
        oos.append({"item": f"{gap_prefix}_itemize_without_federal",
                    "why": f"Itemizing for {state_name} only, with noncash gifts or a home office: the federal Schedule A for {state_name} isn't built for that."})
        return None
    sam = load_module("schedule-a", "schedule_a")
    L = fed["lines"]
    r = sam.run({"filing_status": facts.get("filing_status"), "adjusted_gross_income": dollars(L.get("11b", L.get("11a"))), **it}, tax_year)
    return dict(r["lines"])


# ---------------------------------------------------------------- PDFs
_FP = None


def federal_filler():
    """The federal PDF writer (skills/irs-pdf-output/calc/fill_pdf.py); every state form fills through it."""
    global _FP
    if _FP is None:
        _FP = load_module("irs-pdf-output", "fill_pdf")
    return _FP


def check_forms(forms_dir, tax_year, maps):
    import hashlib
    problems = []
    for name, s in maps["sources"]["forms"].items():
        p = os.path.join(forms_dir, str(tax_year), name)
        if not os.path.exists(p):
            problems.append(f"{name}: missing; download {s['url']}")
        elif hashlib.sha256(open(p, "rb").read()).hexdigest() != s["sha256"]:
            problems.append(f"{name}: a different revision than the one mapped")
    return problems


def _open_plain(path):
    """A form PDF as pypdf can read it. Some states publish their fill-in forms encrypted with an empty password
    (North Carolina's use AES-256), which pypdf can open only with the optional cryptography package; pikepdf, already
    a dependency, removes the encryption in memory. The file on disk is unchanged."""
    import io, pikepdf
    with pikepdf.open(path) as pdf:
        if not pdf.is_encrypted:
            return path
        buf = io.BytesIO()
        pdf.save(buf)
    buf.seek(0)
    return buf


def form_class():
    FP = federal_filler()

    class StateForm(FP.Form):
        def __init__(self, mp, path):
            self.map = mp
            self.reader = FP.PdfReader(_open_plain(path))
            self.text, self.checks, self.pages = {}, [], None

        def box(self, key):
            cb = self.map["checkboxes"].get(key)
            if cb:
                self.checks.append(tuple(cb))
    return StateForm


def names(facts):
    """(first, last, spouse first, spouse last, name line, taxpayer SSN, spouse SSN) as the federal filler writes them."""
    nm, ss = facts.get("names") or {}, facts.get("ssns") or {}
    first, last = nm.get("taxpayer_first") or "", nm.get("taxpayer_last") or ""
    sfirst, slast = nm.get("spouse_first") or "", nm.get("spouse_last") or (last if nm.get("spouse_first") else "")
    full = " ".join(x for x in (first, last) if x)
    if facts.get("filing_status") == "mfj" and sfirst:
        full = f"{first} & {sfirst} {slast}".strip()
    return first, last, sfirst, slast, full, ss.get("taxpayer", ""), ss.get("spouse", "")


def _blank_off_states(pdf):
    """Give every checkbox or radio widget an empty Off appearance when it has none. Without one, flattening draws the
    On appearance for boxes that are off (the DTF's radio buttons, for example)."""
    import pikepdf
    for page in pdf.pages:
        for a in page.obj.get("/Annots") or []:
            ap = a.get("/AP")
            n = ap.get("/N") if ap is not None else None
            if isinstance(n, pikepdf.Dictionary) and "/Off" not in n and str(a.get("/AS", "/Off")) == "/Off":
                n["/Off"] = pdf.make_stream(b"", {"/Type": pikepdf.Name.XObject, "/Subtype": pikepdf.Name.Form, "/BBox": [0, 0, 1, 1]})


def _drop_buttons(pdf):
    """Remove push buttons (Print, Reset Form): they are screen controls, not part of the return."""
    import pikepdf
    for page in pdf.pages:
        annots = page.obj.get("/Annots")
        if annots is None:
            continue
        keep = []
        for a in annots:
            par = a.get("/Parent")
            ft = a.get("/FT") or (par.get("/FT") if par is not None else None)
            ff = int(a.get("/Ff") or (par.get("/Ff") if par is not None else 0) or 0)
            if not (ft == "/Btn" and ff & 65536):
                keep.append(a)
        if len(keep) != len(annots):
            page.obj["/Annots"] = pikepdf.Array(keep)


def packet(files, path):
    """Merge filled forms (path, pages or None) into one flattened packet."""
    import pikepdf
    with pikepdf.Pdf.new() as out:
        for p, pages in files:
            src = pikepdf.Pdf.open(p)
            _blank_off_states(src)
            _drop_buttons(src)
            states = [(a, a.get("/AS")) for page in src.pages for a in page.obj.get("/Annots") or [] if a.get("/AS") is not None]
            src.generate_appearance_streams()
            for a, st in states:   # qpdf's pass can turn an Off box on when its field's value names a sibling; keep what was set
                a["/AS"] = st
            src.flatten_annotations("all")
            out.pages.extend([src.pages[i] for i in pages] if pages else src.pages)
        out.save(path)
    return path
