"""Fill the North Carolina Department of Revenue's 2025 web-fill Form D-400 and its Schedules S and A and Form
D-400TC from nc_d400.run(). Fields are mapped by name in forms/2025/maps.json. Amounts are whole dollars without
commas, a negative amount with a minus sign, as the web-fill forms ask. Nothing here computes tax.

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


class Form(_StateForm):
    def __init__(self, key, tax_year):
        self.key = key
        mp = maps(tax_year)["forms"][key]
        super().__init__(mp, os.path.join(_FORMS, str(tax_year), mp["pdf"]))

    def amount(self, field, v, blank_zero=True):
        if v is None or isinstance(v, bool) or (v == 0 and blank_zero) or not field:
            return
        self.put(field, ("-" if v < 0 else "") + str(abs(int(v))))

    def lines(self, vals, shown=()):
        for k, fld in self.map["lines"].items():
            v = vals.get(k)
            if isinstance(v, (int,)) and not isinstance(v, bool):
                self.amount(fld, v, blank_zero=k not in shown)


def _who(f, facts):
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    h = f.map["header"]
    f.put(h["last10"], (last or "")[:10].upper()); f.put(h["ssn"], digits(ssn))


def d400(r, facts, Y):
    f = Form("d400", Y)
    h = f.map["header"]
    first, last, sfirst, slast, full, ssn, sssn = SC.names(facts)
    addr = facts.get("address") or {}
    nc = facts.get("north_carolina") or {}
    status = facts.get("filing_status", "single")
    for k, v in (("ssn", digits(ssn)), ("first", first.upper()), ("last", last.upper()), ("street", (addr.get("street") or "").upper()),
                 ("apt", addr.get("apt")), ("city", (addr.get("city") or "").upper()), ("state", (addr.get("state") or "").upper()),
                 ("zip", digits(addr.get("zip"))[:5]), ("county", (nc.get("county") or "")[:5].upper()), ("last10", last[:10].upper())):
        f.put(h[k], v)
    if status == "mfj":
        f.put(h["sp_ssn"], digits(sssn)); f.put(h["sp_first"], sfirst.upper()); f.put(h["sp_last"], (slast or last).upper())
        f.box("res_sp_yes")
    if status == "mfs":
        f.put(h["mfs_name"], f"{sfirst} {slast}".strip().upper()); f.put(h["mfs_ssn"], digits(sssn))
    f.box("res_tp_yes")
    f.box(f"status_{status}")
    vet = nc.get("veteran") or {}
    if "taxpayer" in vet:
        f.box("vet_tp_yes" if vet["taxpayer"] else "vet_tp_no")
    if status == "mfj" and "spouse" in vet:
        f.box("vet_sp_yes" if vet["spouse"] else "vet_sp_no")
    if not nc.get("federal_extension"):
        f.box("fedext_no")
    L = r["lines"]
    f.box("itemized" if L["11_itemized"] else "std")
    if L.get("18_none"):
        f.box("no_use_tax")
    f.lines(L, shown=("6", "8", "11", "12a", "12b", "14", "15", "17", "19", "23", "25"))
    if L["10a"]:
        f.put(f.map["lines"]["10a"], str(L["10a"]))
    return f


def sched(key, vals, facts, Y, shown=()):
    if not vals:
        return None
    f = Form(key, Y)
    _who(f, facts)
    f.lines(vals, shown)
    return f


def tc(r, facts, Y):
    T = r.get("d400tc")
    if not T:
        return None
    f = Form("tc", Y)
    _who(f, facts)
    f.lines(T, shown=("1", "4", "16", "17", "18", "20"))
    if "3" in T:
        f.put(f.map["lines"]["3"], f"{T['3']:.4f}")
    f.put(f.map["lines"]["7b"], str(T["7b"]))
    return f


def fill(r, facts, tax_year, out_dir, stem="return-nc"):
    problems = check_forms(tax_year)
    if problems:
        raise FileNotFoundError("North Carolina forms not ready: " + "; ".join(problems))
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for key, form, pages in (("d400", d400(r, facts, tax_year), [1, 2]),
                             ("schs", sched("schs", r.get("schedule_s"), facts, tax_year, ("16", "41")), [1, 2]),
                             ("scha", sched("scha", r.get("schedule_a"), facts, tax_year, ("3", "5", "10")), [1]),
                             ("tc", tc(r, facts, tax_year), [1])):
        if form is not None:
            files.append((form.write(os.path.join(out_dir, f"{stem}-{key}.pdf")), pages))
    packet = SC.packet(files, os.path.join(out_dir, f"{stem}-packet.pdf"))
    return {"packet": packet, "files": [p for p, _ in files]}
