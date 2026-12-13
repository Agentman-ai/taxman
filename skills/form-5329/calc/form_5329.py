"""Form 5329 (2025), one per person: Part I additional tax on early distributions,
Part III excess traditional IRA contributions, Part IV excess Roth IRA contributions, Part VII excess HSA contributions.
All to Schedule 2 line 8. Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def roth_limit(magi, status, lived_with_spouse, base_limit, other_ira_contributions, c):
    """Pub 590-A Worksheet 2-2. base_limit = smaller of $7,000/$8,000 and taxable compensation."""
    r = c["roth_phaseout"]["value"]
    key = status if status in ("mfj", "qss") else ("mfs_lived_with_spouse" if status == "mfs" and lived_with_spouse is not False else "other")
    lo, hi = r[key]
    room = max(0, base_limit - other_ira_contributions)
    if magi <= lo:
        return room
    if magi >= hi:
        return 0
    l5 = min(Decimal(1), (Decimal(magi - lo) / Decimal(hi - lo)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))
    l8 = base_limit - Decimal(base_limit) * l5
    l8 = int((l8 / 10).to_integral_value(rounding=ROUND_CEILING)) * 10
    l8 = max(l8, c["roth_rounding"]["value"]["minimum"])
    return min(l8, room)

def run(facts, tax_year):
    """facts (one person): person,
    early: [{amount (taxable amount included in income), simple_first_two_years (bool),
             exception_code, exception_amount (None = the whole amount), is_ira (bool)}] -- one row per Form 1099-R with code 1, S or J,
             with the taxable amount already reduced by rollovers and nontaxable basis,
    traditional: {excess_2025 (from ira-deduction), prior_excess (2024 Form 5329 line 16), unused_limit (line 10),
                  distributions_included_in_income (line 11), prior_excess_withdrawn (line 12), value_dec31},
    roth: {contributions, base_limit (smaller of $7,000/$8,000 and compensation), other_ira_contributions,
           magi (Pub 590-A Worksheet 2-1), prior_excess (2024 Form 5329 line 24), distributions (line 20), value_dec31},
    hsa: {prior_excess (2024 Form 5329 line 48), shortfall (Form 8889 line 12 - line 2 when contributions were under the limit),
          taxable_distributions (Form 8889 line 16), excess_2025 (Form 8889 line 2 - line 13), value_dec31},
    filing_status, lived_with_spouse, other_parts {name: amount} (anything else on Form 5329)."""
    c = load_rules(tax_year)
    who = facts.get("person", "taxpayer")
    oos, gaps = [], []
    for name, amt in (facts.get("other_parts") or {}).items():
        if dollars(amt):
            oos.append({"item": f"{who}_5329_{name}", "why": f"Form 5329 {name} is not built yet (only Parts I, III, IV and VII)."})
    L, must_file = {}, False
    early = facts.get("early") or []
    if early:
        L["1"] = sum(dollars(e.get("amount")) for e in early)
        ex, simple_base = 0, 0
        for e in early:
            amt, code = dollars(e.get("amount")), e.get("exception_code")
            x = (amt if e.get("exception_amount") is None else min(amt, dollars(e.get("exception_amount")))) if code else 0
            if code:
                if code not in c["exception_codes"]["value"]:
                    gaps.append({"gap_id": f"{who}_exception_code", "question": f"Exception number '{code}' isn't on the Form 5329 list (01-23, 99). Which exception applies?"}); x = 0
                elif e.get("is_ira", True) and code in c["plans_only_codes"]["value"]:
                    gaps.append({"gap_id": f"{who}_exception_{code}", "question": f"Exception {code} ({c['exception_codes']['value'][code]}) doesn't apply to IRA distributions. Is there another exception?"}); x = 0
                elif not e.get("is_ira", True) and code in c["ira_only_codes"]["value"]:
                    gaps.append({"gap_id": f"{who}_exception_{code}", "question": f"Exception {code} ({c['exception_codes']['value'][code]}) applies only to IRA distributions. Is there another exception?"}); x = 0
                else:
                    must_file = True
            ex += x
            if not e.get("code_1_only", True):
                must_file = True   # the no-form shortcut is only for code 1 on every 1099-R
            if e.get("simple_first_two_years"):
                simple_base += amt - x
        L["2"] = ex
        L["3"] = L["1"] - L["2"]
        L["4"] = dollars((Decimal(L["3"] - simple_base) * Decimal(c["early_rate"]["value"])) + Decimal(simple_base) * Decimal(c["simple_two_year_rate"]["value"]))
        if simple_base:
            must_file = True
    t = facts.get("traditional") or {}
    if dollars(t.get("excess_2025")) or dollars(t.get("prior_excess")):
        must_file = True
        L["9"] = dollars(t.get("prior_excess"))
        L["10"] = dollars(t.get("unused_limit")) if L["9"] else 0
        L["11"] = dollars(t.get("distributions_included_in_income")) if L["9"] else 0
        L["12"] = dollars(t.get("prior_excess_withdrawn")) if L["9"] else 0
        L["13"] = L["10"] + L["11"] + L["12"]
        L["14"] = max(0, L["9"] - L["13"])
        L["15"] = dollars(t.get("excess_2025"))
        L["16"] = L["14"] + L["15"]
        if L["16"] and t.get("value_dec31") is None:
            gaps.append({"gap_id": f"{who}_trad_value", "question": f"What was the total value of your traditional IRAs on December 31, {tax_year} (including {tax_year} contributions made in {tax_year + 1})?"})
        L["17"] = dollars(Decimal(min(L["16"], dollars(t.get("value_dec31")))) * Decimal(c["excess_rate"]["value"]))
    r = facts.get("roth") or {}
    if dollars(r.get("contributions")) or dollars(r.get("prior_excess")):
        if r.get("magi") is None or r.get("base_limit") is None:
            gaps.append({"gap_id": f"{who}_roth_limit", "question": "Roth limit needs modified AGI and compensation."}); lim = None
        else:
            lim = roth_limit(dollars(r["magi"]), facts.get("filing_status"), facts.get("lived_with_spouse"), dollars(r["base_limit"]),
                             dollars(r.get("other_ira_contributions")), c)
        contrib = dollars(r.get("contributions"))
        excess = max(0, contrib - lim) if lim is not None else 0
        if excess or dollars(r.get("prior_excess")):
            must_file = True
            L["18"] = dollars(r.get("prior_excess"))
            L["19"] = max(0, lim - contrib) if (L["18"] and lim is not None) else 0
            L["20"] = dollars(r.get("distributions")) if L["18"] else 0
            L["21"] = L["19"] + L["20"]
            L["22"] = max(0, L["18"] - L["21"])
            L["23"] = excess
            L["24"] = L["22"] + L["23"]
            if L["24"] and r.get("value_dec31") is None:
                gaps.append({"gap_id": f"{who}_roth_value", "question": f"What was the total value of your Roth IRAs on December 31, {tax_year} (including {tax_year} contributions made in {tax_year + 1})?"})
            L["25"] = dollars(Decimal(min(L["24"], dollars(r.get("value_dec31")))) * Decimal(c["excess_rate"]["value"]))
        L["roth_limit"] = lim
    hs = facts.get("hsa") or {}
    if dollars(hs.get("excess_2025")) or dollars(hs.get("prior_excess")):
        must_file = True
        L["42"] = dollars(hs.get("prior_excess"))
        L["43"] = dollars(hs.get("shortfall")) if L["42"] else 0
        L["44"] = dollars(hs.get("taxable_distributions")) if L["42"] else 0
        L["45"] = L["43"] + L["44"]
        L["46"] = max(0, L["42"] - L["45"])
        L["47"] = dollars(hs.get("excess_2025"))
        L["48"] = L["46"] + L["47"]
        if L["48"] and hs.get("value_dec31") is None:
            gaps.append({"gap_id": f"{who}_hsa_value", "question": f"What was the total value of your HSAs on December 31, {tax_year} (including {tax_year} contributions made in {tax_year + 1})? Or withdraw the excess and its earnings by the due date to avoid the 6% tax."})
        L["49"] = dollars(Decimal(min(L["48"], dollars(hs.get("value_dec31")))) * Decimal(c["excess_rate"]["value"]))
    tax = L.get("4", 0) + L.get("17", 0) + L.get("25", 0) + L.get("49", 0)
    return {"skill": "form-5329", "tax_year": tax_year, "rules_status": c["status"], "person": who,
            "required": must_file, "lines": L, "tax": tax,
            "schedule_2_line_8_no_form": bool(tax and not must_file),
            "gives_lines": {"schedule_2.additional_tax_on_iras": tax},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
