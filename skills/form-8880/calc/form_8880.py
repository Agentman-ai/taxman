"""Form 8880 (2025): credit for qualified retirement savings contributions (saver's credit), to Schedule 3 line 4."""
from datetime import date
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

def rate(agi, st, c):
    col = {"mfj": 1, "hoh": 2}.get(st, 3)
    for row in c["rate_table"]["rows"]:
        if agi <= row[0]:
            return Decimal(row[col])
    return Decimal(c["rate_table"]["above_last"])

def person_ok(p, c):
    """Caution box: born after Jan 1, 2008, claimed as a dependent, or a student (full-time 5+ months). Returns (ok, why, gaps)."""
    who = p.get("who", "taxpayer")
    if p.get("date_of_birth") and date.fromisoformat(p["date_of_birth"]) > date.fromisoformat(c["born_after"]):
        return False, f"The {who} was born after January 1, 2008.", []
    if p.get("claimed_as_dependent"):
        return False, f"The {who} is claimed as a dependent on someone else's {c['tax_year']} return.", []
    if p.get("student"):
        return False, f"The {who} was a student (full-time for part of 5 or more months of {c['tax_year']}).", []
    gaps = []
    if p.get("student") is None:
        gaps.append({"gap_id": f"student_{who}", "question": f"Was the {who} enrolled full-time at a school (or in a full-time on-farm training course) during any part of 5 or more months of {c['tax_year']}?"})
    if not p.get("date_of_birth"):
        gaps.append({"gap_id": f"dob_{who}", "question": f"What is the {who}'s date of birth?"})
    return True, None, gaps

def run(facts, tax_year):
    """facts: filing_status, agi (1040 line 11a), tax_line_18, schedule_3_lines_1_3_6d_6l, foreign_exclusions (bool),
    people: [{who: taxpayer|spouse, date_of_birth, claimed_as_dependent, student,
              ira_and_able_contributions (line 1, no rollovers), elective_deferrals (line 2: 401(k)/403(b)/457(b)/TSP incl. Roth,
              voluntary employee contributions, 501(c)(18)(D)), distributions (line 4, already excluding rollovers, loans,
              returned excess, 404(k) dividends, military plan, in-plan Roth rollovers, inherited IRA, IRA contributions returned by due date)}]"""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    people = [p for p in (facts.get("people") or []) if st == "mfj" or p.get("who", "taxpayer") == "taxpayer"]
    oos, gaps = [], []
    if facts.get("foreign_exclusions"):
        oos.append({"item": "form_8880_line_8_exclusions", "why": "AGI with foreign earned income or territory exclusions added back (line 8 footnote) is not built."})
    cols, why = {}, {}
    joint_dist = sum(dollars(p.get("distributions")) for p in people) if st == "mfj" else None
    for p in people:
        who = p.get("who", "taxpayer")
        ok, reason, g = person_ok(p, c)
        gaps += g
        l1, l2 = dollars(p.get("ira_and_able_contributions")), dollars(p.get("elective_deferrals"))
        l4 = joint_dist if st == "mfj" else dollars(p.get("distributions"))
        col = {"1": l1, "2": l2, "3": l1 + l2, "4": l4}
        col["5"] = max(0, col["3"] - col["4"])
        col["6"] = min(col["5"], c["per_person_cap"]) if ok else 0
        if not ok:
            why[who] = reason
        cols[who] = col
    L = {"columns": cols, "not_eligible": why}
    L["7"] = sum(col["6"] for col in cols.values())
    L["8"] = dollars(facts.get("agi"))
    d = rate(L["8"], st, c)
    L["9"] = str(d)
    L["10"] = dollars(Decimal(L["7"]) * d)
    W = {"1": dollars(facts.get("tax_line_18")), "2": dollars(facts.get("schedule_3_lines_1_3_6d_6l"))}
    W["3"] = max(0, W["1"] - W["2"])
    L["credit_limit_worksheet"] = W
    L["11"] = W["3"]
    L["12"] = min(L["10"], L["11"]) if L["7"] and d else 0
    return {"skill": "form-8880", "tax_year": tax_year, "rules_status": c["status"], "required": L["12"] > 0, "lines": L,
            "gives_lines": {"schedule_3.retirement_savings_credit": L["12"]},
            "out_of_scope": oos, "open_items": gaps if L["7"] else [], "ready": not oos and not (gaps if L["7"] else [])}
