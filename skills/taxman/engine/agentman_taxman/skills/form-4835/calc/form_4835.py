"""Form 4835 (2025): farm rental income and expenses for a landowner (or sub-lessor) paid in crop or livestock shares who
didn't materially participate. Not subject to self-employment tax. Line 32 (income) or line 34c (deductible loss) goes to
Schedule E line 40; line 7 to Schedule E line 42. A loss is a passive rental loss: the activity is handed to form-8582
through schedule-e (Part IV with active participation, Part V otherwise). Standard library only."""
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
    """facts: name, owner, materially_participates (bool; True means Schedule F, not this form), active_participation (line A),
    interest_share (your and your spouse's share of the activity, 0-1), filing_status, lived_apart_all_year (MFS),
    income {1, 2a, 2b, 3a, 3b, 4a, 4b, 4c, 5a, 5b, 5c (bool: deferral elected), 5d, 6} (right-column amounts are the taxable ones),
    expenses {8 ... 30f}, capitalized_263a (line 30g, positive), gross_income_from_farming (for the line 10 limit; default line 7),
    all_investment_at_risk (line 34, asked for a loss), line_34c_from_form_6198, prior_unallowed (prior-year unallowed passive loss),
    qbi_trade_or_business (bool: the rental is a section 199A trade or business)."""
    c = load_rules(tax_year)
    name = facts.get("name") or "farm rental"
    oos, gaps, notes = [], [], []
    if facts.get("materially_participates"):
        oos.append({"item": f"4835_{name}_schedule_f", "why": f"{name}: a landowner who materially participates reports crop-share rent on Schedule F line 2, not Form 4835 (Form 4835 instructions, Purpose of Form)."})
    if facts.get("cash_rent"):
        oos.append({"item": f"4835_{name}_cash_rent", "why": f"{name}: flat cash rent for farmland goes on Schedule E Part I, not Form 4835."})
    inc = {k: dollars(v) for k, v in (facts.get("income") or {}).items() if k != "5c"}
    L = {k: v for k, v in inc.items()}
    if (facts.get("income") or {}).get("5c"):
        L["5c"] = True
        notes.append(f"Line 5c: attach the statement electing to include {tax_year} crop insurance proceeds in {tax_year + 1} income (Pub. 225, chapter 3).")
    L["7"] = sum(inc.get(k, 0) for k in c["income_lines"]["value"])
    ex = {k: dollars(v) for k, v in (facts.get("expenses") or {}).items() if k in c["expense_lines"]["value"]}
    if ex.get("10"):
        gross_farming = dollars(facts.get("gross_income_from_farming")) if facts.get("gross_income_from_farming") is not None else L["7"]
        cap = dollars(Decimal(max(0, gross_farming)) * Decimal(c["conservation_limit"]["value"]))
        if ex["10"] > cap:
            notes.append(f"Line 10: conservation expenses are limited to 25% of gross income from farming ({cap:,}); the other {ex['10'] - cap:,} carries to 2026.")
            L["10_carryover"] = ex["10"] - cap
            ex["10"] = cap
    L.update(ex)
    L["30g"] = -dollars(facts.get("capitalized_263a"))
    L["31"] = sum(ex.values()) + L["30g"]
    net = L["7"] - L["31"]
    share = facts.get("interest_share")
    ap = facts.get("active_participation")
    if ap and share is not None and Decimal(str(share)) < Decimal(c["active_participation_min_interest"]["value"]):
        ap = False
        notes.append("Line A: your interest was under 10%, so you don't actively participate (no $25,000 special allowance).")
    if facts.get("filing_status") == "mfs" and not facts.get("lived_apart_all_year"):
        ap = False
    L["A"] = "Yes" if ap else "No"
    prior = dollars(facts.get("prior_unallowed"))
    activity = None
    if net < 0 or prior:
        if ap is None:
            gaps.append({"gap_id": f"4835_{name}_active", "question": f"{name}: did you make the management decisions in a significant way (approving tenants, setting rental terms, approving repairs)? Line A."})
        activity = {"id": f"4835:{name}", "name": name, "part": "IV" if ap else "V", "net": net, "prior_unallowed": prior,
                    "report_on": "Form 4835, line 34c"}
    if net < 0:
        if facts.get("all_investment_at_risk") is None:
            gaps.append({"gap_id": f"4835_{name}_at_risk", "question": f"{name} has a loss. Is all your investment in it at risk (no nonrecourse loans or stop-loss protection)? Line 34."})
        elif facts.get("all_investment_at_risk") is False:
            L["34"] = "b"
            if facts.get("line_34c_from_form_6198") is None:
                oos.append({"item": f"4835_{name}_6198", "why": f"{name}: some investment isn't at risk, so Form 6198 figures the loss before Form 8582."})
            else:
                activity["net"] = -min(-net, abs(dollars(facts["line_34c_from_form_6198"])))
        else:
            L["34"] = "a"
        L["32"] = None
    else:
        L["32"] = net
    if L.get("32") and not prior:
        notes.append("Net farm rental income: your tax may be lower with income averaging (Schedule J).")
    return {"skill": "form-4835", "tax_year": tax_year, "rules_status": c["status"], "name": name, "owner": facts.get("owner", "taxpayer"),
            "required": True, "lines": L, "net": net, "activity": activity, "notes": notes,
            "qbi_trade_or_business": bool(facts.get("qbi_trade_or_business")),
            "gives_lines": {"schedule_e.line_40_before_passive_limit": net, "schedule_e.line_42": L["7"]},
            "out_of_scope": oos, "open_items": gaps, "ready": not (oos or gaps)}
