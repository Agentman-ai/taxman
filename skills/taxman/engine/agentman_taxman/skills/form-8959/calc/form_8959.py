"""Form 8959 (2025): Additional Medicare Tax. Line 18 -> Schedule 2 line 11; line 24 (withholding) -> Form 1040 line 25c."""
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

def mul(x, r):
    return dollars(Decimal(dollars(x)) * Decimal(r))

def run(facts, tax_year):
    """facts: filing_status, medicare_wages (W-2 box 5 total, both spouses if joint; None if not given), wages_box1 (for the screen),
    w2_earners (1 or 2), medicare_tax_withheld (W-2 box 6 total incl. box 12 codes B and N), form_4137_line_6, form_8919_line_6,
    se_income (Schedule SE Part I line 6, summed for both spouses on a joint return; losses count as 0),
    rrta_compensation (W-2 box 14), rrta_additional_withheld (W-2 box 14)."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    thr = c["threshold"][st]
    gaps, oos = [], []
    se = sum(max(0, dollars(x)) for x in (facts.get("se_income") or [])) if isinstance(facts.get("se_income"), list) else max(0, dollars(facts.get("se_income")))
    box5 = facts.get("medicare_wages")
    if box5 is None:
        screen = dollars(facts.get("wages_box1")) + se + c["box5_screen_deferral_allowance"] * int(facts.get("w2_earners") or (1 if facts.get("wages_box1") else 0))
        if screen > thr:
            gaps.append({"gap_id": "8959_box5", "question": "What's in box 5 (Medicare wages) and box 6 (Medicare tax withheld) of each W-2? Box 5 can be higher than box 1 because it includes 401(k) contributions."})
        box5 = facts.get("wages_box1") or 0
    if dollars(facts.get("rrta_compensation")):
        oos.append({"item": "form_8959_part_iii", "why": "Railroad retirement (RRTA) compensation isn't built."})
    L = {"1": dollars(box5), "2": dollars(facts.get("form_4137_line_6")), "3": dollars(facts.get("form_8919_line_6"))}
    L["4"] = L["1"] + L["2"] + L["3"]
    L["5"] = thr
    L["6"] = max(0, L["4"] - L["5"])
    L["7"] = mul(L["6"], c["rate"])
    L["8"] = se
    L["9"] = thr
    L["10"] = L["4"]
    L["11"] = max(0, L["9"] - L["10"])
    L["12"] = max(0, L["8"] - L["11"])
    L["13"] = mul(L["12"], c["rate"])
    L["14"] = L["15"] = L["16"] = L["17"] = 0
    L["18"] = L["7"] + L["13"] + L["17"]
    L["19"] = dollars(facts.get("medicare_tax_withheld"))
    if L["1"] and facts.get("medicare_tax_withheld") is None and L["18"]:
        gaps.append({"gap_id": "8959_box6", "question": "What's in box 6 (Medicare tax withheld) of each W-2? Employers withhold an extra 0.9% on pay over $200,000, which counts as a payment."})
    L["20"] = L["1"]
    L["21"] = mul(L["20"], c["regular_medicare_rate"])
    L["22"] = max(0, L["19"] - L["21"])
    L["23"] = 0
    L["24"] = L["22"] + L["23"]
    ok = not gaps and not oos
    return {"skill": "form-8959", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["18"] or L["24"]), "lines": L,
            "gives_lines": {"schedule_2.additional_medicare_tax": L["18"] if not oos else 0,
                            "form_1040.additional_medicare_withholding": L["24"] if not oos else 0},
            "out_of_scope": oos, "open_items": gaps, "ready": ok}
