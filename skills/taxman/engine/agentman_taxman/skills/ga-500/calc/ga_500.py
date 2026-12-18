"""Georgia Form 500 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Georgia starts from federal AGI (line 8), applies Schedule 1 (other states' bond interest added; the retirement income
exclusion, taxable Social Security, Path2College contributions and U.S. obligation interest subtracted), then the
standard deduction or Georgia itemized deductions (federal Schedule A less other states' income taxes), $4,000 per
dependent, and the 5.19% tax. Credits: low income, other states' tax (worksheet; New York's figures from a New York
nonresident return prepared here), the eligible itemizer credit, and the child and dependent care credit (IND-CR 202).
Amounts and sources: rules/2025/constants.json.
"""
import importlib.util, os
from datetime import date
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "ga-500"
STATUS = {"single": "A", "mfj": "B", "mfs": "C", "hoh": "D", "qss": "D"}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Georgia")


def _age(facts, p, Y):
    dob = facts.get(f"{p}_date_of_birth")
    if not dob:
        return None
    b = date.fromisoformat(dob)
    return Y - b.year


def retirement_exclusion(facts, fed, ga, c, Y):
    """Schedule 1 page 2, by person 62 or older at year end: earned income up to $5,000 plus unearned income
    (interest, dividends, gains, other income, taxable IRA payouts and pensions, rents), at most $35,000 (62-64) or
    $65,000 (65 and older). Joint interest, dividends and gains split half to each spouse."""
    re = c["retirement_exclusion"]["value"]
    status = facts.get("filing_status", "single")
    people = ("taxpayer", "spouse") if status == "mfj" else ("taxpayer",)
    F = fed["lines"]; s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    share = Decimal("0.5") if status == "mfj" else Decimal(1)
    out = {}
    for p in people:
        age = _age(facts, p, Y)
        disabled = (ga.get("disabled") or {}).get(p)
        if age is None or (age < 62 and not disabled):
            continue
        given = (ga.get("retirement_income") or {}).get(p)
        S = {}
        S["1"] = sum(dollars(w.get("box1")) for w in facts.get("w2s") or [] if w.get("person", "taxpayer") == p)
        S["2"] = dollars((ga.get("other_earned_income") or {}).get(p))
        S["3"] = S["1"] + S["2"]
        S["4"] = re["earned_max"]
        S["5"] = max(0, min(S["3"], S["4"]))
        S["6"] = dollars(D(dollars(F.get("2b"))) * share)
        S["7"] = dollars(D(dollars(F.get("3b"))) * share)
        S["9"] = dollars(D(dollars(F.get("7a", F.get("7")))) * share)
        S["11"] = sum(dollars(r.get("box2a_taxable", r.get("box1_gross"))) for r in facts.get("forms_1099r") or [] if r.get("owner", "taxpayer") == p and r.get("ira_sep_simple"))
        S["12"] = sum(dollars(r.get("box2a_taxable", r.get("box1_gross"))) for r in facts.get("forms_1099r") or [] if r.get("owner", "taxpayer") == p and not r.get("ira_sep_simple"))
        S["13"] = dollars(D(dollars(s1.get("5"))) * share)
        if given is not None:
            S = {**{k: 0 for k in S}, "5": 0, "4": re["earned_max"], "14": dollars(given)}
        S["14"] = S.get("14", max(0, sum(S.get(k, 0) for k in ("6", "7", "8", "9", "10", "11", "12", "13"))))
        S["15"] = S["5"] + S["14"]
        S["16"] = re["age_65"] if age >= 65 else re["age_62"]
        S["17"] = min(S["15"], S["16"])
        S["age"] = age
        out[p] = S
    return out


def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    ga = facts.get("georgia") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    open_items, oos, notes = [], [], []
    if ga.get("residency", "full_year") != "full_year":
        oos.append({"item": "ga_schedule_3", "why": "Part-year residents and nonresidents (Form 500 Schedule 3). Not built."})
    for k, why in (("partnerships", "Pass-through entity income and Georgia K-1 items."),
                   ("military_retirement", "Military retirement income exclusion (Schedule 1 page 3)."),
                   ("series_100_credits", "Series 100 credits (Schedule 2): the return must be filed electronically."),
                   ("net_operating_loss", "Georgia net operating loss (Line 15b, Schedule 4).")):
        if ga.get(k) or facts.get(k):
            oos.append({"item": f"ga_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "ga_depreciation", "why": "Assets placed in service in 2025: Georgia doesn't follow federal bonus depreciation (Schedule 1 Lines 3 and 11, Form 4562). Not built."})

    L, S1 = {}, {}
    L["4"], L["5"] = 1, STATUS.get(status, "A")
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent", True)]
    L["7a"], L["7b"] = len(deps), int(ga.get("unborn_dependents") or 0)
    L["7c"] = L["7a"] + L["7b"]
    L["8"] = dollars(F.get("11b", F.get("11a")))

    # ---- Schedule 1
    exempt = dollars(F.get("2a"))
    if exempt and ga.get("tax_exempt_interest_from_georgia") is None:
        open_items.append({"gap_id": "ga_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Georgia state or local bonds? Georgia taxes the rest."})
    S1["1"] = max(0, exempt - dollars(ga.get("tax_exempt_interest_from_georgia")))
    S1["6"] = S1["1"]
    R = retirement_exclusion(facts, fed, ga, c, Y)
    S1["7a"] = R["taxpayer"]["17"] if "taxpayer" in R else 0
    S1["7d"] = R["spouse"]["17"] if "spouse" in R else 0
    S1["8"] = dollars(F.get("6b"))
    lim = c["path2college_limit"]["value"]["mfj" if status == "mfj" else "other"]
    by_b = {}
    for x in ga.get("path2college_contributions") or []:
        by_b[x.get("beneficiary", "")] = by_b.get(x.get("beneficiary", ""), 0) + dollars(x.get("amount"))
    S1["9"] = sum(min(lim, v) for v in by_b.values())
    S1["10"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(ga.get("us_obligation_fund_dividends"))
    S1["13"] = S1["7a"] + S1["7d"] + S1["8"] + S1["9"] + S1["10"]
    S1["14"] = S1["6"] - S1["13"]
    L["9"] = S1["14"]
    L["10"] = L["8"] + L["9"]

    # ---- deductions
    sa = FM.get("schedule_a")
    itemized = bool(sa)
    if itemized:
        salt_total, salt_allowed = dollars(sa.get("5d")), dollars(sa.get("5e"))
        other = dollars(ga.get("other_state_income_taxes_on_schedule_a"))
        elsewhere = ga.get("other_states") or any(str(w.get("box15_state") or "GA").upper() != "GA" for w in facts.get("w2s") or [])
        if ga.get("other_state_income_taxes_on_schedule_a") is None and dollars(sa.get("5a")) and elsewhere:
            open_items.append({"gap_id": "ga_other_state_taxes", "question": "Of the state income tax on your Schedule A, how much was paid to states other than Georgia?"})
        L["12a"] = dollars(F.get("12e", F.get("12"))) or dollars(sa.get("17"))
        L["12b"] = dollars(D(other) / D(salt_total) * D(min(salt_total, salt_allowed))) if salt_total and other else 0
        L["12c"] = L["12a"] - L["12b"]
        L["11"] = 0
        ded = L["12c"]
    else:
        L["11"] = c["standard_deduction"]["value"].get(status, 12000)
        ded = L["11"]
    L["13"] = L["10"] - ded
    L["14_count"] = L["7c"]
    L["14"] = L["7c"] * c["dependent_exemption"]["value"]
    L["15a"] = L["13"] - L["14"]
    L["15b"] = 0
    L["15c"] = max(0, L["15a"] - L["15b"])
    L["16"] = dollars(D(L["15c"]) * D(c["tax_rate"]["value"]))

    # ---- credits
    lic = c["low_income_credit"]["value"]
    claimed = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))
    people = ("taxpayer", "spouse") if status == "mfj" else ("taxpayer",)
    L["17a"] = L["17b"] = L["17c"] = 0
    if L["8"] < lic["agi_limit"] and not claimed:
        older = sum(1 for p in people if (_age(facts, p, Y) or 0) >= 65)
        L["17a"] = len(people) + len(deps) + older
        L["17b"] = next(v for top, v in lic["rows"] if L["8"] <= top)
        L["17c"] = L["17a"] * L["17b"]
    OS = other_state_credit(ga, c, L, ded, others, notes)
    L["18"] = OS["11"] if OS else 0
    L["19"] = c["itemizer_credit"]["value"] * len(people) if itemized else 0
    f2441 = FM.get("form_2441") or {}
    cr202 = dollars(D(dollars(f2441.get("11"))) * D(c["child_care_rate"]["value"])) if f2441 else 0
    L["20"] = cr202
    L["21"] = 0
    # credits in order, each limited to the tax left (Line 22 cannot exceed Line 16)
    left = L["16"]
    for k in ("17c", "18", "19", "20", "21"):
        L[k] = min(L[k], left); left -= L[k]
    if cr202 > L["20"]:
        notes.append(f"Child and dependent care credit (IND-CR 202): ${cr202:,}, of which ${L['20']:,} is used; the rest isn't refundable or carried forward.")
    L["22"] = L["17c"] + L["18"] + L["19"] + L["20"] + L["21"]
    L["23"] = max(0, L["16"] - L["22"])

    # ---- payments
    wit = [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "GA"]
    L["24"] = dollars(ga["withholding"]) if ga.get("withholding") is not None else sum(dollars(w.get("box17_state_tax")) for w in wit)
    if any(not w.get("box15_state") for w in facts.get("w2s") or []) and ga.get("withholding") is None:
        open_items.append({"gap_id": "ga_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["25"] = dollars(ga.get("other_withholding"))
    L["26"] = dollars(ga.get("estimated_payments"))
    L["27"] = 0
    L["28"] = L["24"] + L["25"] + L["26"] + L["27"]
    L["29"] = max(0, L["23"] - L["28"])
    L["30"] = max(0, L["28"] - L["23"])
    L["31"] = min(dollars(ga.get("apply_to_next_year")), L["30"])
    L["45"] = L["29"]
    L["46"] = L["30"] - L["31"]

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "schedule_1": S1 if (S1["6"] or S1["13"]) else None,
            "retirement_exclusion": R or None, "other_state_credit": OS, "itemized": itemized, "ind_cr_202": cr202 or None,
            "federal_child_care_credit": dollars(f2441.get("11")) if f2441 else 0,
            "dependents": deps, "ga_withholding": wit, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"georgia_agi": L["10"], "taxable_income": L["15c"], "tax": L["16"], "credits": L["22"], "payments": L["28"],
                        "refund": L["46"], "amount_owed": L["45"]}}


def other_state_credit(ga, c, L, ded, others, notes):
    """IT-511 Worksheet for Other State(s) Tax Credit, full-year residents: the other state's AGI less its share of the
    Georgia deductions and dependent exemptions, taxed at 5.19%, at most the other state's tax."""
    states = list(ga.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"]})
        notes.append(f"Other state's tax credit uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    if not states:
        return None
    W = {"states": [str(s.get("state")).upper() for s in states]}
    W["1"] = sum(dollars(s.get("income")) for s in states)
    W["2"] = L["10"]
    W["3"] = min(Decimal(1), D(W["1"]) / D(W["2"])) if W["2"] > 0 else Decimal(1)
    W["4"], W["5"] = ded, L["14"]
    W["6"] = W["4"] + W["5"]
    W["7"] = dollars(D(W["6"]) * W["3"])
    W["8"] = max(0, W["1"] - W["7"])
    W["9"] = dollars(D(W["8"]) * D(c["tax_rate"]["value"]))
    W["10"] = sum(dollars(s.get("tax")) for s in states)
    W["11"] = min(W["9"], W["10"])
    return W


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = ["Form 500 pages 1-5"]
    if r.get("schedule_1"):
        att.append("Schedule 1" + (" with page 2 (retirement income exclusion)" if r.get("retirement_exclusion") else ""))
    if r.get("ind_cr_202"):
        att.append("Form IND-CR 202 and the IND-CR Summary Worksheet")
    if r.get("itemized"):
        att.append("federal Schedule A")
    if r.get("other_state_credit"):
        att.append("a copy of the other state's return")
    if L["24"]:
        att.append("your W-2s and 1099s with Georgia withholding")
    if L["10"] != L["8"] or r.get("ind_cr_202"):
        att.append("federal Form 1040 pages 1-2")
    return ["Sign page 5 (both spouses on a joint return).", "Include: " + ", ".join(att) + ".",
            "Mail to " + (m["payment"] + f" with your payment of ${L['45']:,} (or pay at gtc.dor.ga.gov)" if L["45"] else m["refund"]) + "."]
