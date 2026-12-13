"""Schedule F (2025): profit or loss from farming. One run per farm. Gives Schedule 1 line 6 and Schedule SE line 1a
(line 34), and the CRP payments that come off Schedule SE line 1b for someone who also gets social security. Standard library only."""
from decimal import Decimal, ROUND_HALF_UP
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


def run(facts, tax_year):
    """facts: name, owner, principal_product, activity_code, method ('cash' or 'accrual'), materially_participates (line E),
    income {1a, 1b, 2, 3a, 3b, 4a, 4b, 5a, 5b, 5c, 6a, 6b, 6c (bool: deferral elected to 2026), 6d, 7, 8} (cash, Part I),
    accrual {37, 38a, 38b, 39a, 39b, 40a, 40b, 40c, 41, 42, 43, 45, 46, 48, unit_or_farm_price (bool)} (Part III),
    expenses {10 ... 32f}, crp_payments (CRP payments included on line 4b), receives_social_security (bool: Schedule SE line 1b),
    all_investment_at_risk (bool, line 36, asked only for a loss), line_34_from_form_6198, prior_unallowed_passive.
    The farm optional method is elected on schedule-se (Part II), which takes line 9 as gross farm income."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    name = facts.get("name", "the farm")
    inc = {k: dollars(v) for k, v in (facts.get("income") or {}).items() if k != "6c"}
    L = {}
    if facts.get("method", "cash") == "accrual":
        a = {k: dollars(v) for k, v in (facts.get("accrual") or {}).items() if k != "unit_or_farm_price"}
        L.update(a)
        L["44"] = sum(a.get(k, 0) for k in c["gross_income_lines_accrual"]["value"])
        L["47"] = a.get("45", 0) + a.get("46", 0)
        if (facts.get("accrual") or {}).get("unit_or_farm_price") and a.get("48", 0) > L["47"]:
            L["49"] = a.get("48", 0) - L["47"]                                    # line 49 footnote: unit-livestock-price / farm-price method
            L["50"] = L["44"] + L["49"]
        else:
            L["49"] = L["47"] - a.get("48", 0)
            L["50"] = L["44"] - L["49"]
        L["9"] = L["50"]
    else:
        L.update(inc)
        L["1c"] = inc.get("1a", 0) - inc.get("1b", 0)
        L["9"] = sum(L.get(k, 0) for k in c["gross_income_lines_cash"]["value"])
        if (facts.get("income") or {}).get("6c"):
            notes.append(f"Line 6c: attach the statement electing to include {tax_year} crop insurance proceeds in {tax_year + 1} income (Pub. 225, chapter 3).")
    ex = {k: dollars(v) for k, v in (facts.get("expenses") or {}).items()}
    L.update({k: v for k, v in ex.items() if k in c["expense_lines"]["value"]})
    L["33"] = sum(ex.get(k, 0) for k in c["expense_lines"]["value"])
    net = L["9"] - L["33"]
    if facts.get("materially_participates") is None:
        gaps.append({"gap_id": f"{name}_material_participation", "question": f"Did you materially participate in '{name}' in {tax_year} (for example, more than 500 hours)?"})
    elif facts.get("materially_participates") is False and (net < 0 or facts.get("prior_unallowed_passive")):
        oos.append({"item": f"{name}_passive", "why": "A farm you didn't materially participate in: a loss (or prior-year unallowed loss) goes through Form 8582, which isn't wired for Schedule F."})
    if net < 0:
        if facts.get("all_investment_at_risk") is None:
            gaps.append({"gap_id": f"{name}_at_risk", "question": f"'{name}' has a loss. Is all your investment in the farm at risk (no nonrecourse loans or stop-loss protection)?"})
        elif facts.get("all_investment_at_risk") is False:
            L["36"] = "b"
            if facts.get("line_34_from_form_6198") is None:
                oos.append({"item": f"{name}_6198", "why": "Some investment isn't at risk: Form 6198 figures the deductible loss."})
            else:
                net = -min(-net, abs(dollars(facts["line_34_from_form_6198"])))
        else:
            L["36"] = "a"
        notes.append("Form 461 (excess business loss) may limit a large farm loss together with other business losses; it isn't built.")
    L["34"] = net
    crp = dollars(facts.get("crp_payments")) if facts.get("receives_social_security") else 0
    return {"skill": "schedule-f", "tax_year": tax_year, "rules_status": c["status"], "name": name, "owner": facts.get("owner", "taxpayer"),
            "required": True, "lines": L, "notes": notes,
            "gives_lines": {"schedule_1.line_6": net, "schedule_se.line_1a": net, "schedule_se.line_1b": crp, "schedule_se.gross_farm_income": L["9"]},
            "out_of_scope": oos, "open_items": gaps, "ready": not (oos or gaps)}
