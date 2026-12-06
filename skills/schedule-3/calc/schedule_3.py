"""Schedule 3 (additional credits and payments). Adds what the credit skills hand over."""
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

def excess_social_security(per_person, c):
    """Line 11: per person, with two or more employers, social security plus tier 1 RRTA withheld above the maximum.
    Each employer counts at most the maximum (an employer's own over-withholding is fixed by that employer or on Form 843)."""
    mx = Decimal(c["excess_social_security"]["max_withholding"])
    total, oos = Decimal(0), []
    for person, rows in (per_person or {}).items():
        rows = [r for r in rows if Decimal(str(r.get("social_security_withheld", 0) or 0)) or Decimal(str(r.get("rrta_tier1_withheld", 0) or 0))]
        if any(Decimal(str(r.get("social_security_withheld", 0) or 0)) for r in rows) and any(Decimal(str(r.get("rrta_tier1_withheld", 0) or 0)) for r in rows):
            oos.append({"item": "schedule_3_line_11_rrta_mix", "why": f"{person}: both social security and tier 1 RRTA withheld; the combined worksheet (Pub. 505) is not built."})
            continue
        if len(rows) < 2:
            continue
        capped = sum(min(mx, Decimal(str(r.get("social_security_withheld", 0) or 0)) + Decimal(str(r.get("rrta_tier1_withheld", 0) or 0))) for r in rows)
        total += max(Decimal(0), capped - mx)
    return int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP)), oos

def run(facts, tax_year):
    """facts: foreign_tax_credit (foreign-tax-credit), child_care_credit (form-2441), education_credits (form-8863),
    retirement_savings_credit (form-8880), residential_clean_energy_credit and
    energy_efficient_home_improvement_credit (form-5695 lines 15 and 32), adoption_credit (form-8839 line 18),
    elderly_disabled_credit (schedule-r line 22), clean_vehicle_credit (form-8936 line 13), previously_owned_clean_vehicle_credit
    (form-8936 line 18), alternative_fuel_refueling_credit (form-8911 line 10), net_premium_tax_credit (form-8962 line 26), general_business_credit (form-3800 line 38, to line 6a),
    extension_payment (Form 4868 / 2350 payment, without any card fee),
    withholding_by_employer {taxpayer|spouse: [{employer, social_security_withheld (W-2 box 4), rrta_tier1_withheld}]},
    other_lines {line: amount}."""
    c = load_rules(tax_year)
    oos = [{"item": f"schedule_3_line_{k}", "why": f"{c['not_built'].get(k, 'Line ' + k)} is not built yet."}
           for k, v in (facts.get("other_lines") or {}).items() if dollars(v)]
    L = {"1": dollars(facts.get("foreign_tax_credit")), "2": dollars(facts.get("child_care_credit"))}
    L["3"] = dollars(facts.get("education_credits"))
    L["4"] = dollars(facts.get("retirement_savings_credit"))
    L["5a"] = dollars(facts.get("residential_clean_energy_credit"))
    L["5b"] = dollars(facts.get("energy_efficient_home_improvement_credit"))
    L["6a"] = dollars(facts.get("general_business_credit"))
    L["6c"] = dollars(facts.get("adoption_credit"))
    L["6d"] = dollars(facts.get("elderly_disabled_credit"))
    L["6f"] = dollars(facts.get("clean_vehicle_credit"))
    L["6j"] = dollars(facts.get("alternative_fuel_refueling_credit"))
    L["6m"] = dollars(facts.get("previously_owned_clean_vehicle_credit"))
    L["7"] = L["6a"] + L["6c"] + L["6d"] + L["6f"] + L["6j"] + L["6m"]
    L["8"] = L["1"] + L["2"] + L["3"] + L["4"] + L["5a"] + L["5b"] + L["7"]
    L["9"] = dollars(facts.get("net_premium_tax_credit"))
    L["10"] = dollars(facts.get("extension_payment"))
    L["11"], o11 = excess_social_security(facts.get("withholding_by_employer"), c)
    oos += o11
    L["15"] = L["9"] + L["10"] + L["11"]
    return {"skill": "schedule-3", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["8"] or L["15"]), "lines": L,
            "gives_lines": {"form_1040.schedule_3_credits": L["8"], "form_1040.schedule_3_payments": L["15"]},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
