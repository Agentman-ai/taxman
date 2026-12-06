"""Form 4137 (2025): social security and Medicare tax on tips you didn't report to your employer. One form per person.
Gives Form 1040 line 1c (line 4), Schedule 2 line 5 (line 13) and Form 8959 line 2 (line 6). Standard library only."""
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
    """facts: person, employers [{name, ein, tips_received (column c, cash and charge), tips_reported (column d)}],
    tips_not_required_to_report (line 5: under $20 in a month with one employer), social_security_wages_and_tips (line 8:
    W-2 boxes 3 and 7 plus RRTA tier 1 compensation)."""
    c = load_rules(tax_year)
    rows = facts.get("employers") or []
    L = {"2": sum(dollars(r.get("tips_received")) for r in rows), "3": sum(dollars(r.get("tips_reported")) for r in rows)}
    L["4"] = max(0, L["2"] - L["3"])
    L["5"] = min(L["4"], dollars(facts.get("tips_not_required_to_report")))
    L["6"] = L["4"] - L["5"]
    L["7"] = c["social_security_wage_base"]["value"]
    L["8"] = dollars(facts.get("social_security_wages_and_tips"))
    L["9"] = max(0, L["7"] - L["8"])
    L["10"] = min(L["6"], L["9"])
    L["11"] = dollars(Decimal(L["10"]) * Decimal(c["social_security_rate"]["value"]))
    L["12"] = dollars(Decimal(L["6"]) * Decimal(c["medicare_rate"]["value"]))
    L["13"] = L["11"] + L["12"]
    return {"skill": "form-4137", "tax_year": tax_year, "rules_status": c["status"], "person": facts.get("person", "taxpayer"),
            "required": bool(L["13"]), "lines": L,
            "notes": ["Line 4 is wages on Form 1040 line 1c. Allocated tips (W-2 box 8) you didn't report go here too."],
            "gives_lines": {"form_1040.line_1c": L["4"], "schedule_2.line_5": L["13"], "form_8959.line_2": L["6"],
                            "form_8919.line_8_from_4137": L["10"]},
            "out_of_scope": [], "open_items": [], "ready": True}
