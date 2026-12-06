"""Schedule 2 (additional taxes). Adds what the other skills hand over.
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
    """facts: self_employment_tax [per person], alternative_minimum_tax (from form-6251), excess_aptc_repayment (form-8962 line 29),
    additional_medicare_tax (form-8959 line 18), net_investment_income_tax (form-8960 line 17),
    additional_tax_on_iras [per person, form-5329], form_5329_not_required (bool: only code 1 tax on the full amount),
    hsa_additional_tax [per Form 8889 line 17b, to line 17c], clean_vehicle_credit_repayment and
    previously_owned_clean_vehicle_credit_repayment (form-8936: a credit transferred to the dealer that you didn't qualify for, lines 1b and 1c), household_employment_taxes (Schedule H line 26, to line 9), unreported_tips_tax [Form 4137 line 13 per person, to line 5],
    uncollected_wage_tax [Form 8919 line 13 per person, to line 6], amt_screened (bool: form-6251 ran), other_lines {line: amount}."""
    c = load_rules(tax_year)
    oos, notes = [], []
    for line, amt in (facts.get("other_lines") or {}).items():
        if dollars(amt):
            oos.append({"item": f"schedule_2_line_{line}", "why": f"{c['not_built'].get(line, 'Line ' + line)} is not built yet."})
    if not facts.get("amt_screened"):
        notes.append({"gap_id": "amt_screen", "note": "Form 6251 did not run; line 2 is entered as 0 unchecked.", "requires": "form-6251"})
    L = {"1a": dollars(facts.get("excess_aptc_repayment"))}
    L["1b"] = dollars(facts.get("clean_vehicle_credit_repayment"))            # Schedule A (Form 8936) line 4a when 8a or 8d says so
    L["1c"] = dollars(facts.get("previously_owned_clean_vehicle_credit_repayment"))   # line 4a when 13a or 13c says so
    L["1z"] = L["1a"] + L["1b"] + L["1c"]
    L["2"] = dollars(facts.get("alternative_minimum_tax"))
    L["3"] = L["1z"] + L["2"]
    L["4"] = sum(dollars(x) for x in (facts.get("self_employment_tax") or []))
    L["5"] = sum(dollars(x) for x in (facts.get("unreported_tips_tax") or []))
    L["6"] = sum(dollars(x) for x in (facts.get("uncollected_wage_tax") or []))
    L["7"] = L["5"] + L["6"]
    L["8"] = sum(dollars(x) for x in (facts.get("additional_tax_on_iras") or []))
    L["8_no_form_5329"] = bool(L["8"] and facts.get("form_5329_not_required"))
    L["9"] = dollars(facts.get("household_employment_taxes"))
    L["11"] = dollars(facts.get("additional_medicare_tax"))
    L["12"] = dollars(facts.get("net_investment_income_tax"))
    L["17c"] = sum(dollars(x) for x in (facts.get("hsa_additional_tax") or []))
    L["18"] = L["17c"]
    L["21"] = L["4"] + L["7"] + L["8"] + L["9"] + L["11"] + L["12"] + L["18"]
    return {"skill": "schedule-2", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["3"] or L["21"]), "lines": L,
            "gives_lines": {"form_1040.schedule_2_tax": L["3"], "form_1040.other_taxes": L["21"]},
            "out_of_scope": oos, "open_items": notes, "ready": not oos}
