"""Schedule 1 line 11 (educator expenses) and line 21 (student loan interest, 2025 worksheet).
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

def educator(people, c):
    """people {taxpayer|spouse: {eligible_educator (K-12, 900+ hours), expenses (after reductions for nontaxable
    savings bond interest, 529/Coverdell amounts and reimbursements not in W-2 box 1)}}."""
    lim = c["educator_limit_per_person"]["value"]
    return {k: min(lim, max(0, dollars(p.get("expenses")))) for k, p in (people or {}).items() if p and p.get("eligible_educator")}

def student_loan(facts, c, line11):
    """Worksheet: line 2 = Form 1040 line 9; line 3 = Schedule 1 lines 11-20, 23, 25."""
    st = facts["filing_status"]
    paid = dollars(facts.get("student_loan_interest"))
    if not paid:
        return {}, []
    if st == "mfs":
        return {"note": "Married filing separately can't take the student loan interest deduction."}, []
    if facts.get("claimed_as_dependent"):
        return {"note": "Someone who can be claimed as a dependent can't take the student loan interest deduction."}, []
    if facts.get("foreign_or_pr_exclusion"):
        return {}, [{"item": "student_loan_pub_970", "why": "With Form 2555, 4563 or a Puerto Rico exclusion, MAGI comes from Pub. 970, not the worksheet. Not built."}]
    W = {"1": min(paid, c["student_loan_max"]["value"]), "2": dollars(facts.get("total_income"))}
    W["3"] = line11 + dollars(facts.get("schedule_1_other_adjustments"))
    W["4"] = W["2"] - W["3"]
    W["5"] = c["student_loan_phaseout_start"]["value"][st]
    if W["4"] > W["5"]:
        W["6"] = W["4"] - W["5"]
        r = min(Decimal(1), (Decimal(W["6"]) / c["student_loan_divisor"]["value"][st]).quantize(Decimal(1).scaleb(-c["ratio_places"]["value"]), rounding=ROUND_HALF_UP))
        W["7"] = f"{r:.3f}"
        W["8"] = dollars(Decimal(W["1"]) * r)
    else:
        W["8"] = 0
    W["9"] = W["1"] - W["8"]
    return W, []

def run(facts, tax_year):
    """facts: filing_status, educators {person: {eligible_educator, expenses}}, student_loan_interest (1098-E box 1, paid in 2025,
    on loans for you, your spouse or a dependent), claimed_as_dependent, foreign_or_pr_exclusion,
    total_income (Form 1040 line 9), schedule_1_other_adjustments (Schedule 1 lines 12-20, 23, 25 already figured)."""
    c = load_rules(tax_year)
    ed = educator(facts.get("educators"), c)
    line11 = sum(ed.values())
    W, oos = student_loan(facts, c, line11)
    line21 = W.get("9", 0)
    return {"skill": "education-adjustments", "tax_year": tax_year, "rules_status": c["status"], "required": bool(line11 or line21),
            "lines": {"11": line11, "21": line21}, "educators": ed, "student_loan_worksheet": W,
            "gives_lines": {"schedule_1.educator_expenses": line11, "schedule_1.student_loan_interest": line21},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
