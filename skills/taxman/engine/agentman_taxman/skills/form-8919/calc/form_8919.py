"""Form 8919 (2025): uncollected social security and Medicare tax on wages, for a worker treated as an independent contractor
who was an employee. One form per person. Gives Form 1040 line 1g (line 6), Schedule 2 line 6 (line 13) and Form 8959 line 3
(line 6). Standard library only."""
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
    """facts: person, firms [{name, ein, reason_code (A, C, G or H), ss8_determination_date, wages (column f)}],
    social_security_wages_and_tips (line 8: W-2 boxes 3 and 7 plus RRTA tier 1), form_4137_line_10."""
    c = load_rules(tax_year)
    codes = c["reason_codes"]["value"]
    gaps, rows = [], []
    for r in facts.get("firms") or []:
        code = str(r.get("reason_code") or "").upper()
        if code not in codes:
            gaps.append({"gap_id": f"8919_{r.get('name')}_code", "question": f"{r.get('name')}: which reason applies (A, C, G or H)? Without one, Form 8919 can't be used; the pay is self-employment income on Schedule C and SE."})
            continue
        rows.append(r)
    L = {"6": sum(dollars(r.get("wages")) for r in rows), "7": c["social_security_wage_base"]["value"]}
    L["8"] = dollars(facts.get("social_security_wages_and_tips")) + dollars(facts.get("form_4137_line_10"))
    L["9"] = max(0, L["7"] - L["8"])
    L["10"] = min(L["6"], L["9"])
    L["11"] = dollars(Decimal(L["10"]) * Decimal(c["social_security_rate"]["value"]))
    L["12"] = dollars(Decimal(L["6"]) * Decimal(c["medicare_rate"]["value"]))
    L["13"] = L["11"] + L["12"]
    return {"skill": "form-8919", "tax_year": tax_year, "rules_status": c["status"], "person": facts.get("person", "taxpayer"),
            "required": bool(L["6"]), "lines": L,
            "notes": ["Line 6 wages go on Form 1040 line 1g; the tax on Schedule 2 line 6. Your employer owes the other half."],
            "gives_lines": {"form_1040.line_1g": L["6"], "schedule_2.line_6": L["13"], "form_8959.line_3": L["6"]},
            "out_of_scope": [], "open_items": gaps, "ready": not gaps}
