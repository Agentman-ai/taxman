"""Form 7206 (self-employed health insurance deduction). One run per business under which
the plan is established. Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def ltc_limit(age, c):
    for max_age, limit in c["long_term_care_limit_by_age"]["rows"]:
        if age <= max_age:
            return limit

def run(facts, tax_year):
    """facts: premiums (health/dental/vision for you, spouse, dependents, child under 27; only months
    with no employer-subsidized plan available), months_employer_plan_available (int, 0 if none),
    long_term_care: [{"age": int, "paid": amount}], net_profit (this business, Schedule C line 31),
    all_net_profits (all profitable Schedule C/F/K-1 box 14A), deductible_se_tax (Schedule 1 line 15),
    retirement_contributions (Schedule 1 line 16 for this business),
    schedule_se_line_4b (Schedule SE Part I line 4b, when an optional method was used), other_se_businesses (bool: the
    person has net earnings from self-employment from another business besides this one),
    flags: s_corporation, form_2555, marketplace_premium_tax_credit."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    g = lambda k: dollars(facts.get(k))
    for flag, why in (("s_corporation", "More-than-2% S corporation shareholder coverage is not built yet."),
                      ("form_2555", "The foreign earned income exclusion interaction is not built yet."),
                      ("marketplace_premium_tax_credit", "Marketplace coverage with the premium tax credit needs the joint calculation in Pub. 974, which is not built yet.")):
        if facts.get(flag):
            oos.append({"item": flag, "why": why})
    if facts.get("months_employer_plan_available") is None:
        gaps.append({"gap_id": "employer_plan", "question": "In any month of the year, could you (or your spouse) have joined a health plan paid for in part by an employer, even if you didn't join? Which months?", "why": "Premiums for those months can't be deducted here."})
    L = {}
    L["1"] = g("premiums")
    L["2"] = sum(min(dollars(p["paid"]), ltc_limit(p["age"], c)) for p in facts.get("long_term_care", []))
    L["3"] = L["1"] + L["2"]
    opt = g("schedule_se_line_4b")
    if opt:
        # 2025 Form 7206, footnote to lines 4 and 5: with either optional method, enter Schedule SE Part I line 4b instead
        # of net profit. Line 4b covers all of the person's self-employment, so with more than one business the split isn't built.
        if facts.get("other_se_businesses"):
            oos.append({"item": "7206_optional_method_split", "why": "An optional method with more than one self-employment business: splitting Schedule SE line 4b between businesses for Form 7206 lines 4 and 5 isn't built."})
        L["4"] = opt
        L["optional_method"] = True
    else:
        L["4"] = g("net_profit")
    if L["4"] <= 0:
        return _out(c, tax_year, L, 0, oos, gaps)
    L["5"] = L["4"] if opt else max(g("all_net_profits"), L["4"])
    ratio = (Decimal(L["4"]) / Decimal(L["5"])).quantize(Decimal(1).scaleb(-c["ratio_places"]["value"]), rounding=ROUND_HALF_UP)
    L["6"] = str(ratio)
    L["7"] = dollars(Decimal(g("deductible_se_tax")) * ratio)
    L["8"] = L["4"] - L["7"]
    L["9"] = g("retirement_contributions")
    L["10"] = L["8"] - L["9"]
    L["12"] = 0
    L["13"] = L["10"] - L["12"]
    L["14"] = max(0, min(L["3"], L["13"]))
    return _out(c, tax_year, L, L["14"], oos, gaps)

def _out(c, tax_year, L, ded, oos, gaps):
    return {"skill": "form-7206", "tax_year": tax_year, "rules_status": c["status"], "lines": L,
            "gives_lines": {"schedule_1.self_employed_health_insurance": ded},
            "notes": ["Premiums deducted here can't also be counted as medical expenses on Schedule A."],
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
