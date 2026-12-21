"""Fill the Division of Taxation's fillable 2025 PDFs (NJ-1040, Schedules NJ-DOP, NJ-HCC and NJ-COJ) from nj_1040.run().

fill(nj, facts, tax_year, out_dir, stem) -> {"packet": path, "files": [paths]}
The NJ-1040 has one box per digit: each amount goes right-aligned into its row of boxes, the last two being cents (.00).
Zeros blank, except line 51 (use tax), which shows 0.00. Nothing here computes tax.
"""
import importlib.util, json, os
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))
_FORMS = os.path.join(_HERE, "..", "forms")


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
FP = SC.federal_filler()
money = FP.money
_StateForm = SC.form_class()


def maps(tax_year):
    return json.load(open(os.path.join(_FORMS, str(tax_year), "maps.json")))


def check_forms(tax_year):
    return SC.check_forms(_FORMS, tax_year, maps(tax_year))


def Form(key, tax_year):
    mp = maps(tax_year)["forms"][key]
    return _StateForm(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))


def digits(f, boxes, value, cents=True, blank_zero=True):
    """Right-align a whole-dollar amount (and 00 cents) into one-character boxes."""
    if value in (None, "") or (blank_zero and not value):
        return
    s = str(int(value)) + ("00" if cents else "")
    if len(s) > len(boxes):
        raise ValueError(f"{value} doesn't fit {len(boxes)} boxes")
    for name, ch in zip(boxes[len(boxes) - len(s):], s):
        f.put(name, ch)


def chars(f, boxes, text):
    for name, ch in zip(boxes, "".join(c for c in str(text or "") if c.isalnum())):
        f.put(name, ch)


def _nj_name(facts):
    nm = facts.get("names") or {}
    last, first = nm.get("taxpayer_last") or "", nm.get("taxpayer_first") or ""
    s = f"{last}, {first}".strip(", ")
    if facts.get("filing_status") == "mfj" and nm.get("spouse_first"):
        s += f" & {nm['spouse_first']}" + (f" {nm['spouse_last']}" if nm.get("spouse_last") and nm.get("spouse_last") != last else "")
    return s


def nj1040(nj, facts, Y):
    f = Form("nj1040", Y)
    h = f.map["header"]
    ss = facts.get("ssns") or {}
    status = facts.get("filing_status", "single")
    njf = facts.get("new_jersey") or {}
    addr = facts.get("address") or {}
    chars(f, h["ssn"], ss.get("taxpayer"))
    if status == "mfj":
        chars(f, h["spouse_ssn"], ss.get("spouse"))
    if status == "mfs":
        chars(f, h["mfs_spouse_ssn"], ss.get("spouse"))
    name = _nj_name(facts)
    f.put(h["name"], name)
    f.put(h["address"], " ".join(x for x in (addr.get("street"), addr.get("apt")) if x))
    f.put(h["city"], addr.get("city")); f.put(h["state"], addr.get("state")); f.put(h["zip"], addr.get("zip"))
    chars(f, h["county_code"], njf.get("county_municipality_code"))
    for n in h["page_name"]:
        f.put(n, name)
    for n in h["page_ssn"]:
        f.put(n, ss.get("taxpayer"))
    f.box("status_" + ("qss" if status in ("qss", "qw") else status))
    f.box("digital_yes" if facts.get("digital_assets") else "digital_no")
    E = nj["exemptions"]
    for line in ("6", "7", "8", "9"):
        who = E.get(f"{line}_who") or []
        for w in who:
            f.box(f"{line}_{w}")
        ex = f.map["exemptions"][line]
        if who:
            f.put(ex["count"], str(len(who))); f.put(ex["amount"], money(E[line]))
    for line in ("10", "11", "12"):
        n = E.get(f"{line}_count") or 0
        ex = f.map["exemptions"][line]
        if n:
            chars(f, ex["count"], f"{n:02d}"); f.put(ex["amount"], money(E[line]))
    L = nj["lines"]
    rows = f.map["lines"]
    digits(f, rows["13"]["digits"], E["13"])
    for d, row in zip(nj.get("dependents_listed") or [], f.map["dependents"]):
        f.put(row["name"], d["name"]); chars(f, row["ssn"], d.get("ssn")); chars(f, row["year"], (d.get("date_of_birth") or "")[:4])
    for k, row in rows.items():
        if k == "13" or not isinstance(L.get(k), int) or isinstance(L.get(k), bool):
            continue
        digits(f, row["digits"], L[k], blank_zero=k not in f.map["zero_shown"])
    if L.get("44") and L.get("44_code"):
        chars(f, rows["44"]["prefix"], L["44_code"])
    if L.get("65_count"):
        chars(f, rows["65"]["prefix"], str(L["65_count"]))
    if L.get("40b"):
        f.box("40b_" + L["40b"])
    if L.get("53c_oval"):
        f.box("53c_oval")
    return f


def njhcc(nj, facts, Y):
    if not nj.get("nj_hcc_required") or not nj["lines"].get("53c_oval"):
        return None
    f = Form("njhcc", Y)
    f.put(f.map["header"]["name"], _nj_name(facts)); f.put(f.map["header"]["ssn"], (facts.get("ssns") or {}).get("taxpayer"))
    f.box("yes")
    f.pages = [0]
    return f


def njcoj(nj, facts, Y):
    c = nj.get("coj")
    if not c:
        return None
    f = Form("njcoj", Y)
    mp = f.map
    f.put(mp["header"]["name"], _nj_name(facts)); f.put(mp["header"]["ssn"], (facts.get("ssns") or {}).get("taxpayer"))
    f.put(mp["jurisdiction"], c.get("jurisdiction")); chars(f, mp["code"], c["code"])
    pt = nj.get("property_tax") or {}
    vals = {"1": c["1"], "2": c["2"], "4B": nj["lines"]["39"], "6B": c["6B"], "7B": c["7B"], "8B": c["8B"], "9a": c["9a"], "9B": c["9B"]}
    if pt.get("eligible"):
        vals.update({"4A": nj["lines"]["39"], "5a": pt["paid"], "5A": pt["deduction"], "6A": c["6A"], "7A": c["7A"], "8A": c["8A"], "9A": c["9A"]})
    for k, v in vals.items():
        f.put(mp["lines"][k], money(v, blank_zero=False))
    f.put(mp["lines"]["3"], str((Decimal(c["3"]) * 100).quantize(Decimal("0.00001"))))
    return f


def njdop(nj, facts, Y):
    """Schedule NJ-DOP. More sales than the six printed rows: one total row pointing to the enclosed list."""
    d = nj.get("dop")
    if not d:
        return None
    f = Form("njdop", Y)
    mp = f.map
    f.put(mp["header"]["name"], _nj_name(facts)); f.put(mp["header"]["ssn"], (facts.get("ssns") or {}).get("taxpayer"))

    def amt(pair, v):
        f.put(pair[0], money(v, blank_zero=False)); f.put(pair[1], "00")
    day = lambda x: f"{x[5:7]}/{x[8:10]}/{x[:4]}" if x and len(x) == 10 and x[4] == "-" else (x or "")
    rows = d["rows"]
    if len(rows) > len(mp["rows"]):
        rows = [{"description": f"{len(rows)} sales: list enclosed", "date_acquired": "Various", "date_sold": "Various",
                 **{k: sum(r[k] for r in rows) for k in ("proceeds", "basis", "gain")}}]
    for r, m in zip(rows, mp["rows"]):
        f.put(m["description"], r["description"]); f.put(m["acquired"], day(r["date_acquired"])); f.put(m["sold"], day(r["date_sold"]))
        f.put(m["proceeds"], money(r["proceeds"], blank_zero=False)); f.put(m["basis"], money(r["basis"], blank_zero=False))
        amt((m["gain"], m["cents"]), r["gain"])
    for k in ("2", "3"):
        if d[k]:
            amt(mp["lines"][k], d[k])
    amt(mp["lines"]["4"], d["4"])
    f.pages = [0]
    return f


ORDER = (("nj1040", nj1040), ("njdop", njdop), ("njcoj", njcoj), ("njhcc", njhcc))


def fill(nj, facts, tax_year, out_dir, stem="return-nj"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("New Jersey forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, build in ORDER:
        form = build(nj, facts, tax_year)
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), form.pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
