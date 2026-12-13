"""Schedule H (2025): household employment taxes. Part I social security, Medicare and income tax withheld; Part II FUTA
(Section A, or Section B with Worksheets 1 and 2); Part III total to Schedule 2 line 9. Rules per year in rules/{year}/."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

def D(x):
    return Decimal(str(x or 0))

def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

FAMILY = ("spouse", "child_under_21", "parent")

def _ss_counts(e):
    """Whether an employee's cash wages count for social security and Medicare (line A and Part I)."""
    rel = e.get("relationship")
    if rel in ("spouse", "child_under_21"):
        return False
    if rel == "parent":
        return bool(e.get("parent_exception"))   # cares for your child under 18 (or needing care) and you're divorced/widowed/spouse can't care
    if e.get("under_18"):
        return bool(e.get("household_work_principal_occupation")) and not e.get("student")
    return True

def run(facts, tax_year):
    """facts: employees [{name, relationship (spouse|child_under_21|parent|other), parent_exception, under_18, student,
    household_work_principal_occupation, cash_wages (2025 total, cash only: check, money order...), quarterly_cash_wages [q1..q4],
    federal_income_tax_withheld, state (two-letter), agency_or_contractor}],
    quarter_2024_over_1000 (bool: total cash wages of $1,000+ to household employees in any 2024 quarter, family excluded),
    states [{state, contributions_paid_by_due (paid by April 15, 2026), contributions_paid_late, experience_rate, rate_period,
             state_taxable_wages}], all_futa_wages_state_taxable (line 12), has_ein, files_form_1040 (default True)."""
    c = load_rules(tax_year)
    R = c["rates"]
    oos, gaps, notes = [], [], []
    emps = [e for e in (facts.get("employees") or []) if not e.get("agency_or_contractor")]
    for e in facts.get("employees") or []:
        if e.get("agency_or_contractor"):
            notes.append({"item": f"sch_h_{e.get('name')}_not_employee", "note": f"{e.get('name')}: a worker supplied and controlled by an agency, or a self-employed worker with their own business, isn't your household employee."})
    if not facts.get("files_form_1040", True):
        oos.append({"item": "sch_h_part_iv", "why": "Filing Schedule H by itself (Part IV) isn't built."})
    wage = lambda e: dollars(e.get("cash_wages")) if e.get("cash_wages") is not None else sum(dollars(q) for q in e.get("quarterly_cash_wages") or [])
    # Line A: any one counted employee paid $2,800 or more in cash
    ss_emps = [e for e in emps if _ss_counts(e) and wage(e) >= c["cash_wage_threshold"]["value"]]
    A = bool(ss_emps)
    fit = sum(dollars(e.get("federal_income_tax_withheld")) for e in emps)
    B = fit > 0
    # Line C / 9: $1,000 in any calendar quarter of 2024 or 2025, spouse, child under 21 and parent excluded
    futa_emps = [e for e in emps if e.get("relationship") not in FAMILY]
    q = [0, 0, 0, 0]
    missing_q = False
    for e in futa_emps:
        qs = e.get("quarterly_cash_wages")
        if qs:
            for i, v in enumerate(qs[:4]):
                q[i] += dollars(v)
        elif wage(e):
            missing_q = True
    tot_futa = sum(wage(e) for e in futa_emps)
    if missing_q and max(q) < c["futa_quarter_threshold"]["value"] <= tot_futa and not facts.get("quarter_2024_over_1000"):
        gaps.append({"gap_id": "sch_h_quarters", "question": f"How much cash did you pay your household employees in each quarter of {tax_year} (Jan-Mar, Apr-Jun, Jul-Sep, Oct-Dec)? FUTA applies if any quarter reached $1,000."})
    C = max(q) >= c["futa_quarter_threshold"]["value"] or bool(facts.get("quarter_2024_over_1000")) or (missing_q and tot_futa >= 4 * c["futa_quarter_threshold"]["value"])
    for e in emps:
        if e.get("relationship") == "parent" and e.get("parent_exception") is None and wage(e) >= c["cash_wage_threshold"]["value"]:
            gaps.append({"gap_id": f"sch_h_{e.get('name')}_parent", "question": f"Does {e.get('name')} (your parent) care for your child who is under 18 or needs adult care, while you are divorced and not remarried, widowed, or married to a spouse who can't provide that care? Only then do their wages count for social security and Medicare."})
        if e.get("under_18") and e.get("household_work_principal_occupation") is None and wage(e) >= c["cash_wage_threshold"]["value"]:
            gaps.append({"gap_id": f"sch_h_{e.get('name')}_under_18", "question": f"{e.get('name')} was under 18 in {tax_year}. Is household work their main occupation (not a student)? If not, their wages don't count for social security and Medicare."})
    L = {"A": A, "B": B if not A else None, "C": C if not (A or B) else None}
    if not (A or B or C):
        return _out(c, tax_year, False, L, oos, gaps, notes)
    if not facts.get("has_ein", True):
        gaps.append({"gap_id": "sch_h_ein", "question": "Schedule H needs an employer identification number (EIN), not your SSN. Do you have one? You can get one at IRS.gov/EIN."})
    # Part I
    if A:
        L["1"] = sum(min(wage(e), c["social_security_wage_base"]["value"]) for e in ss_emps)
        L["2"] = dollars(D(L["1"]) * D(R["social_security"]))
        L["3"] = sum(wage(e) for e in ss_emps)
        L["4"] = dollars(D(L["3"]) * D(R["medicare"]))
        L["5"] = sum(max(0, wage(e) - c["additional_medicare_wage_threshold"]["value"]) for e in ss_emps)
        L["6"] = dollars(D(L["5"]) * D(R["additional_medicare"]))
    else:
        for k in ("1", "2", "3", "4", "5", "6"):
            L[k] = 0
    L["7"] = fit if (A or B) else 0
    L["8"] = L["2"] + L["4"] + L["6"] + L["7"]
    L["9"] = C
    L["25"] = L["8"] if (A or B) else 0
    futa = 0
    if C:
        fw = sum(min(wage(e), c["futa_wage_base"]["value"]) for e in futa_emps)
        sts = facts.get("states") or []
        st_names = sorted({s.get("state") for s in sts if s.get("state")} | {e.get("state") for e in futa_emps if e.get("state")})
        if not sts:
            gaps.append({"gap_id": "sch_h_state", "question": f"Which state did you pay unemployment contributions to for your household employee, how much, and was it all paid by April 15, {tax_year + 1}?"})
        L["10"] = len(st_names) == 1 and not any(s in c["credit_reduction"]["value"] for s in st_names)
        L["11"] = all(not dollars(s.get("contributions_paid_late")) and s.get("paid_all_by_due", True) for s in sts) if sts else None
        L["12"] = facts.get("all_futa_wages_state_taxable", True)
        if L["10"] and L["11"] and L["12"]:
            L["13"] = st_names[0]
            L["14"] = sum(dollars(s.get("contributions_paid_by_due")) for s in sts)
            L["15"] = fw
            L["16"] = dollars(D(fw) * D(R["futa_net"]))
            futa = L["16"]
        else:
            rows = []
            for s in sts:
                b = dollars(s.get("state_taxable_wages", fw if len(sts) == 1 else 0))
                d = D(s.get("experience_rate", R["futa_max_credit"]))
                row = {"a": s.get("state"), "b": b, "c": s.get("rate_period"), "d": str(d)}
                if d < D(R["futa_max_credit"]):
                    row["e"] = dollars(D(b) * D(R["futa_max_credit"]))
                    row["f"] = dollars(D(b) * d)
                    row["g"] = max(0, row["e"] - row["f"])
                row["h"] = dollars(s.get("contributions_paid_by_due"))
                rows.append(row)
            if len(sts) > 1 and not all(s.get("state_taxable_wages") is not None for s in sts):
                gaps.append({"gap_id": "sch_h_state_wages", "question": "For each state, what were the wages taxable under that state's unemployment law?"})
            L["17"] = rows
            L["18"] = {"g": sum(r.get("g", 0) for r in rows), "h": sum(r["h"] for r in rows)}
            L["19"] = L["18"]["g"] + L["18"]["h"]
            L["20"] = fw
            L["21"] = dollars(D(fw) * D(R["futa_gross"]))
            L["22"] = dollars(D(fw) * D(R["futa_max_credit"]))
            line23 = min(L["19"], L["22"])
            late = sum(dollars(s.get("contributions_paid_late")) for s in sts)
            cr_states = [s for s in sts if s.get("state") in c["credit_reduction"]["value"]]
            W = {}
            if late:
                W1 = {1: L["22"], 2: L["19"]}
                W1[3] = max(0, W1[1] - W1[2]); W1[4] = late; W1[5] = min(W1[3], W1[4])
                W1[6] = dollars(D(W1[5]) * D(R["late_credit_share"])); W1[7] = W1[2] + W1[6]; W1[8] = min(W1[1], W1[7])
                W["worksheet_1"] = W1
                line23 = W1[8]
            if cr_states:
                W2 = {1: line23, 2: fw}
                W2[3] = [{"state": s["state"], "futa_wages": dollars(s.get("state_taxable_wages", fw if len(sts) == 1 else 0)),
                          "rate": c["credit_reduction"]["value"][s["state"]]} for s in cr_states]
                for r in W2[3]:
                    r["reduction"] = dollars(D(r["futa_wages"]) * D(r["rate"]))
                W2[4] = sum(r["reduction"] for r in W2[3]); W2[5] = max(0, W2[1] - W2[4])
                W["worksheet_2"] = W2
                line23 = W2[5]
            L["23"] = line23
            L["23_box"] = bool(late or cr_states)
            L["24"] = L["21"] - L["23"]
            if W:
                L["worksheets"] = W
            futa = L["24"]
    L["26"] = futa + L["25"]
    if A or B:
        w2_due = {2025: "February 2, 2026", 2026: "February 1, 2027"}.get(tax_year, f"January 31, {tax_year + 1}")   # January 31, moved to the next business day
        notes.append({"item": "sch_h_w2", "note": f"File Form W-2 (Copy A with Form W-3, 'Hshld. emp.' box checked) with the SSA and give copies to each household employee by {w2_due}."})
    if L["26"]:
        notes.append({"item": "sch_h_estimated_tax", "note": "Schedule H tax is paid with your return. To avoid an underpayment penalty, cover it with more withholding (new Form W-4) or estimated payments."})
    return _out(c, tax_year, True, L, oos, gaps, notes)

def _out(c, tax_year, required, L, oos, gaps, notes):
    total = L.get("26", 0)
    return {"skill": "schedule-h", "tax_year": tax_year, "rules_status": c["status"], "required": required, "lines": L,
            "gives_lines": {"schedule_2.household_employment_taxes": total},
            "out_of_scope": oos, "open_items": gaps + notes, "ready": not oos and not gaps}
