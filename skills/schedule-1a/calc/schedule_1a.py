"""Schedule 1-A (additional deductions, Form 1040 line 13b): tips, overtime, car loan
interest, and the enhanced deduction for seniors. Rules per year in rules/{year}/."""
from datetime import date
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

def _phase(amount, magi, part, k):
    over = magi - part["threshold"][k]
    if over <= 0:
        return amount
    steps = math.floor(over / 1000) if part["round"] == "down" else math.ceil(over / 1000)
    return max(0, amount - steps * part["per_1000_over"])

def run(facts, tax_year):
    """facts: filing_status, agi (1040 line 11b), magi_addbacks (Schedule 1-A lines 2a-2d),
    qualified_tips (employee + business, already limited to the business's net profit), tips_occupation_listed (bool),
    qualified_overtime (the premium part only), car_loan_interest (qualified, personal use, new vehicle, US assembly),
    taxpayer_dob, spouse_dob, taxpayer_has_ssn, spouse_has_ssn (default True)."""
    c = load_rules(tax_year)
    st = facts["filing_status"]; k = "mfj" if st == "mfj" else "other"
    oos, gaps, notes = [], [], []
    L = {"1": dollars(facts.get("agi")), "2e": dollars(facts.get("magi_addbacks"))}
    L["3"] = L["1"] + L["2e"]
    magi = L["3"]
    tips, ot, car = dollars(facts.get("qualified_tips")), dollars(facts.get("qualified_overtime")), dollars(facts.get("car_loan_interest"))
    if st == "mfs":
        for name, amt in (("tips", tips), ("overtime", ot)):
            if amt: notes.append(f"No {name} deduction: married filing separately can't claim it.")
        tips = ot = 0
    if tips and not facts.get("tips_occupation_listed"):
        gaps.append({"gap_id": "tips_occupation", "question": "Is the job where you earned tips on the IRS list of occupations that customarily receive tips (IRS.gov/TippedOccupations)?"}); tips = 0
    L["7"] = min(tips, c["tips"]["cap"]);              L["13"] = _phase(L["7"], magi, c["tips"], k)
    L["15"] = min(ot, c["overtime"]["cap"][k]);       L["21"] = _phase(L["15"], magi, c["overtime"], k)
    L["24"] = min(car, c["car_loan_interest"]["cap"]); L["30"] = _phase(L["24"], magi, c["car_loan_interest"], k)
    s = c["seniors"]
    over = magi - s["threshold"][k]
    L["35"] = s["amount"] if over <= 0 else max(0, s["amount"] - dollars(Decimal(over) * Decimal(s["rate"])))
    cutoff = date.fromisoformat(s["born_before"])
    def qualifies(dob, ssn):
        return bool(dob) and date.fromisoformat(dob) < cutoff and ssn is not False
    L["36a"] = L["35"] if st != "mfs" and qualifies(facts.get("taxpayer_dob"), facts.get("taxpayer_has_ssn")) else 0
    L["36b"] = L["35"] if st == "mfj" and qualifies(facts.get("spouse_dob"), facts.get("spouse_has_ssn")) else 0
    if st == "mfs" and qualifies(facts.get("taxpayer_dob"), facts.get("taxpayer_has_ssn")):
        notes.append("No senior deduction: married filing separately can't claim it.")
    L["37"] = L["36a"] + L["36b"]
    L["38"] = L["13"] + L["21"] + L["30"] + L["37"]
    return {"skill": "schedule-1a", "tax_year": tax_year, "rules_status": c["status"], "required": L["38"] > 0, "lines": L,
            "gives_lines": {"form_1040.additional_deductions_schedule_1a": L["38"]}, "notes": notes,
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
