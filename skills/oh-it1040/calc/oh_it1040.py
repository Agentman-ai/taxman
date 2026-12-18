"""Ohio Form IT 1040 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Ohio starts from federal AGI (line 1), adds non-Ohio state and local bond interest (Schedule of Adjustments), deducts
state refunds, taxable Social Security, U.S. obligation interest, 529 and STABLE contributions, unreimbursed medical
and health insurance costs and the business income deduction, then exemptions by MAGI; nonbusiness income is taxed by
the brackets and business income above the deduction at 3% (Schedule of Business Income). Nonrefundable credits
(Schedule of Credits): retirement income, senior citizen, child care, exemption, joint filing, earned income and the
resident credit for tax paid to another state (IT RC; New York's figures from a New York nonresident return prepared
here). Amounts and sources: rules/2025/constants.json.
"""
import importlib.util, os
from datetime import date
from decimal import Decimal, ROUND_DOWN

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()


def _sd100():
    spec = importlib.util.spec_from_file_location("oh_sd100", os.path.join(_HERE, "oh_sd100.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SD = _sd100()
D, dollars = SC.D, SC.dollars
SKILL = "oh-it1040"


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Ohio")


def table(rows, x):
    """First row whose top (None = no top) is at least x."""
    for top, v in rows:
        if top is None or x <= top:
            return v


def bracket_tax(income, c):
    """2025 Ohio Income Tax Brackets: base plus rate on the excess over the previous top."""
    prev = 0
    for top, base, rate in c["brackets"]["value"]:
        if top is None or income <= top:
            return dollars(D(base) + D(rate) * (income - prev))
        prev = top


def _age65(facts, p, Y):
    dob = facts.get(f"{p}_date_of_birth")
    return bool(dob) and date.fromisoformat(dob) <= date(Y - 65, 12, 31)


def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    oh = facts.get("ohio") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g1 = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    if oh.get("residency", "full_year") != "full_year":
        oos.append({"item": "oh_it_nrc", "why": "Part-year residents and nonresidents (Ohio IT NRC). Not built."})
    for k, why in (("partnerships", "Pass-through entity income with Ohio IT K-1 items (business income sourcing, PTE credits)."),
                   ("military_retirement", "Uniformed services retirement income (Schedule of Adjustments Line 34)."),
                   ("military_pay_outside_ohio", "Military pay earned outside Ohio (Line 32)."),
                   ("lump_sum_distribution", "Lump sum retirement and lump sum distribution credits (worksheets)."),
                   ("business_credits", "Certificate-based credits (Schedule of Credits Lines 17-35, 41-46).")):
        if oh.get(k) or facts.get(k):
            oos.append({"item": f"oh_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "oh_bonus_depreciation", "why": "Assets placed in service in 2025: Ohio adds back 5/6 of federal 168(k) and 179 depreciation (Schedule of Adjustments Line 9). Not built."})
    if not oh.get("school_district_number") and not oh.get("school_districts"):
        open_items.append({"gap_id": "oh_school_district", "question": "What is your four-digit Ohio school district number (tax.ohio.gov/Finder)? If you moved during 2025, each district with your dates there (MM-DD)."})
    notes.append("City income tax is filed with your municipality; Taxman doesn't prepare it.")

    L, A, B, CR = {}, {}, {}, {}
    L["1"] = dollars(F.get("11b", F.get("11a")))

    # ---- Schedule of Business Income: Schedule C profit (and other business income you give)
    B["2"] = g1("3")
    B["9"] = dollars(oh.get("other_business_income"))
    B["10"] = B["2"] + B["9"]
    B["11"] = max(0, min(B["10"], L["1"]))
    B["12"] = c["business_income_deduction"]["value"]["mfs" if status == "mfs" else "other"]
    B["13"] = min(B["11"], B["12"])

    # ---- Schedule of Adjustments
    exempt = dollars(F.get("2a"))
    ohio_exempt = dollars(oh.get("tax_exempt_interest_from_ohio"))
    if exempt and oh.get("tax_exempt_interest_from_ohio") is None:
        open_items.append({"gap_id": "oh_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest and dividends, how much came from Ohio state or local bonds (or the Ohio share of a municipal fund)? Ohio taxes the rest."})
    A["1"] = max(0, exempt - ohio_exempt)
    A["12"] = A["1"]
    A["13"] = B["13"]
    A["15"] = g1("1")
    A["16"] = dollars(F.get("6b"))
    A["20"] = sum(min(c["stable_limit"]["value"], dollars(x.get("amount"))) for x in oh.get("stable_contributions") or [])
    A["26"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(oh.get("us_obligation_fund_dividends"))
    A["37"] = sum(min(c["plan_529_limit"]["value"], dollars(x.get("amount"))) for x in oh.get("contributions_529") or [])
    A["42"] = dollars(oh.get("disability_benefits"))
    A["43"] = dollars(oh.get("survivor_benefits"))
    med = oh.get("medical") or {}
    W = {"1": dollars(med.get("premiums_not_eligible")) - min(dollars(med.get("premiums_not_eligible")), g1("17")),
         "2": dollars(med.get("long_term_care_premiums")), "3": dollars(med.get("premiums_eligible")), "4": dollars(med.get("medical_care"))}
    W["5"] = W["3"] + W["4"]
    W["6"] = max(0, L["1"])
    W["7"] = dollars(D(W["6"]) * D(c["medical_agi_floor"]["value"]))
    W["8"] = max(0, W["5"] - W["7"])
    W["9"] = W["1"] + W["2"] + W["8"]
    A["44"] = W["9"]
    A["47"] = sum(v for k, v in A.items() if k.isdigit() and 13 <= int(k) <= 46)
    L["2a"], L["2b"] = A["12"], A["47"]
    L["3"] = L["1"] + L["2a"] - L["2b"]

    # ---- exemptions, MAGI
    magi = L["3"] + B["13"]
    per = table(c["exemption"]["value"], magi)
    claimed = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent", True)]
    n = (0 if claimed else 1) + (1 if status == "mfj" and not facts.get("spouse_claimed_as_dependent") else 0) + len(deps)
    L["4_count"], L["4"] = n, n * per
    L["5"] = max(0, L["3"] - L["4"])
    B["14"] = B["11"] - B["13"]
    B["15"] = min(B["14"], L["5"]) if L["5"] else 0
    B["16"] = dollars(D(B["15"]) * D(c["business_income_rate"]["value"]))
    L["6"] = B["15"]
    L["7"] = max(0, L["5"] - L["6"])
    L["7a"] = L["7"]
    L["8a"] = bracket_tax(L["7a"], c)
    L["8b"] = B["16"]
    L["8c"] = L["8a"] + L["8b"]

    # ---- Schedule of Credits
    magi_less = magi - L["4"]
    lim = c["credit_income_limit"]["value"]
    CR["1"] = L["8c"]
    ret = oh.get("retirement_income")
    if ret is None:
        ret = sum(dollars(r.get("box2a_taxable", r.get("box1_gross"))) for r in facts.get("forms_1099r") or []
                  if "7" in str(r.get("box7_codes", "")))
    CR["2"] = table(c["retirement_credit_table"]["value"], dollars(ret)) if magi_less < lim else 0
    people = ("taxpayer", "spouse") if status == "mfj" else ("taxpayer",)
    CR["4"] = c["senior_credit"]["value"] if magi_less < lim and any(_age65(facts, p, Y) for p in people) else 0
    cc = c["child_care"]["value"]; f2441 = FM.get("form_2441") or {}
    CR["6"] = 0
    if magi < cc["limit"] and f2441:
        CR["6"] = dollars(f2441.get("9c")) if magi < cc["full_below"] else dollars(D(dollars(f2441.get("11"))) * D(cc["rate"]))
    ec = c["exemption_credit"]["value"]
    CR["9"] = ec["per"] * n if magi_less < ec["limit"] else 0
    CR["10"] = CR["2"] + CR["4"] + CR["6"] + CR["9"]
    CR["11"] = max(0, CR["1"] - CR["10"])
    jf = c["joint_filing_credit"]["value"]
    CR["12_pct"] = None; CR["12"] = 0
    if status == "mfj" and magi < jf["magi_limit"]:
        q = qualifying_income(facts)
        if q["taxpayer"] >= jf["min_income"] and q["spouse"] >= jf["min_income"]:
            pct = table(jf["rows"], magi_less)
            CR["12_pct"] = int(D(pct) * 100)
            CR["12"] = min(jf["max"], dollars(D(CR["11"]) * D(pct)))
    CR["13"] = dollars(D(dollars((fed.get("values") or {}).get("earned_income_credit"))) * D(c["eic_rate"]["value"]))
    CR["36"] = CR["12"] + CR["13"]
    CR["37"] = max(0, CR["11"] - CR["36"])
    CR["38"] = 0
    RC = resident_credit(oh, c, L, CR, others, notes)
    CR["39"] = RC["7"] if RC else 0
    CR["40"] = CR["10"] + CR["36"] + CR["38"] + CR["39"]
    CR["47"] = 0

    if not L["8c"]:
        CR = {k: 0 for k in CR}; RC = None
    L["9"] = CR["40"]
    L["10"] = max(0, L["8c"] - L["9"])
    L["11"] = 0
    ut = oh.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "oh_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying Ohio sales tax? Give the use tax owed (purchases times your county's rate), or 0."})
    L["12"] = dollars(ut)
    L["13"] = L["10"] + L["11"] + L["12"]
    wit = [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "OH"]
    L["14"] = dollars(oh["withholding"]) if oh.get("withholding") is not None else sum(dollars(w.get("box17_state_tax")) for w in wit) + \
        sum(dollars(x.get("ohio_tax_withheld")) for x in oh.get("other_withholding") or [])
    if any(not w.get("box15_state") for w in facts.get("w2s") or []) and oh.get("withholding") is None:
        open_items.append({"gap_id": "oh_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["15"] = dollars(oh.get("estimated_payments"))
    L["16"] = CR["47"]
    L["17"] = L["14"] + L["15"] + L["16"]
    L["18"] = 0
    L["19"] = L["17"] - L["18"]
    L["20"] = max(0, L["13"] - L["19"])
    L["21"] = 0
    L["22"] = L["20"] + L["21"]
    L["23"] = max(0, L["19"] - L["13"])
    L["24"] = min(dollars(oh.get("apply_to_next_year")), L["23"])
    L["25g"] = 0
    L["26"] = L["23"] - L["24"] - L["25g"]
    if L["8b"]:
        notes.append(f"Business income: ${B['13']:,} deducted (Schedule of Business Income); ${B['15']:,} taxed at 3%.")

    r = {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "magi": magi, "magi_less_exemptions": magi_less,
            "exemption_each": per, "schedule_adjustments": A if (A["12"] or A["47"]) else None, "medical_worksheet": W if W["9"] else None,
            "schedule_business": B if B["10"] else None, "schedule_credits": CR if CR["40"] else None, "it_rc": RC,
            "schedule_dependents": deps, "oh_withholding": wit, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"ohio_agi": L["3"], "exemptions": L["4"], "tax": L["8c"], "credits": L["9"], "use_tax": L["12"],
                        "total_tax": L["13"], "payments": L["17"], "refund": L["26"], "amount_owed": L["22"]}}
    sd = SD.run(facts, fed, r, Y)
    r["sd100"] = sd
    if sd:
        r["open_items"] += sd["open_items"]; r["notes"] += sd["notes"]
        r["summary"].update({"school_district_tax": sd["summary"]["tax"], "school_district_refund": sd["summary"]["refund"],
                             "school_district_amount_owed": sd["summary"]["amount_owed"]})
    return r


def qualifying_income(facts):
    """Joint filing credit: each spouse's income in Ohio AGI other than interest, dividends, gains, rents and royalties
    (wages and taxable retirement payouts here; `ohio.qualifying_income` overrides)."""
    q = (facts.get("ohio") or {}).get("qualifying_income")
    if q:
        return {"taxpayer": dollars(q.get("taxpayer")), "spouse": dollars(q.get("spouse"))}
    out = {"taxpayer": 0, "spouse": 0}
    for w in facts.get("w2s") or []:
        out["spouse" if w.get("person") == "spouse" else "taxpayer"] += dollars(w.get("box1"))
    for r in facts.get("forms_1099r") or []:
        out["spouse" if r.get("owner") == "spouse" else "taxpayer"] += dollars(r.get("box2a_taxable", r.get("box1_gross")))
    return out


def resident_credit(oh, c, L, CR, others, notes):
    """IT RC: the lesser of tax paid to other states and the Ohio tax (Schedule of Credits line 37 less 38) times the
    share of Ohio AGI taxed there, carried to four places without rounding (at most 1)."""
    states = list(oh.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"]})
        notes.append(f"Resident credit (IT RC) uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    keep = []
    for s in states:
        st = str(s.get("state")).upper()[:2]
        if st in c["reciprocal_states"]["value"] and not s.get("not_wages"):
            notes.append(f"{st}: reciprocal state; wages earned there while an Ohio resident aren't taxed there and get no credit. Ask that state for a refund of any withholding.")
            continue
        keep.append({"state": st, "income": dollars(s.get("income")), "tax": dollars(s.get("tax"))})
    if not keep:
        return None
    R = {"states": keep, "1": sum(s["income"] for s in keep), "2": sum(s["tax"] for s in keep), "3": L["3"]}
    R["4"] = Decimal(1) if not R["3"] or R["1"] >= R["3"] else (D(R["1"]) / D(R["3"])).quantize(Decimal("0.0001"), rounding=ROUND_DOWN)
    R["5"] = max(0, CR["37"] - CR["38"])
    R["6"] = dollars(R["4"] * D(R["5"]))
    R["7"] = min(R["2"], R["6"])
    return R


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, k in (("Schedule of Adjustments", "schedule_adjustments"), ("Schedule of Business Income", "schedule_business"),
                           ("Schedule of Credits", "schedule_credits"), ("IT RC (keep the other state's return)", "it_rc")) if r.get(k)]
    if r.get("schedule_dependents"):
        att.append("Schedule of Dependents")
    if L["14"]:
        att.append("Schedule of Ohio Withholding with the state copies of your W-2s and 1099s")
    if r.get("medical_worksheet"):
        att.append("the Unreimbursed Medical Care Expenses Worksheet")
    out = ["Sign page 2 (both spouses on a joint return).", "Include: " + (", ".join(att) if att else "nothing else") + "."]
    out.append("Mail to " + (m["payment"] + f" with the Ohio Universal Payment Coupon and your payment of ${L['22']:,} (or pay at tax.ohio.gov/pay)" if L["22"] else m["no_payment"]) + ".")
    sd = r.get("sd100")
    if sd:
        sm = load_rules(r["tax_year"])["sd_mailing"]["value"]; S = sd["lines"]
        out.append("SD 100 (school district return): sign page 2" + (", include the Schedule of School District Withholding and the W-2s showing it" if S["11"] else "") +
                   ", and mail it separately to " + (sm["payment"] + f" with the SD Ohio Universal Payment Coupon and ${S['18']:,} payable to School District Income Tax" if S["18"] else sm["no_payment"]) + ".")
    return out
