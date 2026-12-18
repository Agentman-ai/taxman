"""North Carolina Form D-400 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

North Carolina starts from federal AGI (line 6), adds and deducts the Schedule S items (other states' bond interest
added; state refunds, U.S. obligation interest, taxable Social Security, Bailey and uniformed services retirement
deducted), takes the child deduction and the larger of the standard deduction and North Carolina itemized deductions
(Schedule A: mortgage interest and property tax up to $20,000, charitable gifts, medical costs above 7.5% of AGI), and
taxes the rest at 4.25%. D-400TC gives the credit for tax paid to another state (New York's figures from a New York
nonresident return prepared here). Consumer use tax, withholding, refund. Amounts and sources: rules/2025/constants.json.
"""
import importlib.util, os
from decimal import Decimal, ROUND_HALF_UP

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "nc-d400"
STATUS_NUM = {"single": 1, "mfj": 2, "mfs": 3, "hoh": 4, "qss": 5}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="North Carolina")


def child_deduction_each(status, agi, c):
    t = c["child_deduction"]["value"]
    rows = t["mfj"] if status in ("mfj", "qss") else (t["hoh"] if status == "hoh" else t["single"])
    for top, v in rows:
        if top is None or agi <= top:
            return v


def use_tax_table(x, c):
    t = c["use_tax_table"]["value"]
    for top, amt in t["rows"]:
        if x < top:
            return amt
    return dollars(D(x) * D(t["over_rate"]))


def schedule_a(facts, fed, c, agi):
    """North Carolina itemized deductions, from the federal Schedule A amounts (or the itemized facts when the federal
    return takes the standard deduction)."""
    sa = (fed.get("forms") or {}).get("schedule_a")
    it = facts.get("itemized_facts") or {}
    nc = facts.get("north_carolina") or {}
    A = {}
    if sa:
        A["1"] = dollars(sa.get("8e") or sa.get("8a")) + dollars(sa.get("8b")) + dollars(sa.get("8c")) if not sa.get("10") else dollars(sa.get("10"))
        A["2"] = dollars(sa.get("5b"))
        A["6"] = dollars(sa.get("14"))
        A["7a"] = dollars(sa.get("1"))
    else:
        A["1"] = dollars(it.get("mortgage_interest_1098")) + dollars(it.get("mortgage_points")) + dollars(it.get("mortgage_interest_not_1098"))
        A["2"] = dollars(it.get("real_estate_tax"))
        A["6"] = dollars(it.get("charitable_cash")) + dollars(it.get("charitable_noncash"))
        A["7a"] = dollars(it.get("medical_dental"))
    if nc.get("mortgage_interest") is not None:
        A["1"] = dollars(nc["mortgage_interest"])
    A["3"] = A["1"] + A["2"]
    A["4"] = c["mortgage_property_tax_limit"]["value"]
    A["5"] = min(A["3"], A["4"])
    A["7b"] = agi
    A["7c"] = max(0, dollars(D(agi) * D(c["medical_agi_floor"]["value"])))
    A["7d"] = max(0, A["7a"] - A["7c"])
    A["8"] = dollars(nc.get("claim_of_right_repayment"))
    A["10"] = A["5"] + A["6"] + A["7d"] + A["8"]
    return A


def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    nc = facts.get("north_carolina") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    open_items, oos, notes = [], [], []
    if nc.get("residency", "full_year") != "full_year":
        oos.append({"item": "nc_schedule_pn", "why": "Part-year residents and nonresidents (Schedule PN). Not built."})
    for k, why in (("partnerships", "Pass-through entity income (NC K-1, taxed PTE deductions)."),
                   ("business_credits", "Business incentive, energy and historic rehabilitation credits (NC-478, NC-Rehab)."),
                   ("net_operating_loss", "North Carolina net operating loss (NC-NOL).")):
        if nc.get(k) or facts.get(k):
            oos.append({"item": f"nc_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "nc_bonus_depreciation", "why": "Assets placed in service in 2025: North Carolina adds back 85% of bonus depreciation and part of Section 179 (Schedule S Lines 3-4, 23-24). Not built."})

    L, S = {}, {}
    L["6"] = dollars(F.get("11b", F.get("11a")))
    exempt = dollars(F.get("2a"))
    if exempt and nc.get("tax_exempt_interest_from_nc") is None:
        open_items.append({"gap_id": "nc_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from North Carolina state or local bonds? North Carolina taxes the rest."})
    S["1"] = max(0, exempt - dollars(nc.get("tax_exempt_interest_from_nc")))
    S["16"] = S["1"]
    S["17"] = dollars(s1.get("1"))
    S["18"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(nc.get("us_obligation_fund_dividends"))
    S["19"] = dollars(F.get("6b"))
    S["20"] = dollars(nc.get("bailey_retirement"))
    S["21"] = dollars(nc.get("uniformed_services_retirement"))
    S["41"] = S["17"] + S["18"] + S["19"] + S["20"] + S["21"]
    L["7"], L["9"] = S["16"], S["41"]
    L["8"] = L["6"] + L["7"]

    kids = [d for d in fed.get("dependents") or [] if d.get("child_tax_credit")]
    L["10a"] = len(kids)
    L["10b"] = len(kids) * child_deduction_each(status, L["6"], c)
    A = schedule_a(facts, fed, c, L["6"])
    std = c["standard_deduction"]["value"][status]
    if status == "mfs" and nc.get("spouse_itemizes"):
        std = 0
    itemize = A["10"] > std or nc.get("itemize") is True
    L["11_itemized"] = itemize
    L["11"] = A["10"] if itemize else std
    L["12a"] = L["9"] + L["10b"] + L["11"]
    L["12b"] = L["8"] - L["12a"]
    L["13"] = None
    L["14"] = L["12b"]
    L["15"] = dollars(D(max(0, L["14"])) * D(c["tax_rate"]["value"]))

    TC = credit_other_states(nc, c, L, S, others, notes)
    L["16"] = TC["20"] if TC else 0
    L["17"] = L["15"] - L["16"]
    ut = nc.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "nc_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying North Carolina sales tax? Give the use tax owed, 'table' for the department's estimate, or 0 (then the 'no use tax due' circle is filled)."})
    L["18"] = use_tax_table(max(0, L["14"]), c) if str(ut).lower() == "table" else dollars(ut)
    L["18_none"] = ut is not None and L["18"] == 0
    L["19"] = L["17"] + L["18"]
    wit = [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "NC"]
    if nc.get("withholding") is not None:
        L["20a"], L["20b"] = dollars(nc["withholding"]), 0
    else:
        L["20a"] = sum(dollars(w.get("box17_state_tax")) for w in wit if w.get("person", "taxpayer") != "spouse") + dollars(nc.get("withholding_1099"))
        L["20b"] = sum(dollars(w.get("box17_state_tax")) for w in wit if w.get("person") == "spouse")
    if any(not w.get("box15_state") for w in facts.get("w2s") or []) and nc.get("withholding") is None:
        open_items.append({"gap_id": "nc_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["21a"] = dollars(nc.get("estimated_payments"))
    L["21b"] = L["21c"] = L["21d"] = 0
    L["22"] = 0
    L["23"] = L["20a"] + L["20b"] + L["21a"] + L["21b"] + L["21c"] + L["21d"] + L["22"]
    L["24"] = 0
    L["25"] = L["23"] - L["24"]
    L["26a"] = max(0, L["19"] - L["25"])
    L["26d"] = L["26e"] = 0
    L["27"] = L["26a"] + L["26d"] + L["26e"]
    L["28"] = max(0, L["25"] - L["19"])
    L["29"] = min(dollars(nc.get("apply_to_next_year")), L["28"])
    L["30"] = L["31"] = L["32"] = 0
    L["33"] = L["29"] + L["30"] + L["31"] + L["32"]
    L["34"] = L["28"] - L["33"]
    if itemize:
        notes.append(f"North Carolina itemized deductions (${A['10']:,}) are more than the standard deduction (${std:,}).")

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "schedule_s": S if (S["16"] or S["41"]) else None,
            "schedule_a": A if itemize else None, "schedule_a_total": A["10"], "d400tc": TC, "status_num": STATUS_NUM.get(status, 1),
            "nc_withholding": wit, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"nc_agi_adjusted": L["8"] - L["9"], "deduction": L["11"], "child_deduction": L["10b"], "taxable_income": L["14"],
                        "tax": L["15"], "credits": L["16"], "use_tax": L["18"], "payments": L["23"], "refund": L["34"], "amount_owed": L["27"]}}


def credit_other_states(nc, c, L, S, others, notes):
    """D-400TC Part 1 (or the Out-of-State Tax Credit Worksheet per state): Line 1 total income modified by the
    Schedule S items that relate to gross income; the credit is the lesser of the North Carolina tax times the share
    taxed elsewhere (four places, rounded) and the net tax paid there."""
    states = list(nc.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"]})
        notes.append(f"D-400TC uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    if not states:
        return None
    line1 = L["6"] + S["16"] - (S["41"] - S["17"]) if not nc.get("tc_total_income") else dollars(nc["tc_total_income"])
    T = {"1": line1, "4": L["15"], "states": []}
    total = 0
    for s in states:
        w = {"state": str(s.get("state")).upper(), "2": dollars(s.get("income")), "6": dollars(s.get("tax"))}
        w["3"] = Decimal(1) if not line1 or w["2"] >= line1 else (D(w["2"]) / D(line1)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        w["5"] = dollars(D(T["4"]) * w["3"])
        w["7"] = min(w["5"], w["6"])
        total += w["7"]
        T["states"].append(w)
    if len(states) == 1:
        w = T["states"][0]
        T.update({"2": w["2"], "3": w["3"], "5": w["5"], "6": w["6"]})
    T["7a"], T["7b"] = total, len(states)
    T["16"] = T["7a"]
    T["17"] = L["15"]
    T["18"] = min(T["16"], T["17"])
    T["19"] = 0
    T["20"] = T["18"] + T["19"]
    return T


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, k in (("Schedule S", "schedule_s"), ("Schedule A", "schedule_a"), ("D-400TC with a copy of the other state's return and proof of payment", "d400tc")) if r.get(k)]
    if L["20a"] or L["20b"]:
        att.append("your W-2s and 1099s showing North Carolina withholding")
    out = ["Sign page 2 (both spouses on a joint return).", "Attach: " + (", ".join(att) if att else "nothing else") + "."]
    out.append("Mail to " + (m["no_refund"] + f" with Form D-400V (made at ncdor.gov) and your payment of ${L['27']:,}" if L["27"] else
                              (m["refund"] if L["34"] else m["no_refund"])) + ".")
    return out
