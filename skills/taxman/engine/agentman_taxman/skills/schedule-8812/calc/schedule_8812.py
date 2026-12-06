"""Schedule 8812: child tax credit, credit for other dependents (1040 line 19) and
additional child tax credit (line 28). Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, math, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def run(facts, tax_year):
    """facts: filing_status, agi (1040 line 11a), magi_addbacks, ctc_children, other_dependents (from dependents),
    tax_line_18, schedule_3_credits_before_ctc (Sch 3 lines 1, 2, 3, 4, 5b, 6d, 6f, 6l, 6m),
    earned_income (wages 1z + SE profit - deductible SE tax + nontaxable combat pay),
    ss_medicare_withheld (W-2 boxes 4 and 6), schedule_1_line_15, eic (1040 line 27a), schedule_3_line_11,
    prior_disallowance, form_8862_allowed, form_8862_reason (children blocked by Form 8862 are left out of the counts by the caller),
    flags: form_2555, worksheet_b_credits (8396, 8839, 5695 Part I, 8859)."""
    c = load_rules(tax_year)
    g = lambda k: dollars(facts.get(k))
    oos = []
    if facts.get("prior_disallowance"):
        ok = facts.get("form_8862_allowed")
        if ok is None:
            oos.append({"item": "form_8862_ctc", "why": "CTC/ACTC/ODC was reduced or disallowed in an earlier year: run form-8862 first."})
            return _out(c, tax_year, {}, 0, 0, oos, required=False)
        if not ok:
            return _out(c, tax_year, {"not_allowed_because": facts.get("form_8862_reason") or "Ban period applies."}, 0, 0, oos, required=False)
    if facts.get("worksheet_b_credits"):
        oos.append({"item": "credit_limit_worksheet_b", "why": "Mortgage interest, adoption, residential clean energy or DC homebuyer credit with children: Credit Limit Worksheet B is not built yet."})
    L = {"1": g("agi"), "2d": g("magi_addbacks")}
    L["3"] = L["1"] + L["2d"]
    L["4"] = int(facts.get("ctc_children", 0)); L["5"] = L["4"] * c["per_child"]
    L["6"] = int(facts.get("other_dependents", 0)); L["7"] = L["6"] * c["per_other_dependent"]
    L["8"] = L["5"] + L["7"]
    if not L["8"]:
        return _out(c, tax_year, L, 0, 0, oos, required=False)
    L["9"] = c["threshold"]["mfj" if facts["filing_status"] == "mfj" else "other"]
    over = max(0, L["3"] - L["9"])
    L["10"] = math.ceil(over / 1000) * 1000
    L["11"] = dollars(Decimal(L["10"]) * Decimal(c["phaseout_per_1000"]))
    if L["8"] <= L["11"]:
        return _out(c, tax_year, L, 0, 0, oos, required=True)
    L["12"] = L["8"] - L["11"]
    L["13"] = max(0, g("tax_line_18") - g("schedule_3_credits_before_ctc"))
    L["14"] = min(L["12"], L["13"])
    actc = 0
    if not facts.get("form_2555"):
        L["16a"] = L["12"] - L["14"]
        L["16b"] = L["4"] * c["refundable_per_child"]
        if L["16a"] and L["16b"]:
            L["17"] = min(L["16a"], L["16b"])
            L["18a"] = g("earned_income")
            L["19"] = max(0, L["18a"] - c["earned_income_floor"])
            L["20"] = dollars(Decimal(L["19"]) * Decimal(c["refundable_rate"]))
            if L["16b"] >= c["three_child_test"] and L["20"] < L["17"]:
                L["21"] = g("ss_medicare_withheld"); L["22"] = g("schedule_1_line_15"); L["23"] = L["21"] + L["22"]
                L["24"] = g("eic") + g("schedule_3_line_11"); L["25"] = max(0, L["23"] - L["24"]); L["26"] = max(L["20"], L["25"])
                actc = min(L["17"], L["26"])
            else:
                actc = min(L["17"], L["20"]) if L["16b"] < c["three_child_test"] else L["17"]
            L["27"] = actc
    return _out(c, tax_year, L, L["14"], actc, oos, required=True)

def _out(c, tax_year, L, credit, actc, oos, required):
    return {"skill": "schedule-8812", "tax_year": tax_year, "rules_status": c["status"], "required": required, "lines": L,
            "gives_lines": {"form_1040.child_credits": credit, "form_1040.additional_child_credit": actc},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
