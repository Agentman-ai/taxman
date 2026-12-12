"""Form 8938 (Statement of Specified Foreign Financial Assets) for a specified individual: whether it's required,
Parts I-VI. Rules per year in rules/{year}/constants.json; exchange rates in rules/{year}/treasury_rates.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
INCOME = ("interest", "dividends", "royalties", "other_income", "gains", "deductions", "credits")
ROW = dict(zip(INCOME, "abcdefg"))


def load_rules(tax_year, name="constants.json"):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), name)
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def rate_for(acct, rates):
    """(units per U.S. dollar, Treasury currency name, source or None) or (None, ...) when no rate is known.
    The account statement's own rate may be used (Instructions for Form 8938, Foreign Currency Conversion)."""
    cur = str(acct.get("currency") or "USD").strip()
    if cur.upper() in ("USD", "US DOLLAR", "U.S. DOLLAR"):
        return Decimal(1), "USD", None
    name = rates["iso_codes"]["value"].get(cur.upper(), cur)
    if acct.get("exchange_rate"):
        return Decimal(str(acct["exchange_rate"])), name, acct.get("exchange_rate_source") or "Financial account statement"
    r = rates["units_per_usd"].get(name)
    return (Decimal(r), name, None) if r else (None, name, None)


def to_usd(amount, rate):
    return dollars(Decimal(str(amount or 0)) / rate)


def convert(acct, rates):
    """The account in U.S. dollars, or a question when the value or the rate is missing."""
    rate, name, source = rate_for(acct, rates)
    label = acct.get("institution") or acct.get("description") or "a foreign account"
    if acct.get("max_value") is None:
        return None, f"What was the highest value of {label} during the year (in its own currency)?"
    if rate is None:
        return None, (f"What exchange rate converts {name} for {label}? The Treasury table has no rate for it; "
                      "use another publicly available rate for buying U.S. dollars on the last day of the year and name its source.")
    mx = max(0, to_usd(acct.get("max_value"), rate))
    ye = 0 if acct.get("closed") else max(0, to_usd(acct.get("year_end_value", acct.get("max_value")), rate))
    return {"max_usd": mx, "year_end_usd": ye, "currency": name, "rate": str(rate) if name != "USD" else None,
            "rate_source": source}, None


def run(facts, tax_year):
    """facts:
      filing_status, lives_abroad (bool: tax home abroad and the presence abroad test met),
      spouse_specified_individual (bool, default true: the spouse is a U.S. citizen or resident),
      highest_total_on_any_day (optional: the combined value of all the assets on the single day it was highest, in dollars),
      foreign_accounts: [{kind: deposit|custodial|other, owner: taxpayer|spouse|joint (with spouse)|joint_other,
        institution, account_number, country, address, city, giin, description (other assets), currency (ISO code or the
        Treasury name; USD if blank), max_value and year_end_value (in that currency), exchange_rate and exchange_rate_source
        (optional: the statement's rate), opened, closed (bool), date_acquired, date_disposed (other assets), us_payer (bool:
        maintained by a U.S. financial institution, including a foreign branch of one, so not reported), in_us (bool: the account
        is located in the U.S.), signature_only (bool: no financial interest),
        excepted_on (3520, 3520-A, 5471, 8621 or 8865), interest_in_trust_or_estate (bool),
        foreign_entity {name, type, address, city} or issuer {name, role, type, us_person, address, city},
        income {interest, dividends, royalties, other_income, gains, deductions, credits} in dollars as reported}]."""
    c, rates = load_rules(tax_year), load_rules(tax_year, "treasury_rates.json")
    st = facts.get("filing_status", "single")
    oos, gaps, notes = [], [], []
    if facts.get("dual_status") or facts.get("nonresident"):
        oos.append({"item": "form_8938_nonresident", "why": "Form 8938 for a nonresident or dual-status filer isn't built."})
    held = []
    for i, a in enumerate(facts.get("foreign_accounts") or []):
        if a.get("signature_only") or a.get("us_payer") or a.get("in_us"):
            continue   # no interest in it, or an account a U.S. financial institution maintains: not a specified foreign financial asset
        if st == "mfs" and a.get("owner") == "spouse":
            continue
        if a.get("interest_in_trust_or_estate"):
            oos.append({"item": f"form_8938_trust_{i}", "why": "An interest in a foreign trust or estate has its own valuation rules on Form 8938, which aren't built."})
            continue
        v, q = convert(a, rates)
        if q:
            gaps.append({"gap_id": f"foreign_account_{i}_value", "question": q}); continue
        share = Decimal("0.5") if (st == "mfs" and a.get("owner") == "joint" and facts.get("spouse_specified_individual", True)) else Decimal(1)
        held.append({**a, **v, "kind": a.get("kind", "deposit"), "count_max": dollars(v["max_usd"] * share), "count_ye": dollars(v["year_end_usd"] * share)})

    key = st if st in ("mfj", "mfs") else "single"
    ye_limit, any_limit = c["thresholds"]["value"]["abroad" if facts.get("lives_abroad") else "in_us"][key]
    ye_total = sum(h["count_ye"] for h in held)
    sum_max = sum(h["count_max"] for h in held)
    any_total = sum_max
    if facts.get("highest_total_on_any_day") is not None:
        any_total = min(sum_max, dollars(facts["highest_total_on_any_day"]))
    required = bool(held) and (ye_total > ye_limit or any_total > any_limit)
    if required and ye_total <= ye_limit and facts.get("highest_total_on_any_day") is None:
        gaps.append({"gap_id": "form_8938_any_day", "note": (
            f"Form 8938 is required because the assets' highest values add up to more than ${any_limit:,}. That treats every "
            f"asset as peaking on the same day. If the combined value on the single highest day was ${any_limit:,} or less, "
            "it isn't required: tell me that day's total (highest_total_on_any_day).")})
    threshold = {"year_end": ye_limit, "any_time": any_limit, "lives_abroad": bool(facts.get("lives_abroad")),
                 "year_end_total": ye_total, "any_time_total": any_total}
    out = {"skill": "form-8938", "tax_year": tax_year, "rules_status": c["status"], "required": required,
           "threshold": threshold, "out_of_scope": oos, "open_items": gaps, "notes": notes,
           "lines": {}, "part_v": [], "part_vi": [], "additional_statements": 0}
    if not required:
        return out

    report = [h for h in held if not h.get("excepted_on")]
    dep = [h for h in report if h["kind"] == "deposit"]
    cus = [h for h in report if h["kind"] == "custodial"]
    oth = [h for h in report if h["kind"] not in ("deposit", "custodial")]
    L = {"5": len(dep), "6": sum(h["max_usd"] for h in dep), "7": len(cus), "8": sum(h["max_usd"] for h in cus),
         "9": any(h.get("closed") for h in dep + cus),
         "10": len(oth), "11": sum(h["max_usd"] for h in oth),
         "12": any(h.get("opened") or h.get("closed") or h.get("date_acquired") or h.get("date_disposed") for h in oth)}
    where = c["part_iii_where_reported"]["value"]
    part_iii = {}
    for row, group in (("13", dep + cus), ("14", oth)):
        for item in INCOME:
            amt = sum(dollars((h.get("income") or {}).get(item)) for h in group)
            if amt:
                part_iii[row + ROW[item]] = {"amount": amt, "form_line": where[item][0], "schedule_line": where[item][1]}
    for form, ln in c["excepted_forms"]["value"].items():
        n = sum(1 for h in held if str(h.get("excepted_on")) == form)
        if n:
            L[ln] = n

    def no_tax_item(h):
        return not any(dollars((h.get("income") or {}).get(k)) for k in INCOME)

    for h in dep + cus:
        out["part_v"].append({"20": h["kind"], "21": h.get("account_number"), "22a": bool(h.get("opened")), "22b": bool(h.get("closed")),
                              "22c": h.get("owner") == "joint", "22d": no_tax_item(h), "23": h["max_usd"],
                              "24": h["currency"] != "USD", "25a": h["currency"] if h["currency"] != "USD" else None,
                              "25b": h["rate"], "25c": h["rate_source"], "26a": h.get("institution"), "26b": h.get("giin"),
                              "27": h.get("address"), "28": ", ".join(x for x in (h.get("city"), h.get("country")) if x) or None})
    bands = c["line_32_bands"]["value"]
    for h in oth:
        band = next((box for top, box in bands if h["max_usd"] <= top), "32e")
        ent, iss = h.get("foreign_entity") or {}, h.get("issuer") or {}
        out["part_vi"].append({"29": h.get("description") or h.get("institution"), "30": h.get("account_number"),
                               "31a": h.get("date_acquired"), "31b": h.get("date_disposed"), "31c": h.get("owner") == "joint",
                               "31d": no_tax_item(h), "32": band, "32e": h["max_usd"] if band == "32e" else None,
                               "33": h["currency"] != "USD", "34a": h["currency"] if h["currency"] != "USD" else None,
                               "34b": h["rate"], "34c": h["rate_source"],
                               "35a": ent.get("name"), "35b": ent.get("giin"), "35c": ent.get("type"), "35d": ent.get("address"), "35e": ent.get("city"),
                               "36a": iss.get("name") or (None if ent else h.get("institution")), "36a_role": iss.get("role", "issuer") if (iss or not ent) else None,
                               "36b": iss.get("type"), "36c": iss.get("us_person"), "36d": iss.get("address"), "36e": iss.get("city")})
    out["additional_statements"] = max(0, max(len(out["part_v"]), len(out["part_vi"])) - 1)
    out["lines"], out["part_iii"] = L, part_iii
    if rates["status"] != "final":
        notes.append(f"Values use the Treasury exchange rates of {rates['record_date']}; the year-end rates aren't published yet.")
    return out
