"""Form 8960 (2025): net investment income tax for individuals. Line 17 -> Schedule 2 line 12."""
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
    """facts: filing_status, agi, taxable_interest (1040 line 2b), ordinary_dividends (3b), capital_gain (1040 line 7, already limited to -3,000),
    schedule_1_line_4 (Form 4797 ordinary gain or loss, added to line 5a), form_4797_nonpassive_business (refers out), businesses [{net, materially_participates, trading}], rental_royalty_farm_k1 (Form 4835 farm rental or K-1 farm income, refers out; a Schedule F farm comes in businesses), schedule_e (schedule-e line 41, Schedule 1 line 5),
    schedule_e_nonpassive_business (schedule-e: nonpassive K-1 trade or business income or loss, negated for line 4b),
    annuities_subject_to_niit (1099-R code D), state_income_tax_deducted (Schedule A income-tax share actually deducted),
    investment_interest_deducted (Schedule A line 9, from Form 4952 line 8), form_8814_line_12 (a child's interest and dividends
    reported on the parent's Schedule 1 line 8z, less Alaska Permanent Fund dividends), form_2555 [{line_42, line_44_allocable}]
    (Line 13 MAGI Worksheet line 2: the foreign earned income exclusion less the line 44 deductions allocable to it), nonresident_alien, cfc_pfic, estate_trust_distributions, section_1411_nol."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    gaps, oos = [], []
    for k, why in (("rental_royalty_farm_k1", "Farm rental (Form 4835) or K-1 farm income on line 4a isn't built."),
                   ("annuities_subject_to_niit", "Annuities subject to NIIT (line 3, Form 1099-R code D) aren't built."),
                   ("form_4797_nonpassive_business", "Form 4797 gain or loss on property of a nonpassive trade or business (line 5b) isn't built."),
                   ("cfc_pfic", "CFC / PFIC adjustments (line 6) aren't built."),
                   ("estate_trust_distributions", "Estate or trust distributions (line 7) aren't built."),
                   ("section_1411_nol", "Section 1411 net operating loss (line 7) isn't built.")):
        if facts.get(k):
            oos.append({"item": f"form_8960_{k}", "why": why})
    if facts.get("nonresident_alien"):
        oos.append({"item": "form_8960_nra", "why": "Nonresident aliens aren't subject to NIIT; not built."})
    L = {"1": dollars(facts.get("taxable_interest")), "2": dollars(facts.get("ordinary_dividends")), "3": 0}
    biz = facts.get("businesses") or []
    L["4a"] = sum(dollars(b.get("net")) for b in biz) + dollars(facts.get("schedule_e"))
    adj = dollars(facts.get("schedule_e_nonpassive_business"))     # nonpassive K-1 trade or business income isn't NII (line 4b)
    for b in biz:
        if b.get("trading"):
            oos.append({"item": "form_8960_trading", "why": "A trading business is subject to NIIT; not built."})
        elif b.get("materially_participates") is None:
            gaps.append({"gap_id": "8960_material_participation", "question": f"Did you materially participate in {b.get('name') or 'your business'} in {tax_year} (for example, worked in it more than 500 hours)? If not, its income may be net investment income."})
        elif b["materially_participates"]:
            adj -= dollars(b.get("net"))     # nonpassive, non-trading trade or business: excluded from NII (line 4b)
        else:
            oos.append({"item": "form_8960_passive_business", "why": "Income from a business you didn't materially participate in is passive and part of NII; not built."})
    L["4b"] = adj
    L["4c"] = L["4a"] + L["4b"]
    L["5a"] = dollars(facts.get("capital_gain")) + dollars(facts.get("schedule_1_line_4"))
    L["5b"] = L["5c"] = 0
    L["5d"] = L["5a"] + L["5b"] + L["5c"]
    L["6"] = 0
    L["7"] = dollars(facts.get("form_8814_line_12"))     # child's income on Form 8814 line 12 (2025 Instructions for Form 8814, NIIT)
    L["8"] = L["1"] + L["2"] + L["3"] + L["4c"] + L["5d"] + L["6"] + L["7"]
    agi = dollars(facts.get("agi"))
    L["9a"] = dollars(facts.get("investment_interest_deducted"))   # interest deducted on Schedule A line 9 (2025 Instructions for Form 8960, line 9a)
    sit = dollars(facts.get("state_income_tax_deducted"))
    L["9b"] = dollars(Decimal(sit) * Decimal(max(0, L["8"])) / Decimal(agi)) if (sit and agi > 0 and L["8"] > 0) else 0
    L["9b"] = min(L["9b"], sit)
    L["9c"] = 0          # miscellaneous itemized deductions aren't allowed for 2025
    L["9d"] = L["9a"] + L["9b"] + L["9c"]
    L["10"] = 0
    L["11"] = L["9d"] + L["10"]
    L["12"] = max(0, L["8"] - L["11"])
    f2555 = facts.get("form_2555") or []
    if isinstance(f2555, dict):
        f2555 = [f2555]
    if not isinstance(f2555, list):
        oos.append({"item": "form_8960_form_2555", "why": "Form 2555 amounts (lines 42 and 44) are needed for the MAGI worksheet."})
        f2555 = []
    L["13"] = agi + sum(max(0, dollars(x.get("line_42")) - dollars(x.get("line_44_allocable"))) for x in (f2555 or []))
    L["14"] = c["threshold"][st]
    L["15"] = max(0, L["13"] - L["14"])
    L["16"] = min(L["12"], L["15"])
    L["17"] = dollars(Decimal(L["16"]) * Decimal(c["rate"]))
    ok = not oos and not gaps
    return {"skill": "form-8960", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["17"]), "lines": L,
            "gives_lines": {"schedule_2.net_investment_income_tax": L["17"] if not oos else 0},
            "out_of_scope": oos, "open_items": gaps, "ready": ok}
