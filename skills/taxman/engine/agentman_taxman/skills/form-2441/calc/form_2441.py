"""Form 2441: child and dependent care credit (Schedule 3 line 2) and employer dependent
care benefits (Part III, taxable part to 1040 line 1e). Nonrefundable for 2025."""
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

def decimal_for(agi, c, filing_status=None):
    """Line 8 decimal. 2026 has one table for joint returns and one for everyone else."""
    t = c["decimal_table"]
    if "by_filing_status" in t:
        t = t["by_filing_status"]["mfj" if filing_status == "mfj" else "other"]
    for limit, d in t["rows"]:
        if agi <= limit:
            return Decimal(d)
    return Decimal(t["over_last"])

def run(facts, tax_year):
    """facts: filing_status, qualifying_persons (from dependents), expenses_paid (for 2025 care, paid in 2025, including care paid with dependent care benefits, as on line 2),
    providers: [{"name", "tin"}], earned_income_taxpayer, earned_income_spouse, spouse_student_or_disabled_months,
    agi, tax_line_18, schedule_3_line_1, dependent_care_benefits (W-2 box 10), benefits_from_own_business,
    mfs_lived_apart_last_6_months, prior_year_expenses_paid (refers out)."""
    c = load_rules(tax_year)
    st = facts["filing_status"]; g = lambda k: dollars(facts.get(k))
    oos, gaps = [], []
    n = int(facts.get("qualifying_persons", 0))
    if st == "mfs" and not facts.get("mfs_lived_apart_last_6_months"):
        return _out(c, tax_year, {}, 0, 0, oos, gaps, "Married filing separately can claim the credit only if you lived apart from your spouse for the last 6 months of the year.")
    if g("prior_year_expenses_paid"):
        oos.append({"item": "prior_year_care_expenses", "why": f"{tax_year - 1} care expenses paid in {tax_year} (Worksheet A) are not built yet."})
    for pv in facts.get("providers", []):
        if not pv.get("tin") and not pv.get("tax_exempt"):
            gaps.append({"gap_id": "provider_tin", "question": f"What is the taxpayer ID (SSN or EIN) of the care provider '{pv.get('name', '')}'? It's required for the credit."})
    limit = c["expense_limit"]["two_or_more" if n >= 2 else "one"] if n else 0
    e_t = g("earned_income_taxpayer")
    e_s = g("earned_income_spouse") if st == "mfj" else e_t
    months = int(facts.get("spouse_student_or_disabled_months", 0))
    if st == "mfj" and months:
        e_s = max(e_s, months * c["deemed_earned_income_student_or_disabled_spouse"]["two_or_more" if n >= 2 else "one"])
    L = {}
    taxable_benefits = 0
    if g("dependent_care_benefits"):
        P = {}
        P[12] = g("dependent_care_benefits"); P[15] = P[12]; P[16] = g("expenses_paid"); P[17] = min(P[15], P[16])
        P[18] = e_t; P[19] = e_s; P[20] = max(0, min(P[17], P[18], P[19]))
        P[21] = c["benefit_exclusion"]["mfs" if st == "mfs" else "value"]
        P[22] = g("benefits_from_own_business"); P[23] = P[15] - P[22]
        P[24] = min(P[20], P[21], P[22]); P[25] = max(0, min(P[20], P[21]) - P[24])
        P[26] = max(0, P[23] - P[25]); taxable_benefits = P[26]
        P[27] = limit; P[28] = P[24] + P[25]; P[29] = P[27] - P[28]
        P[30] = max(0, g("expenses_paid") - P[28]); P[31] = min(P[29], P[30]) if P[29] > 0 else 0
        L["part_iii"] = P
        L["3"] = P[31]
    else:
        L["3"] = min(g("expenses_paid"), limit)
    if not n:
        return _out(c, tax_year, L, 0, taxable_benefits, oos, gaps, "No qualifying person (child under 13, or a spouse or dependent unable to care for themselves).")
    L["4"], L["5"] = e_t, e_s
    L["6"] = max(0, min(L["3"], L["4"], L["5"]))
    L["7"] = g("agi")
    L["8"] = str(decimal_for(L["7"], c, st))
    L["9a"] = dollars(Decimal(L["6"]) * Decimal(L["8"]))
    L["9c"] = L["9a"]
    L["10"] = max(0, g("tax_line_18") - g("schedule_3_line_1"))
    L["11"] = min(L["9c"], L["10"])
    return _out(c, tax_year, L, L["11"], taxable_benefits, oos, gaps, None)

def _out(c, tax_year, L, credit, taxable_benefits, oos, gaps, why):
    return {"skill": "form-2441", "tax_year": tax_year, "rules_status": c["status"], "lines": L, "not_eligible_because": why,
            "gives_lines": {"schedule_3.child_care_credit": credit, "form_1040.dependent_care_benefits": taxable_benefits},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
