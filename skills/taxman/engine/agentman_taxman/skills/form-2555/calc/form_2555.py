"""Form 2555 (2025): foreign earned income exclusion, housing exclusion and housing deduction. One form per person.
Gives Schedule 1 line 8d (line 45, entered as a negative), Schedule 1 line 24j (line 50) and the amounts the Foreign Earned
Income Tax Worksheets need (Form 1040 line 16 and Form 6251 line 7). Standard library only."""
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


def three(x):
    return D(x).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def days_in_year(start, end, tax_year):
    """Days of a qualifying period (start..end, inclusive, ISO dates; end None = continues) that fall in the tax year (line 31)."""
    from datetime import date
    a = max(date.fromisoformat(start), date(tax_year, 1, 1))
    b = min(date.fromisoformat(end) if end else date(tax_year, 12, 31), date(tax_year, 12, 31))
    return max(0, (b - a).days + 1)


def qualifies(p, c):
    """Who Qualifies (2025 Instructions for Form 2555): a foreign tax home, plus the bona fide residence test (a whole tax year)
    or the physical presence test (330 full days in 12 months in a row). U.S. Government employees' pay doesn't qualify."""
    why = []
    if p.get("us_government_employee"):
        why.append("pay as a U.S. Government employee doesn't qualify")
    if p.get("tax_home_foreign") is False:
        why.append("the tax home isn't in a foreign country (for example, the abode is in the United States)")
    test = p.get("test")
    if test == "bona_fide_residence":
        if p.get("bona_fide_full_tax_year") is False:
            why.append("bona fide residence must cover an uninterrupted period that includes an entire tax year")
    elif test == "physical_presence":
        days = p.get("full_days_in_12_months")
        if days is not None and int(days) < c["physical_presence_days"]["value"] and not p.get("time_waiver"):
            why.append(f"{days} full days abroad in the 12-month period (330 needed)")
    else:
        why.append("neither the bona fide residence test nor the physical presence test is given")
    return not why, why


def business_earned_income(b, c):
    """Line 20 (2025 Instructions): with both personal services and capital as material income-producing factors, the earned
    part is a reasonable amount, at most 30% of the net profit after the employer-equivalent half of SE tax."""
    net = dollars(b.get("net_profit"))
    if not b.get("capital_is_material"):
        return net
    cap = max(0, dollars(D(net - dollars(b.get("deductible_se_tax"))) * D(c["capital_business_share"]["value"])))
    return min(cap, dollars(b["reasonable_compensation"])) if b.get("reasonable_compensation") is not None else cap


def run(facts, tax_year):
    """facts: person, test ('bona_fide_residence' or 'physical_presence'), tax_home_foreign, bona_fide_full_tax_year,
    full_days_in_12_months, us_government_employee, qualifying_days (days of the qualifying period in 2025; lines 31 and 38),
    wages (line 19), business {net_profit, capital_is_material, deductible_se_tax, reasonable_compensation} (line 20a),
    partnership_income (20b), noncash_income (21), allowances (22g), other_foreign_earned_income (23), section_119_meals_lodging (25),
    housing_expenses (28), housing_location_limit {full_year, per_day} (Notice 2025-16 locations), employer_provided (34),
    claim_housing (bool, default True when housing_expenses), claim_exclusion (bool, default True),
    allocable_deductions (line 44), prior_year {line_46, line_48} (Housing Deduction Carryover Worksheet), disallowed_itemized
    (Foreign Earned Income Tax Worksheet line 2b)."""
    c = load_rules(tax_year)
    p = facts
    base = {"skill": "form-2555", "tax_year": tax_year, "rules_status": c["status"], "person": p.get("person", "taxpayer")}
    zero = {"schedule_1.line_8d": 0, "schedule_1.line_24j": 0, "feitw.line_2a": 0, "feitw.line_2b": 0, "form_2555_filed": False}
    ok, why = qualifies(p, c)
    if not ok:
        return {**base, "allowed": False, "why_not": why, "lines": {}, "gives_lines": zero, "out_of_scope": [], "open_items": [], "ready": True}
    oos, gaps = [], []
    year = c["days_in_year"]["value"]
    if p.get("qualifying_days") is None and p.get("qualifying_period"):
        qp = p["qualifying_period"]
        p = {**p, "qualifying_days": days_in_year(qp["start"], qp.get("end"), tax_year)}
    days = int(p.get("qualifying_days") or year)
    if days > year:
        raise ValueError("qualifying_days can't be more than 365")
    L = {"19": dollars(p.get("wages")), "20a": business_earned_income(p["business"], c) if p.get("business") else 0,
         "20b": dollars(p.get("partnership_income")), "21": dollars(p.get("noncash_income")), "22g": dollars(p.get("allowances")),
         "23": dollars(p.get("other_foreign_earned_income"))}
    L["24"] = L["19"] + L["20a"] + L["20b"] + L["21"] + L["22g"] + L["23"]
    L["25"] = dollars(p.get("section_119_meals_lodging"))
    L["26"] = L["24"] - L["25"]
    L["27"] = L["26"]
    housing = dollars(p.get("housing_expenses")) and p.get("claim_housing", True)
    L["36"] = 0
    if housing:
        L["28"] = dollars(p.get("housing_expenses"))
        loc = p.get("housing_location_limit") or {}
        if days == year:
            L["29b"] = dollars(loc.get("full_year", c["housing_limit"]["full_year"]))
        else:
            L["29b"] = dollars(D(days) * D(loc.get("per_day", c["housing_limit"]["per_day"])))
        L["30"] = min(L["28"], L["29b"])
        L["31"] = days
        L["32"] = c["housing_base"]["full_year"] if days == year else dollars(D(days) * D(c["housing_base"]["per_day"]))
        L["33"] = L["30"] - L["32"]
        if L["33"] <= 0:
            L["33"] = 0
        else:
            L["34"] = dollars(p.get("employer_provided"))
            if L["34"] and L["27"] > 0:
                L["35"] = min(Decimal("1.000"), three(D(L["34"]) / D(L["27"])))
                L["36"] = min(dollars(D(L["33"]) * L["35"]), L["34"])
                L["35"] = str(L["35"])
    L["42"] = 0
    if p.get("claim_exclusion", True):
        L["37"] = c["max_exclusion"]["value"]
        L["38"] = days
        L["39"] = Decimal("1.000") if days == year else three(D(days) / D(year))
        L["40"] = dollars(D(L["37"]) * L["39"])
        L["39"] = str(L["39"])
        L["41"] = max(0, L["27"] - L["36"])
        L["42"] = min(L["40"], L["41"])
    L["43"] = L["36"] + L["42"]
    L["44"] = dollars(p.get("allocable_deductions"))
    L["45"] = max(0, L["43"] - L["44"])
    L["50"] = 0
    if housing and L.get("33", 0) > L["36"] and L["27"] > L["43"]:
        L["46"] = L["33"] - L["36"]
        L["47"] = L["27"] - L["43"]
        L["48"] = min(L["46"], L["47"])
        py = p.get("prior_year") or {}
        w3 = max(0, dollars(py.get("line_46")) - dollars(py.get("line_48")))
        L["49"] = min(w3, max(0, L["47"] - L["48"])) if w3 else 0
        L["50"] = L["48"] + L["49"]
        L["carryover_to_2026"] = L["46"] - L["48"]
    if L["44"] == 0 and p.get("business") and L["42"]:
        gaps.append({"gap_id": f"{base['person']}_2555_line_44", "question": "Which business expenses or other deductions are definitely related to the excluded income? Line 44 takes their share (Pub. 54)."})
    notes = ["You can't take the earned income credit or the additional child tax credit while claiming either exclusion or the housing deduction.",
             "Foreign taxes on excluded income can't be credited or deducted (Pub. 514)."]
    return {**base, "allowed": True, "lines": L, "notes": notes,
            "gives_lines": {"schedule_1.line_8d": L["45"], "schedule_1.line_24j": L["50"], "feitw.line_2a": L["45"] + L["50"],
                            "feitw.line_2b": dollars(p.get("disallowed_itemized")), "form_2555_filed": True},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos}
