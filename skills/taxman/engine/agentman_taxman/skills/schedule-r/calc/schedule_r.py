"""Schedule R (2025): credit for the elderly or the disabled, to Schedule 3 line 6d.
Rules per year in rules/{year}/constants.json."""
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

def status_of(p, c):
    """'65' (65 or older), 'disabled' (under 65, retired on permanent and total disability with taxable disability income), or None."""
    if not p or not p.get("date_of_birth"):
        return None
    if p["date_of_birth"] < c["age_65_born_before"]["value"]:
        return "65"
    if p.get("retired_permanently_totally_disabled") and dollars(p.get("taxable_disability_income")) > 0:
        return "disabled"
    return None

def pick_box(status, tp, sp, lived_apart_all_year):
    if status in ("single", "hoh", "qss"):
        return {"65": "1", "disabled": "2"}.get(tp)
    if status == "mfs":
        if not lived_apart_all_year:
            return None
        return {"65": "8", "disabled": "9"}.get(tp)
    if status == "mfj":
        s = sorted(x for x in (tp, sp) if x)
        if s == ["65", "65"]: return "3"
        if s == ["disabled", "disabled"]: return "5"
        if s == ["65", "disabled"]: return "6"
        if s == ["disabled"]:
            return "4"
        if s == ["65"]:
            return "7"
    return None

def run(facts, tax_year):
    """facts: filing_status, lived_apart_all_year (MFS), agi (Form 1040 line 11a), tax_line_18,
    schedule_3_lines_1_2_6l, nontaxable_social_security (13a: line 6a - 6b), other_nontaxable_pensions (13b),
    people {taxpayer|spouse: {date_of_birth, retired_permanently_totally_disabled (bool), taxable_disability_income,
    reached_mandatory_retirement_age (bool), physician_statement (bool)}}."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    ppl = facts.get("people") or {}
    status = facts["filing_status"]
    st = {k: status_of(ppl.get(k), c) for k in ("taxpayer", "spouse")}
    for k, p in ppl.items():
        if st[k] == "disabled":
            if p.get("reached_mandatory_retirement_age") is None:
                gaps.append({"gap_id": f"{k}_mandatory_retirement", "question": f"On January 1, {tax_year}, had the {k} reached the age at which the employer would have required retirement? Disability pay after that age doesn't count."})
            elif p["reached_mandatory_retirement_age"]:
                st[k] = None
            if st[k] and p.get("physician_statement") is None:
                gaps.append({"gap_id": f"{k}_physician", "question": f"Do you have a physician's statement (or VA Form 21-0172) certifying the {k}'s permanent and total disability? You keep it; it isn't filed."})
    box = pick_box(status, st["taxpayer"], st["spouse"] if status == "mfj" else None, facts.get("lived_apart_all_year"))
    out = {"skill": "schedule-r", "tax_year": tax_year, "rules_status": c["status"], "box": box, "lines": {},
           "gives_lines": {"schedule_3.elderly_disabled_credit": 0}, "out_of_scope": oos, "open_items": gaps}
    if box is None:
        return {**out, "required": False, "ready": not gaps}
    L = {"10": c["line_10"]["value"][box]}
    dis = lambda k: dollars((ppl.get(k) or {}).get("taxable_disability_income")) if st[k] == "disabled" else 0
    if box in ("2", "9"): L["11"] = dis("taxpayer")
    elif box == "4": L["11"] = dis("taxpayer") + dis("spouse")
    elif box == "5": L["11"] = dis("taxpayer") + dis("spouse")
    elif box == "6": L["11"] = c["box_6_line_11_add"]["value"] + dis("taxpayer") + dis("spouse")
    L["12"] = min(L["10"], L["11"]) if "11" in L else L["10"]
    L["13a"] = dollars(facts.get("nontaxable_social_security"))
    L["13b"] = dollars(facts.get("other_nontaxable_pensions"))
    L["13c"] = L["13a"] + L["13b"]
    L["14"] = dollars(facts.get("agi"))
    L["15"] = c["line_15"]["value"][box]
    L["16"] = max(0, L["14"] - L["15"])
    L["17"] = dollars(Decimal(L["16"]) / 2)
    L["18"] = L["13c"] + L["17"]
    L["19"] = max(0, L["12"] - L["18"])
    L["20"] = dollars(Decimal(L["19"]) * Decimal(c["rate"]["value"]))
    L["21"] = max(0, dollars(facts.get("tax_line_18")) - dollars(facts.get("schedule_3_lines_1_2_6l")))
    L["22"] = min(L["20"], L["21"]) if L["19"] else 0
    out["lines"] = L
    out["gives_lines"] = {"schedule_3.elderly_disabled_credit": L["22"]}
    return {**out, "required": bool(L["22"]), "ready": not gaps}
