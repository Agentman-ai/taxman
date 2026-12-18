"""Ohio SD 100 school district income tax return, tax year 2025, from oh_it1040.run().

run(facts, fed, it, tax_year) -> SD 100 dict, or None when no taxing district and no school district withholding.

The districts come from ohio.school_districts (number and dates of residency, MM-DD) or, for a full-year resident of
one district, ohio.school_district_number. Rates and tax bases: rules/2025/school_districts.json. Traditional base:
modified AGI less exemptions (line 5) times the residency factor; earned income base: wages and net earnings from
self-employment, limited to modified AGI (line 3), times the residency factor, unless the person gives the resident
amounts. $50 senior citizen credit per district at 65 or older. Withholding from W-2s whose box 20 is a school
district number.
"""
import json, os, re
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

_HERE = os.path.dirname(os.path.abspath(__file__))


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def districts_table(tax_year):
    return json.load(open(os.path.join(_HERE, "..", "rules", str(tax_year), "school_districts.json")))["districts"]


def _sdnum(x):
    s = re.sub(r"\D", "", str(x or ""))
    return s.zfill(4) if s else None


def _days(Y, start, end):
    a = date.fromisoformat(f"{Y}-{start}")
    b = date.fromisoformat(f"{Y}-{end}")
    return (b - a).days + 1


def residency(oh, Y):
    """[(sd number, 'MM-DD' start, 'MM-DD' end, days, factor, who)] for the Schedule of School District Residency."""
    year_days = (date(Y, 12, 31) - date(Y, 1, 1)).days + 1
    rows = oh.get("school_districts")
    if not rows:
        n = _sdnum(oh.get("school_district_number"))
        rows = [{"number": n, "from": "01-01", "to": "12-31"}] if n else []
    out = []
    for r in rows:
        start, end = r.get("from", "01-01"), r.get("to", "12-31")
        days = _days(Y, start, end)
        out.append({"number": _sdnum(r.get("number")), "from": start, "to": end, "days": days,
                    "factor": (D(days) / D(year_days)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
                    "who": r.get("who", "both"), "given": r})
    return out


def withholding(facts, oh):
    rows = []
    for w in facts.get("w2s") or []:
        loc = str(w.get("box20_locality") or "").strip().upper().replace("SD", "").strip()
        if re.fullmatch(r"\d{4}", loc) and w.get("box19_local_tax"):
            rows.append({"ps": "S" if w.get("person") == "spouse" else "P", "sd": loc, "ein": w.get("ein", ""), "wages": dollars(w.get("box1")),
                         "fitw": dollars(w.get("box2")), "ohid": w.get("box15_state_id", ""), "sd_wages": dollars(w.get("box18_local_wages")),
                         "sd_tax": dollars(w.get("box19_local_tax"))})
    extra = dollars(oh.get("school_district_withholding_other"))
    return rows, sum(r["sd_tax"] for r in rows) + extra


def run(facts, fed, it, Y=2025):
    oh = facts.get("ohio") or {}
    c = json.load(open(os.path.join(_HERE, "..", "rules", str(Y), "constants.json")))
    T = districts_table(Y)
    res = residency(oh, Y)
    wrows, wtot = withholding(facts, oh)
    open_items, notes = [], []
    taxing = [r for r in res if r["number"] and (T.get(r["number"]) or {}).get("rate")]
    unknown = [r["number"] for r in res if r["number"] and r["number"] != "9999" and r["number"] not in T]
    if unknown:
        open_items.append({"gap_id": "oh_sd_number", "question": f"School district number {', '.join(unknown)} isn't on Ohio's 2025 list. What is your four-digit school district number (tax.ohio.gov/Finder)?"})
    if not taxing and not wtot:
        return None
    L = it["lines"]
    S = {"1": L["3"], "2": dollars(it["magi"]) - L["3"]}
    S["3"] = max(0, S["1"] + S["2"])
    S["4"] = L["4"]
    S["5"] = max(0, S["3"] - S["4"])
    born = [facts.get(f"{p}_date_of_birth") for p in (["taxpayer", "spouse"] if facts.get("filing_status") == "mfj" else ["taxpayer"])]
    senior = any(b and date.fromisoformat(b) <= date(Y - 64, 1, 1) for b in born)   # 65 by the end of the year
    credit = c["sd_senior_credit"]["value"] if senior else 0
    wages = dollars(fed["lines"].get("1z"))
    se = sum(dollars((s.get("lines") or {}).get("6")) for s in (fed.get("forms") or {}).get("schedule_se") or [] if isinstance(s, dict))
    trad, earned = [], []
    full_year = len(res) == 1 and res[0]["days"] >= 365
    for r in taxing:
        d = T[r["number"]]; rate = D(d["rate"]); f = Decimal(1) if full_year else r["factor"]; g = r["given"]
        if d["base"] == "traditional":
            col = {"sd": r["number"], "22": dollars(g["magi_less_exemptions"]) if g.get("magi_less_exemptions") is not None else dollars(D(S["5"]) * f)}
            col["23"] = min(S["5"], col["22"])
            col["24"] = d["rate"]
            col["25"] = dollars(D(col["23"]) * rate)
            col["26"] = min(credit, col["25"])
            col["27"] = col["25"] - col["26"]
            trad.append(col)
        else:
            col = {"sd": r["number"], "29": dollars(g["wages"]) if g.get("wages") is not None else dollars(D(wages) * f),
                   "30": dollars(g["self_employment"]) if g.get("self_employment") is not None else dollars(D(se) * f)}
            col["31"] = max(0, col["29"] + col["30"])
            col["32"] = dollars(g["magi"]) if g.get("magi") is not None else dollars(D(S["3"]) * f)
            col["33"] = min(col["31"], col["32"])
            col["34"] = d["rate"]
            col["35"] = dollars(D(col["33"]) * rate)
            col["36"] = min(credit, col["35"])
            col["37"] = col["35"] - col["36"]
            earned.append(col)
        if not full_year:
            notes.append(f"School district {r['number']}: income prorated by the residency factor {r['factor']} ({r['days']} days), as the SD 100 instructions allow when the resident amounts can't be identified.")
    if any(r["who"] != "both" for r in res) and facts.get("filing_status") == "mfj":
        notes.append("You and your spouse lived in different school districts for part of the year: check the resident portions against tax.ohio.gov/schooldistrict, which Taxman doesn't model separately.")
    S["28"] = sum(x["27"] for x in trad)
    S["38"] = sum(x["37"] for x in earned)
    S["6"], S["7"] = S["28"], S["38"]
    S["8"] = S["6"] + S["7"]
    S["9"] = 0
    S["10"] = S["8"] + S["9"]
    S["11"] = wtot
    S["12"] = dollars(oh.get("school_district_estimated_payments"))
    S["13"] = S["11"] + S["12"]
    S["14"] = 0
    S["15"] = S["13"] - S["14"]
    S["16"] = max(0, S["10"] - S["15"])
    S["17"] = 0
    S["18"] = S["16"] + S["17"]
    S["19"] = max(0, S["15"] - S["10"])
    S["20"] = min(dollars(oh.get("sd_apply_to_next_year")), S["19"])
    S["21"] = S["19"] - S["20"]
    if wtot and not taxing:
        notes.append("Your school district has no income tax, but school district tax was withheld: the SD 100 claims it back.")
    if credit:
        notes.append(f"Senior citizen credit: ${credit} per school district (65 or older).")
    return {"lines": S, "residency": res, "traditional": trad, "earned": earned, "withholding": wrows,
            "open_items": open_items, "notes": notes,
            "summary": {"tax": S["10"], "withholding": S["11"], "refund": S["21"], "amount_owed": S["18"]}}
