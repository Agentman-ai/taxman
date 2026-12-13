"""Schedule C (profit or loss from a sole proprietorship). One run per business.
Rules per year in rules/{year}/constants.json."""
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

def run(facts, tax_year):
    """facts: name, business_code, owner ("taxpayer"|"spouse"), materially_participates (bool),
    gross_receipts, returns_allowances, other_income,
    cogs: {beginning_inventory, purchases, labor, materials, other_costs, ending_inventory} (optional),
    expenses: {line: amount} for Part II lines (24b: enter the full meal cost with meals_full_cost instead),
    meals_full_cost, business_miles (standard mileage method, line 9), home (business use of home facts: form-8829 works out line 30
    from line 29 and hands it back as line_30_from_form_8829),
    all_investment_at_risk (bool, asked only for a loss), line_31_from_form_6198 (the deductible loss form-6198 allows, when some
    investment isn't at risk), statutory_employee (bool: W-2 box 13 checked; box 1 goes on line 1 with the box checked, no
    self-employment tax; Instructions for Schedule C, line 1, and Form 1040 instructions, line 1a)."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    g = lambda k: dollars(facts.get(k))
    if facts.get("materially_participates") is None:
        gaps.append({"gap_id": "material_participation", "question": f"Did you work in '{facts.get('name','the business')}' regularly and substantially during the year (for example, more than 500 hours)?", "why": "If not, a loss may be limited by the passive activity rules."})
    elif facts.get("materially_participates") is False:
        oos.append({"item": "passive_activity", "why": "You did not materially participate. Passive activity rules (Form 8582) are not built yet."})
    L = {}
    L["1"], L["2"] = g("gross_receipts"), g("returns_allowances")
    L["3"] = L["1"] - L["2"]
    cg = facts.get("cogs")
    if cg:
        L["40"] = sum(dollars(cg.get(k)) for k in ("beginning_inventory", "purchases", "labor", "materials", "other_costs"))
        L["41"] = dollars(cg.get("ending_inventory")); L["42"] = L["40"] - L["41"]
    L["4"] = L.get("42", 0)
    L["5"] = L["3"] - L["4"]
    L["6"] = g("other_income")
    L["7"] = L["5"] + L["6"]
    ex = {k: dollars(v) for k, v in (facts.get("expenses") or {}).items()}
    bad = [k for k in ex if k not in c["expense_lines"]["value"]]
    if bad:
        raise ValueError(f"Unknown Schedule C expense lines: {bad}")
    for k, name in c["not_built_lines"]["value"].items():
        if k == "13" and facts.get("form_4562_completed"):
            continue
        if ex.get(k):
            oos.append({"item": f"line_{k}", "why": f"{name} is not built yet."})
    if facts.get("business_miles"):
        if ex.get("9"):
            raise ValueError("Give either business_miles or a line 9 amount, not both")
        ex["9"] = dollars(Decimal(str(facts["business_miles"])) * Decimal(c["business_mileage_rate"]["value"])
                          + Decimal(str(facts.get("business_miles_after_june_30") or 0)) * Decimal(c["business_mileage_rate"].get("after_2026_06_30") or 0))
        if not facts.get("vehicle_records_written"):
            gaps.append({"gap_id": "vehicle_records", "question": "Do you have a written log of business miles? Schedule C asks, and the deduction needs it."})
    if facts.get("meals_full_cost"):
        ex["24b"] = ex.get("24b", 0) + dollars(Decimal(str(facts["meals_full_cost"])) * Decimal(c["meals_deductible_share"]["value"]))
    for k in c["expense_lines"]["value"]:
        L[k] = ex.get(k, 0)
    L["28"] = sum(L[k] for k in c["expense_lines"]["value"])
    L["29"] = L["7"] - L["28"]
    L["30"] = 0
    if facts.get("home"):
        if facts.get("line_30_from_form_8829") is None:
            gaps.append({"gap_id": "home_office", "question": "Business use of home: run form-8829 with this Schedule C's line 29 and give back its line 30.", "requires": "form-8829"})
        else:
            L["30"] = dollars(facts["line_30_from_form_8829"])
    L["31"] = L["29"] - L["30"]
    if L["31"] < 0:
        if facts.get("all_investment_at_risk") is None:
            gaps.append({"gap_id": "at_risk", "question": "The business had a loss. Was all the money you put into it your own, or money you are personally liable to repay?", "why": "Losses beyond the amount at risk are limited (Form 6198)."})
        elif facts.get("all_investment_at_risk") is False:   # line 32b: Form 6198 figures the loss to enter on line 31 (2025 Instructions for Schedule C)
            if facts.get("line_31_from_form_6198") is None:
                gaps.append({"gap_id": "at_risk_form_6198", "question": "Some investment isn't at risk: run form-6198 with this Schedule C's loss and give back its deductible loss.", "requires": "form-6198"})
            else:
                L["31_before_6198"] = L["31"]
                L["31"] = max(L["31"], -dollars(facts["line_31_from_form_6198"]))
        oos.append({"item": "excess_business_loss_check", "why": "Large business losses may be limited; check is not built yet."}) if L["31"] < -100000 else None
    net = L["31"]
    return {"skill": "schedule-c", "tax_year": tax_year, "rules_status": c["status"], "lines": L,
            "statutory_employee": bool(facts.get("statutory_employee")),
            "gives_lines": {"schedule_1.business_income": net, "schedule_se.nonfarm_profit": 0 if facts.get("statutory_employee") else net, "owner": facts.get("owner", "taxpayer"),
                            "form_8995.business": {"name": facts.get("name", ""), "net_profit": net},
                            "form_7206.net_profit": net},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
