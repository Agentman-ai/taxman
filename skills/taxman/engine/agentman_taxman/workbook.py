"""The tax workbook: one private page that keeps a person's tax answers and lets them add documents and fix figures.

`new` writes the page and the entries to load into its database; Claude creates the page. `update` reads the entries back,
turns them into facts, and prepares the return (2025) or the estimate (2026). The page holds no tax rules and works out no
tax: questions.json lists what it asks and which fact each answer is.

Never sent to the page: Social Security numbers, employer IDs and account numbers. They stay in the facts file.
"""
import copy, json, os, re
from datetime import date

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workbook")
CAPABILITIES = {"db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}, "sample": {"images": True}}
PRIVATE = re.compile(r"(^|_)(ssn|ein|tin|itin|account_number|routing_number)$")
SSN = re.compile(r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b")
# Facts with no place on the page. The overview says they're kept in the chat.
IN_CHAT = {"businesses": "self-employment", "properties": "rental property", "farms": "farm income", "farm_rentals": "farm rental income",
           "partnerships": "K-1 income", "s_corporations": "K-1 income", "k1s": "K-1 income", "foreign_wages": "foreign wages",
           "foreign_accounts": "foreign accounts", "form_2555": "foreign earned income exclusion", "foreign_tax_carryovers": "foreign tax carryovers",
           "energy_improvements": "home energy improvements", "clean_vehicles": "clean vehicle credit", "household_employees": "household employees",
           "w2gs": "gambling winnings", "gambling_winnings": "gambling winnings", "casualties": "casualty losses", "educators": "educator expenses",
           "new_york": "New York return", "new_jersey": "New Jersey return", "pennsylvania": "Pennsylvania return", "illinois": "Illinois return",
           "ohio": "Ohio return", "georgia": "Georgia return", "north_carolina": "North Carolina return", "virginia": "Virginia return",
           "michigan": "Michigan return", "arizona": "Arizona return", "indiana": "Indiana return", "maryland": "Maryland return"}


def schema(tax_year=2025):
    text = open(os.path.join(HERE, "questions.json"), encoding="utf-8").read()
    q = json.loads(text.replace("{{TAX_YEAR}}", str(tax_year)).replace("{{PRIOR_YEAR}}", str(tax_year - 1)))
    keep = [s for s in q["sections"] if tax_year in s.get("years", [tax_year])]
    from . import __version__
    return {**q, "tax_year": tax_year, "version": __version__, "sections": keep,
            "tabs": [t for t in q["tabs"] if t[0] == "overview" or any(s["tab"] == t[0] for s in keep)]}


# ---- facts by path: a.b, a[0].b
def _keys(path):
    return [int(k) if k.isdigit() else k for k in re.findall(r"[^.\[\]]+", path)]


def _get(d, path):
    for k in _keys(path):
        if isinstance(k, int):
            if not isinstance(d, list) or k >= len(d):
                return None
        elif not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _put(d, path, value):
    ks = _keys(path)
    for i, k in enumerate(ks):
        last = i == len(ks) - 1
        empty = None if last else [] if isinstance(ks[i + 1], int) else {}
        if isinstance(k, int):
            while len(d) <= k:
                d.append(0 if last else copy.copy(empty))
        elif not last and not isinstance(d.get(k), (list if isinstance(ks[i + 1], int) else dict)):
            d[k] = copy.copy(empty)
        if last:
            d[k] = value
        else:
            d = d[k]


def _drop(d, path):
    """Removes a fact, and any containers that leaves empty."""
    ks, trail = _keys(path), []
    if _get(d, path) is None:
        return
    for k in ks:
        trail.append((d, k))
        d = d[k]
    for i, (box, k) in enumerate(reversed(trail)):
        if i and box[k]:
            return
        if isinstance(box, list) and k != len(box) - 1:
            box[k] = 0 if not i else box[k]      # a list position (spouse's benefits) keeps its place
            return
        del box[k]


def _num(v):
    f = float(v)
    return int(f) if f == int(f) else f


def _store(v, f=None):
    """A fact as the page keeps it, or None when the page has no way to show it."""
    f = f or {"type": "codes" if isinstance(v, list) else "text"}
    t = f["type"]
    if v is None or v == "":
        return None
    if t == "codes":
        ok = isinstance(v, list) and all(isinstance(x, dict) and set(x) == {"code", "amount"} for x in v)
        return (", ".join(f"{x['code']} {_num(x['amount'])}" for x in v) or None) if ok else None
    if t == "yesno":
        return v if isinstance(v, bool) else None
    if t in ("money", "number"):
        return str(_num(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    if isinstance(v, (dict, list, bool)):
        return None
    v = str(v)
    if f.get("options"):
        return v if v in [o[0] for o in f["options"]] else None
    return None if SSN.search(v) else v


def _fact(f, v):
    t = f["type"]
    if t in ("money", "number"):
        return _num(str(v).replace(",", "").replace("$", ""))
    if t == "yesno":
        return str(v).lower() == "true"
    if t == "codes":
        out = []
        for part in filter(None, (x.strip() for x in str(v).split(","))):
            code, amount = part.split()
            out.append({"code": code.upper(), "amount": _num(amount)})
        return out
    return str(v)


# ---- what shows, given the answers
def _val(docs, i, f):
    v = ((docs.get(i) or {}).get("values") or {}).get(f)
    return None if v == "" else v


def _visible(rule, docs):
    return all(_val(docs, *k.split(".")) in want for k, want in (rule or {}).items())


def _on(s, docs):
    return (not s.get("gate") or _val(docs, "applies", s["gate"]) is True) and _visible(s.get("when"), docs)


def _items(s, docs):
    if not s.get("repeat"):
        return [s["id"]]
    return sorted((i for i, d in docs.items() if d.get("section") == s["id"]), key=lambda i: (docs[i].get("order") or 0, i))


def _name(s, docs, i):
    return " ".join(str(_val(docs, i, f)) for f in s.get("name", []) if _val(docs, i, f) is not None) or (f"a new {s['one']}" if s.get("repeat") else s["title"])


# ---- facts -> entries
def entries(facts, source=None, tax_year=2025):
    """The page's database entries for these facts. source: {"w2s[0]": "Acme W-2"} says which document each came from."""
    source, docs, gates = source or {}, {}, {}
    status, state = facts.get("filing_status"), _get(facts, "address.state")
    docs["applies"] = {"section": "applies", "order": 0, "values": gates, "src": {}}
    n = 0

    def values(s, row):
        return {f["id"]: v for f in s["fields"] if _visible(f.get("when"), docs) for v in [_store(_get(row, f["fact"]), f)] if v is not None}

    for s in schema(tax_year)["sections"]:
        if not _visible(s.get("when"), docs):
            continue
        base = {"section": s["id"], "src": {}, "checked": True}
        if s.get("repeat"):
            rows = facts.get(s["fact"]) if isinstance(facts.get(s["fact"]), list) else []
            for i, row in enumerate(rows):
                if s.get("gate"):
                    gates[s["gate"]] = True
                v, extra = values(s, row), copy.deepcopy(row)
                for f in s["fields"]:
                    if f["id"] in v:
                        _drop(extra, f["fact"])
                docs[f"{s['id']}-{i + 1}"] = {**base, "order": n, "values": v, "extra": _public(extra), "from": source.get(f"{s['fact']}[{i}]", "your chat")}
                n += 1
        else:
            v = values(s, facts)
            if not v:
                continue
            if s.get("gate"):
                gates[s["gate"]] = True
            docs[s["id"]] = {**base, "order": n, "values": v, "from": source.get(s["id"], "your chat")}
            n += 1
    return docs


def _public(v):
    """Without the numbers that must never leave the facts file."""
    if isinstance(v, dict):
        return {k: _public(x) for k, x in v.items() if not (PRIVATE.search(k) and not isinstance(x, bool))}
    if isinstance(v, list):
        return [_public(x) for x in v]
    return SSN.sub("", v) if isinstance(v, str) else v


def _restore(row, base):
    """Puts back what _public left out, from the facts file's own row."""
    for k, v in base.items():
        if PRIVATE.search(k) and not isinstance(v, bool):
            row.setdefault(k, v)
        elif isinstance(v, dict) and isinstance(row.get(k), dict):
            _restore(row[k], v)


def in_chat(facts):
    return sorted({label for k, label in IN_CHAT.items() if facts.get(k)})


# ---- entries -> facts
def to_facts(docs, base=None, tax_year=2025):
    """Facts from the page's entries. `base` is the facts file so far: anything the page doesn't show stays as it is there."""
    facts = copy.deepcopy(base or {})
    for s in schema(tax_year)["sections"]:
        if s.get("gate") and _val(docs, "applies", s["gate"]) is None:
            continue                                     # never opened on the page
        shown = _on(s, docs)
        if s.get("repeat"):
            old = facts.pop(s["fact"], None) or []
            rows = []
            for i in _items(s, docs) if shown else []:
                row = copy.deepcopy(docs[i].get("extra") or {})
                for f in s["fields"]:
                    if _visible(f.get("when"), docs) and _val(docs, i, f["id"]) is not None:
                        _put(row, f["fact"], _fact(f, _val(docs, i, f["id"])))
                keys = [f["fact"] for f in s["fields"] if f["id"] in s.get("name", [])]
                twin = next((o for o in old if keys and all(_get(o, k) == _get(row, k) for k in keys)), None)
                if twin is not None:
                    old = [o for o in old if o is not twin]
                    _restore(row, twin)
                rows.append(row)
            if rows:
                facts[s["fact"]] = rows
            continue
        if not shown:
            if s.get("gate") and _visible(s.get("when"), docs):
                for r in s["roots"]:
                    facts.pop(r, None)
            elif s["id"] in docs:                        # it was asked once and no longer applies: a former spouse, a former state
                for f in s["fields"]:
                    _drop(facts, f["fact"])
                for r in s.get("roots", []):
                    facts.pop(r, None)
            continue
        for f in s["fields"]:
            v = _val(docs, s["id"], f["id"])
            if not _visible(f.get("when"), docs):
                if v is not None:
                    _drop(facts, f["fact"])
            elif v is not None:
                _put(facts, f["fact"], _fact(f, v))
            elif _store(_get(facts, f["fact"]), f) is not None:
                _drop(facts, f["fact"])                  # cleared on the page
    return facts


def missing(docs, tax_year=2025):
    return [{"entry": _name(s, docs, i), "question": f["label"]} for s in schema(tax_year)["sections"] if _on(s, docs) for i in _items(s, docs)
            for f in s["fields"] if f.get("required") and _visible(f.get("when"), docs) and _val(docs, i, f["id"]) is None]


def unchecked(docs, tax_year=2025):
    """Forms Claude read from a file that the person hasn't confirmed yet."""
    return [{"name": _name(s, docs, i), "from": docs[i].get("from")} for s in schema(tax_year)["sections"] if _on(s, docs)
            for i in _items(s, docs) if (docs.get(i) or {}).get("checked") is False]


def fingerprint(docs):
    """FNV-1a over every answer. The page works out the same value (mark() in template.html) to tell whether results are current."""
    show = lambda v: str(v).lower() if isinstance(v, bool) else str(v)
    lines = [f"{i}\t{k}\t{show(v)}" for i, d in docs.items() for k, v in (d.get("values") or {}).items() if v not in (None, "")]
    h = 0x811C9DC5
    for b in "\n".join(sorted(lines, key=lambda x: x.encode("utf-16-be"))).encode():
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def rows(text):
    """Entries as the database lists them: a JSON list, or one JSON object per line, each {id, data}."""
    try:
        got = json.loads(text)
        got = got.get("documents") or got.get("docs") or [got] if isinstance(got, dict) else got
    except ValueError:
        got = [json.loads(x) for x in text.splitlines() if x.lstrip().startswith("{") and '"data"' in x]
    return {r.get("id") or r["path"].split("/")[-1]: r["data"] for r in got if isinstance(r, dict) and "data" in r and not str(r.get("path", "entries/")).startswith("status/")}


# ---- commands
def new(facts, out, source=None, tax_year=None):
    year = tax_year or facts.get("tax_year") or 2025
    q = schema(year)
    note = "" if year == 2025 else f"This is a {year} draft estimate for planning. It can’t be filed. "
    page = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    page = page.replace("{{WORKBOOK_JSON}}", json.dumps(q, ensure_ascii=False).replace("</", "<\\/")).replace("{{TAX_YEAR}}", str(year)).replace("{{YEAR_NOTE}}", note)
    os.makedirs(out, exist_ok=True)
    writes = [{"op": "set", "path": f"entries/{i}", "data": d} for i, d in entries(facts, source, year).items()]
    if in_chat(facts):
        writes.append({"op": "set", "path": "status/chat", "data": {"items": in_chat(facts)}})
    paths = {"page": os.path.join(out, "index.html"), "writes": os.path.join(out, "entries.json"), "facts": os.path.join(out, "facts.json")}
    open(paths["page"], "w", encoding="utf-8").write(page)
    json.dump(writes, open(paths["writes"], "w"), indent=1)
    json.dump({**facts, "tax_year": year}, open(paths["facts"], "w"), indent=1)
    return {"title": f"My {year} tax workbook", "capabilities": CAPABILITIES, **paths, "write_count": len(writes)}


def update(docs, out, base=None, tax_year=None, pdf=False):
    """Facts from the page, then the return. Nothing is prepared while a form is unconfirmed or an answer is missing."""
    from . import __version__, DRAFT_YEARS, cli
    year = tax_year or (base or {}).get("tax_year") or 2025
    facts = {**to_facts(docs, base, year), "tax_year": year}
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "facts.json")
    json.dump(facts, open(path, "w"), indent=1)
    res = {"facts": path, "unchecked": unchecked(docs, year), "missing": missing(docs, year), "facts_warnings": cli.check(facts)}
    if res["unchecked"] or res["missing"]:
        return res
    line = lambda name, refund, owed: {"name": name, "refund": _num(refund or 0), "owed": _num(owed or 0)}
    if year in DRAFT_YEARS:
        r = cli.estimate(path, out)
        L = r["form_1040_2026_draft"]
        returns, questions = [line("Federal estimate:", L.get("overpaid"), L.get("amount_owed"))], []
        res["not_covered"] = r["not_in_estimate"]
    else:
        r = cli.prepare(path, out, pdf)
        L = r["form_1040"]
        returns, questions = [line("Federal", L.get("refund"), L.get("amount_owed"))], []
        res["packets"] = [r["packet"]] if pdf else []
        res["not_covered"], res["form_gaps"] = r["out_of_scope"], r["form_gaps"]
        for st in cli.state_returns(facts):
            x = r[st["facts_key"]]
            money = next(v for v in x.values() if isinstance(v, dict) and ("refund" in v or "amount_owed" in v or "amount_due" in v))
            returns.append(line(st["name"], money.get("refund"), money.get("amount_owed", money.get("amount_due"))))
            questions += x["open_questions"]
            res["packets"] += [x["packet"]] if pdf else []
            res["not_covered"] = res["not_covered"] + x["out_of_scope"]
    status = {"fingerprint": fingerprint(docs), "prepared_on": date.today().isoformat(), "version": __version__, "returns": returns, "questions": questions}
    json.dump(status, open(os.path.join(out, "status.json"), "w"), indent=1)
    res.update(status=status, write=[{"op": "set", "path": "status/result", "data": status}])
    return res
