"""Schedule SE (self-employment tax). One run per person (each spouse files their own).
Every line is rounded to whole dollars as the form allows."""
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

def mul(a, rate):
    return dollars(Decimal(a) * Decimal(rate))

def run(facts, tax_year):
    """facts: filing_status, person, nonfarm_profit (Schedule C line 31 total, plus K-1 box 14 code A),
    farm_profit (Schedule F line 34, to line 1a), crp_payments_excluded (CRP payments on Schedule F line 4b when you also get social
    security, to line 1b), church_employee_income, social_security_wages (W-2 boxes 3 + 7), railroad_tier1,
    unreported_tips_4137 (Form 4137 line 10, to line 8b), wages_8919 (Form 8919 line 10, to line 8c),
    medicare_wages (W-2 box 5, for the Additional Medicare Tax check),
    flags: form_4361_exempt.
    optional_method {farm: bool, nonfarm: bool, gross_farm_income (Schedule F line 9 + K-1 box 14 code B),
    gross_nonfarm_income (Schedule C line 7 + K-1 box 14 code C), regularly_self_employed (net earnings of $400 or more in 2 of
    the 3 prior years), nonfarm_prior_years_used (times the nonfarm method was used before 2025)} elects Part II."""
    c = load_rules(tax_year)
    oos = []
    g = lambda k: dollars(facts.get(k))
    if facts.get("form_4361_exempt"):
        oos.append({"item": "form_4361_exempt", "why": "Ministers and religious workers with an approved exemption are not built yet."})
    notes = []
    L = {}
    farm_opt, nonfarm_opt, P = _optional(facts, c, notes)
    L["1a"], L["1b"] = (0, 0) if farm_opt else (g("farm_profit"), g("crp_payments_excluded"))   # skipped with the farm optional method
    L["2"] = 0 if nonfarm_opt else g("nonfarm_profit")                                            # skipped with the nonfarm optional method
    L["3"] = L["1a"] - L["1b"] + L["2"]
    L["4a"] = mul(L["3"], c["net_earnings_factor"]["value"]) if L["3"] > 0 else L["3"]
    L.update(P)
    L["4b"] = P.get("15", 0) + P.get("17", 0)
    L["4c"] = L["4a"] + L["4b"]
    L["5a"] = g("church_employee_income")
    L["5b"] = mul(L["5a"], c["net_earnings_factor"]["value"])
    if L["5b"] < c["church_employee_floor"]["value"]:
        L["5b"] = 0
    exact_4c = (Decimal(L["3"]) * Decimal(c["net_earnings_factor"]["value"]) if L["3"] > 0 else Decimal(L["3"])) + L["4b"]
    if exact_4c < c["minimum_net_earnings"]["value"]:                       # compare before rounding
        if not L["5a"]:
            return _out(c, facts, tax_year, L, 0, 0, oos, required=False, notes=notes)
        L["4c"] = 0
    L["6"] = L["4c"] + L["5b"]
    L["7"] = c["social_security_wage_base"]["value"]
    L["8a"] = g("social_security_wages") + g("railroad_tier1")
    L["8b"], L["8c"] = g("unreported_tips_4137"), g("wages_8919")
    L["8d"] = L["8a"] + L["8b"] + L["8c"]
    if L["8a"] >= L["7"]:
        L["9"] = L["10"] = 0
    else:
        L["9"] = max(0, L["7"] - L["8d"])
        L["10"] = mul(min(L["6"], L["9"]), c["social_security_rate"]["value"]) if L["9"] else 0
    L["11"] = mul(L["6"], c["medicare_rate"]["value"])
    L["12"] = L["10"] + L["11"]
    L["13"] = mul(L["12"], c["deductible_share"]["value"])
    return _out(c, facts, tax_year, L, L["12"], L["13"], oos, required=True, notes=notes)

def _optional(facts, c, notes):
    """Part II (2025 Schedule SE lines 14-17). Returns (farm method used, nonfarm method used, lines). An election that fails a
    test is dropped with a note and the regular method is used."""
    om = facts.get("optional_method") or {}
    if not (om.get("farm") or om.get("nonfarm")):
        return False, False, {}
    o = c["optional_methods"]
    third2 = lambda x: dollars(Decimal(max(0, dollars(x))) * 2 / 3)
    P = {"14": o["max_income"]}
    farm = False
    if om.get("farm"):
        gross = dollars(om.get("gross_farm_income"))
        net = dollars(facts.get("farm_profit")) - dollars(facts.get("crp_payments_excluded"))   # footnote 2: less what line 1b would be
        if gross <= o["farm_gross_income_max"] or net < o["net_profit_under"]:
            farm = True
            P["15"] = min(third2(gross), o["max_income"])
        else:
            notes.append(f"Farm optional method not allowed: gross farm income {gross} is over ${o['farm_gross_income_max']:,} and net farm profits {net} aren't under ${o['net_profit_under']:,}.")
    nonfarm = False
    if om.get("nonfarm"):
        gross = dollars(om.get("gross_nonfarm_income"))
        net = dollars(facts.get("nonfarm_profit"))
        why = []
        if not (net < o["net_profit_under"] and Decimal(net) < Decimal(gross) * Decimal(o["nonfarm_profit_ratio"])):
            why.append(f"net nonfarm profits {net} must be under ${o['net_profit_under']:,} and under 72.189% of gross nonfarm income {gross}")
        if not om.get("regularly_self_employed"):
            why.append("you must have had net earnings of $400 or more in 2 of the 3 prior years")
        if int(om.get("nonfarm_prior_years_used") or 0) >= o["nonfarm_max_years"]:
            why.append("the method can be used no more than five times")
        if not why:
            P["16"] = P["14"] - P.get("15", 0)
            l17 = min(third2(gross), P["16"])
            actual = Decimal(net) * Decimal(c["net_earnings_factor"]["value"]) if net > 0 else Decimal(net)
            if Decimal(l17) < actual:   # can't report less than actual net earnings from nonfarm self-employment
                why.append("with the farm optional method, line 17 would be less than your actual net earnings from nonfarm self-employment")
                del P["16"]
            else:
                nonfarm = True
                P["17"] = l17
        if why:
            notes.append("Nonfarm optional method not allowed: " + "; ".join(why) + ".")
    return farm, nonfarm, P

def _out(c, facts, tax_year, L, se_tax, half, oos, required, notes=()):
    status = facts.get("filing_status", "single")
    # Additional Medicare Tax on line 6 is figured by form-8959 (Part II), which takes schedule_se.net_earnings.
    return {"skill": "schedule-se", "tax_year": tax_year, "rules_status": c["status"], "required": required, "person": facts.get("person", "taxpayer"),
            "lines": L, "gives_lines": {"schedule_2.self_employment_tax": se_tax, "schedule_1.deductible_se_tax": half,
                                        "schedule_se.net_earnings": L.get("6", 0),
                                        # EIC Worksheet B line 1e (and Schedule 8812, Form 2441, Form 7206 line 2): line 3 + line 4b - line 13
                                        "earned_income.self_employment": L.get("3", 0) + L.get("4b", 0) - half,
                                        "optional_method_used": bool(L.get("4b"))},
            "notes": list(notes), "out_of_scope": oos, "open_items": [{"item": "se_optional_method", "note": n} for n in notes], "ready": not oos}
