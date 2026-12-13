"""Schedule 1 (additional income and adjustments). Adds what the other skills hand over.
Line layout per year in rules/{year}/lines.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "lines.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def run(facts, tax_year):
    """facts: business_income [net profit per Schedule C], unemployment (1099-G box 1),
    deductible_se_tax [per person], self_employed_retirement [line 16, per self-employed-retirement], self_employed_health_insurance [per Form 7206],
    early_withdrawal_penalty (1099-INT box 2), ira_deduction (ira-deduction line 20), educator_expenses and
    student_loan_interest (education-adjustments lines 11 and 21), hsa_deduction [per Form 8889 line 13],
    hsa_taxable [Form 8889 lines 16 and 20, to line 8f], schedule_e (Schedule E line 41, to line 5), form_4797 (Form 4797 line 18b, to line 4), scholarship_grants (line 8r: taxable scholarship and fellowship grants not reported on Form W-2;
    also accepted as other_lines["8r"]), form_8814 [line 12 of each Form 8814, to line 8z], farm_income [Schedule F line 34 per farm, to line 6],
    foreign_earned_income_exclusion [Form 2555 line 45 per person, to line 8d as a negative], housing_deduction [Form 2555 line 50
    per person, to line 24j], taxable_state_refund (line 1, the worksheet result; also other_lines["1"]), gambling_winnings (line 8b; also other_lines["8b"]),
    other_lines {line: amount} for anything else (referred out)."""
    c = load_rules(tax_year)
    oos = []
    other = dict(facts.get("other_lines") or {})
    scholarships = dollars(facts.get("scholarship_grants")) + dollars(other.pop("8r", 0))
    # Line 1: the taxable part of a state or local income tax refund, as the person worked it out with the State and Local
    # Income Tax Refund Worksheet (Instructions for Schedule 1, line 1); the worksheet itself isn't built.
    refund = dollars(facts.get("taxable_state_refund")) + dollars(other.pop("1", 0))
    # Line 8b: gambling winnings (Form W-2G box 1 and winnings with no W-2G), for someone not in the business of gambling
    gamb = dollars(facts.get("gambling_winnings")) + dollars(other.pop("8b", 0))
    for line, amt in other.items():
        if dollars(amt):
            oos.append({"item": f"schedule_1_line_{line}", "why": f"{c['not_built'].get(line, 'Line ' + line)} is not built yet."})
    s = lambda k: sum(dollars(x) for x in (facts.get(k) or []))
    L = {**({"1": refund} if refund else {}), "3": s("business_income"), "4": dollars(facts.get("form_4797")), "5": dollars(facts.get("schedule_e")), "7": dollars(facts.get("unemployment")),
         "15": s("deductible_se_tax"), "16": s("self_employed_retirement"), "17": s("self_employed_health_insurance"), "18": dollars(facts.get("early_withdrawal_penalty")), "20": dollars(facts.get("ira_deduction")),
         "8f": s("hsa_taxable"), "8r": scholarships, "8z": s("form_8814"), "6": s("farm_income"), "8d": s("foreign_earned_income_exclusion"), "24j": s("housing_deduction"), "11": dollars(facts.get("educator_expenses")), "13": s("hsa_deduction"), "21": dollars(facts.get("student_loan_interest"))}
    if gamb:
        L["8b"] = gamb
    L["9"] = gamb + L["8f"] + L["8r"] + L["8z"] - L["8d"]                               # 8d is entered in parentheses (Form 2555 line 45)
    L["10"] = refund + L["3"] + L["4"] + L["5"] + L["6"] + L["7"] + L["9"]
    L["25"] = L["24j"]
    L["26"] = L["11"] + L["13"] + L["15"] + L["16"] + L["17"] + L["18"] + L["20"] + L["21"] + L["25"]
    required = any(L[k] for k in L)
    return {"skill": "schedule-1", "tax_year": tax_year, "rules_status": c["status"], "required": required, "lines": L,
            "gives_lines": {"form_1040.schedule_1_additional_income": L["10"], "form_1040.schedule_1_adjustments": L["26"]},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
