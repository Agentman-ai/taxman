"""Form 8911 (Rev. December 2025): alternative fuel vehicle refueling property credit, such as a home EV charger.
Schedule A per property; Part II personal-use credit, limited by tax, to Schedule 3 line 6j. Rules per year in rules/{year}/."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

def D(x):
    return Decimal(str(x or 0))

def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def schedule_a(p, tax_year, c, oos, gaps):
    """One Schedule A (Form 8911). p: description, placed_in_service (YYYY-MM-DD), eligible_census_tract (bool, Appendix B),
    geoid, cost, business_use_pct (0-100), section_179, pwa_met (bool), main_home (bool), original_use (bool, default True)."""
    name = p.get("description") or "property"
    S = {"2a": name, "5": p.get("placed_in_service"), "6a": p.get("eligible_census_tract"), "6b": p.get("geoid")}
    pis = str(p.get("placed_in_service") or "")
    if not pis:
        gaps.append({"gap_id": f"f8911_{name}_date", "question": f"{name}: when was it installed and working (placed in service)?"})
        return S, 0, 0
    if int(pis[:4]) != tax_year or pis > c["last_placed_in_service"]["value"]:
        S["not_allowed"] = f"Placed in service {pis}: only property placed in service in {tax_year} (and no later than June 30, 2026) qualifies this year."
        return S, 0, 0
    if p.get("original_use") is False:
        S["not_allowed"] = "Original use must begin with you (used property doesn't qualify)."
        return S, 0, 0
    if p.get("eligible_census_tract") is None:
        gaps.append({"gap_id": f"f8911_{name}_tract", "question": f"{name}: is its address in an eligible census tract? Find the 11-digit census tract GEOID for the address (Census Bureau's census tract identifier) and check it against Appendix B of the Form 8911 instructions."})
        return S, 0, 0
    if not p.get("eligible_census_tract"):
        S["not_allowed"] = "Not in an eligible census tract (Appendix B), so no credit for this property."
        return S, 0, 0
    S["8"] = dollars(p.get("cost"))
    bus = D(p.get("business_use_pct", 0)) / 100
    if bus:
        S["9"] = f"{bus * 100:.2f}%"
        S["10"] = dollars(D(S["8"]) * bus)
        S["11"] = dollars(p.get("section_179"))
        S["12"] = max(0, S["10"] - S["11"])
        S["13"] = bool(p.get("pwa_met"))
        S["14"] = dollars(D(S["12"]) * D(c["business_rate_pwa" if S["13"] else "business_rate_base"]["value"]))
        S["15"] = c["business_max_per_item"]["value"]
        S["16"] = min(S["14"], S["15"])
        if S["13"]:
            oos.append({"item": f"f8911_{name}_7220", "why": f"{name}: the 30% business rate needs Form 7220 (prevailing wage and apprenticeship); not built."})
    business = S.get("16", 0)
    personal = 0
    if bus < 1:
        S["17"] = bool(p.get("main_home"))
        if p.get("main_home") is None:
            gaps.append({"gap_id": f"f8911_{name}_home", "question": f"{name}: is it installed at your main home? Personal-use property only qualifies there."})
        elif S["17"]:
            S["18"] = S["8"] - S.get("10", 0)
            S["19"] = dollars(D(S["18"]) * D(c["personal_rate"]["value"]))
            S["20"] = c["personal_max_per_item"]["value"]
            S["21"] = min(S["19"], S["20"])
            personal = S["21"]
    return S, business, personal

def run(facts, tax_year):
    """facts: properties [see schedule_a], k1_credit (K-1 1065 box 15 / 1120-S box 13 code AO), form_1040_line_16, schedule_2_line_1z,
    foreign_tax_credit (Schedule 3 line 1), other_credits (line 6b: Form 1040 line 19 + Schedule 3 lines 2-5 and line 7 other than
    6a, 6b, 6k and this credit), tentative_minimum_tax (Form 6251 line 9)."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    scheds, bus, pers = [], 0, 0
    for p in facts.get("properties") or []:
        S, b, q = schedule_a(p, tax_year, c, oos, gaps)
        scheds.append(S); bus += b; pers += q
    L = {"A": sum(1 for S in scheds if S.get("16") or S.get("21")), "1": bus, "2": dollars(facts.get("k1_credit"))}
    L["3"] = L["1"] + L["2"]
    L["4"] = pers
    if L["4"]:
        L["5"] = dollars(facts.get("form_1040_line_16")) + dollars(facts.get("schedule_2_line_1z"))
        L["6a"] = dollars(facts.get("foreign_tax_credit"))
        L["6b"] = dollars(facts.get("other_credits"))
        L["6c"] = L["6a"] + L["6b"]
        L["7"] = max(0, L["5"] - L["6c"])
        L["8"] = dollars(facts.get("tentative_minimum_tax"))
        L["9"] = max(0, L["7"] - L["8"])
        L["10"] = min(L["4"], L["9"])
        if L["10"] < L["4"]:
            notes.append({"item": "f8911_lost", "note": f"{L['4'] - L['10']} of the personal-use credit is more than your tax and is lost; it can't be carried to another year."})
    else:
        L["10"] = 0
    if L["10"]:
        notes.append({"item": "f8911_basis", "note": "Reduce the charger's basis by the credit (Schedule A lines 16 and 21)."})
    return {"skill": "form-8911", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["3"] or L["4"]), "lines": L,
            "schedule_a": scheds, "gives_lines": {"schedule_3.alternative_fuel_refueling_credit": L["10"], "form_3800.line_1s": L["3"]},
            "out_of_scope": oos, "open_items": gaps + notes, "ready": not oos and not gaps}
