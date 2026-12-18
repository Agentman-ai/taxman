"""Virginia Form 760 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Virginia starts from federal AGI (Line 1), adds other states' bond interest (Schedule ADJ), and subtracts the age
deduction, taxable Social Security, state refunds and the Schedule ADJ subtractions (U.S. obligation interest,
military benefits, basic military pay). From Virginia AGI it takes itemized deductions (Virginia Schedule A, only if
itemized federally) or the standard deduction, the $930 and $800 exemptions, and the Schedule ADJ deductions
(child care expenses, Commonwealth Savers contributions). Tax from the tax table or rate schedule, less the Spouse Tax
Adjustment. Credits: Schedule OSC (tax paid to another state) and the better of the Credit for Low-Income
Individuals and the refundable Virginia earned income credit (20% of federal). Consumer's use tax, withholding,
refund. Amounts and sources: rules/2025/constants.json, tax_table.json, localities.json.
"""
import importlib.util, json, os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "va-760"
VA_STATUS = {"single": 1, "hoh": 1, "qss": 1, "mfj": 2, "mfs": 3}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Virginia")


def _json(tax_year, name):
    return json.load(open(os.path.join(_HERE, "..", "rules", str(tax_year), name)))


def tax_on(x, tax_year, c):
    """Tax table below its last row ("at least / less than"), the rate schedule above it, rounded to whole dollars."""
    x = max(0, int(x))
    rows = _json(tax_year, "tax_table.json")["rows"]
    if x < rows[-1][1]:
        lo, hi = 0, len(rows) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if x >= rows[mid][1]:
                lo = mid + 1
            else:
                hi = mid
        return rows[lo][2]
    for top, base, rate, over in c["rate_schedule"]["value"]:
        if top is None or x <= top:
            return dollars(D(base) + D(rate) * (D(x) - D(over)))


def locality(va, tax_year):
    """(code, use tax rate) from the locality name or code the taxpayer gave."""
    loc = _json(tax_year, "localities.json")
    want = str(va.get("locality") or va.get("locality_code") or "").strip().lower()
    if not want:
        return None, None
    for name, v in loc["localities"].items():
        if want in (v["code"], name.lower(), name.lower().replace(" county", "").replace(" city", "") + (" city" if name.endswith("City") else "")):
            return v["code"], v["use_tax_rate"]
    for name, v in loc["localities"].items():
        if name.lower().startswith(want):
            return v["code"], v["use_tax_rate"]
    return None, None


def _born_by(facts, p, iso):
    dob = facts.get(f"{p}_date_of_birth")
    return bool(dob) and date.fromisoformat(dob) <= date.fromisoformat(iso)


def _people(facts):
    return ["taxpayer", "spouse"] if facts.get("filing_status") == "mfj" else ["taxpayer"]


def age_deduction(facts, fed, va, c, status, open_items):
    """Line 4 and the Age Deduction Worksheet. Born on or before 1/1/1939: $12,000 with no income test. Born on or
    before 1/1/1961: $12,000 less $1 for each $1 of adjusted federal AGI (federal AGI less taxable Social Security,
    combined for married couples) above $50,000 single / $75,000 married, split equally when both spouses qualify."""
    a = c["age_deduction"]["value"]
    people = ["taxpayer", "spouse"] if status in ("mfj", "mfs") else ["taxpayer"]
    out = {"taxpayer": 0, "spouse": 0}
    full = [p for p in people if _born_by(facts, p, a["born_on_or_before_full"]) and (status != "mfs" or p == "taxpayer")]
    test = [p for p in people if p not in full and _born_by(facts, p, a["born_on_or_before_65"]) and (status != "mfs" or p == "taxpayer")]
    for p in full:
        out[p] = a["amount"]
    if not test:
        return out
    F = fed["lines"]
    afagi = dollars(F.get("11b", F.get("11a"))) - dollars(F.get("6b"))
    if status == "mfs":
        if va.get("spouse_adjusted_federal_agi") is None:
            open_items.append({"gap_id": "va_age_deduction_spouse_income", "question": "For the Virginia age deduction on a separate return, what were your spouse's 2025 federal AGI and taxable Social Security? Married couples use combined income."})
        afagi += dollars(va.get("spouse_adjusted_federal_agi"))
    limit = a["limit_single"] if status in ("single", "hoh", "qss") else a["limit_married"]
    over = max(0, afagi - limit)
    line12 = len(test) * a["amount"]
    if over >= line12:
        return out
    each = (line12 - over) // len(test) if len(test) == 2 else line12 - over
    for p in test:
        out[p] = each
    if len(test) == 2 and (line12 - over) % 2:
        out["taxpayer"] += 1
    return out


def schedule_a(facts, fed, c, status, fagi):
    """Virginia Schedule A, from the federal Schedule A: medical above 10% of AGI, property taxes without the cap,
    the state income tax taken back out on Line 18, and the limited itemized deduction worksheet at high incomes."""
    sa = (fed.get("forms") or {}).get("schedule_a") or {}
    va = facts.get("virginia") or {}
    A = {}
    A["1"] = dollars(sa.get("1"))
    A["2"] = max(0, fagi)
    A["3"] = dollars(D(A["2"]) * D(c["medical_floor"]["value"]))
    A["4"] = max(0, A["1"] - A["3"])
    sales = bool(va.get("deducted_sales_tax") or (facts.get("itemized_facts") or {}).get("deduct_sales_tax"))
    cap = c["salt_cap"]["value"]["mfs" if status == "mfs" else "other"]
    if dollars(sa.get("5d")) > dollars(sa.get("5e")) > 0:
        cap = min(cap, dollars(sa.get("5e")))
    A["5a"] = dollars(sa.get("5a"))
    if sales:
        A["5a"] = min(A["5a"], cap)
    A["5a_sales"] = sales
    A["5b"] = dollars(sa.get("5b"))
    A["5c"] = dollars(sa.get("5c"))
    A["6"] = dollars(sa.get("6"))
    A["7"] = A["5a"] + A["5b"] + A["5c"] + A["6"]
    A["8a"], A["8b"], A["8c"] = dollars(sa.get("8a")), dollars(sa.get("8b")), dollars(sa.get("8c"))
    A["8e"] = A["8a"] + A["8b"] + A["8c"]
    A["9"] = dollars(sa.get("9"))
    A["10"] = A["8e"] + A["9"]
    A["11"], A["12"], A["13"] = dollars(sa.get("11")), dollars(sa.get("12")), dollars(sa.get("13"))
    A["14"] = dollars(sa.get("14")) or (A["11"] + A["12"] + A["13"])
    A["15"] = dollars(sa.get("15"))
    A["16c"] = dollars(sa.get("16"))
    total = A["4"] + A["7"] + A["10"] + A["14"] + A["15"] + A["16c"]
    lim = c["itemized_limit_threshold"]["value"]
    thr = lim[status]
    W = None
    if fagi > thr:
        a5 = A["5a"] if sales else min(A["5a"], cap)
        w1 = total - A["5a"] + a5
        w2 = A["4"] + A["9"] + A["15"]
        w3 = w1 - w2
        if w3 > 0:
            w4 = dollars(D(w3) * D(lim["max_share"]))
            w7 = fagi - thr
            w8 = dollars(D(w7) * D(lim["rate"]))
            w9 = min(w4, w8)
            w11 = (D(w9) / D(w3)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
            w12a = w1 - w9
            w13 = 0 if sales else a5
            w14 = dollars(D(w13) * w11)
            W = {"1": w1, "2": w2, "3": w3, "4": w4, "5": fagi, "6": thr, "7": w7, "8": w8, "9": w9, "10": w3, "11": w11,
                 "12a": w12a, "13": w13, "14": w14, "15": w13 - w14}
    if W:
        A["17"], A["18"] = W["12a"], W["15"]
    else:
        A["17"] = total
        A["18"] = (0 if sales else A["5a"]) + A["6"]
    A["19"] = max(0, A["17"] - A["18"])
    A["worksheet"] = W
    return A


def separate_vagi(facts, fed, L, ages, va):
    """Worksheet for Determining Separate Virginia Adjusted Gross Income: each spouse's own wages, business income,
    pensions and Social Security; joint items (interest, dividends, gains, refunds, other income and adjustments)
    split equally. Returns (you, spouse)."""
    if va.get("spouse_vagi") is not None:
        sp = dollars(va["spouse_vagi"])
        return L["9"] - sp, sp
    F = fed["lines"]
    own = {"taxpayer": 0, "spouse": 0}
    for w in facts.get("w2s") or []:
        own["spouse" if w.get("person") == "spouse" else "taxpayer"] += dollars(w.get("box1"))
    for b in facts.get("businesses") or []:
        exp = sum(dollars(v) for v in (b.get("expenses") or {}).values())
        own["spouse" if b.get("owner") == "spouse" else "taxpayer"] += dollars(b.get("gross_receipts")) - exp
    for r in facts.get("forms_1099r") or []:
        own["spouse" if r.get("owner") == "spouse" else "taxpayer"] += dollars(r.get("box2a_taxable", r.get("box1_gross")))
    ss = {"taxpayer": 0, "spouse": 0}
    for i, s in enumerate(facts.get("social_security_benefits") or []):
        if isinstance(s, dict):
            ss["spouse" if s.get("person", s.get("owner")) == "spouse" else "taxpayer"] += dollars(s.get("box5_net_benefits", s.get("net_benefits")))
        else:   # a plain list is in the order taxpayer, spouse
            ss["spouse" if i == 1 else "taxpayer"] += dollars(s)
    ss_tot = ss["taxpayer"] + ss["spouse"]
    taxable_ss = dollars(F.get("6b"))
    ss_part = {p: (dollars(D(taxable_ss) * D(ss[p]) / D(ss_tot)) if ss_tot else taxable_ss // 2) for p in ss}
    ss_part["taxpayer"] = taxable_ss - ss_part["spouse"]
    fagi = L["1"]
    known = own["taxpayer"] + own["spouse"] + taxable_ss
    rest = fagi - known
    sp = own["spouse"] + ss_part["spouse"] + rest // 2
    sp_vagi = sp + L["2"] // 2 - ages["spouse"] - ss_part["spouse"] - L["6"] // 2 - L["7_spouse"] - (L["7"] - L["7_taxpayer"] - L["7_spouse"]) // 2
    return L["9"] - sp_vagi, sp_vagi


def spouse_tax_adjustment(facts, fed, L, ages, va, c, Y, ex_b):
    """Spouse Tax Adjustment Worksheet (Filing Status 2, both spouses with income): at most $259."""
    you, sp = separate_vagi(facts, fed, L, ages, va)
    a = c["spouse_tax_adjustment"]["value"]
    ex = {p: c["exemption"]["value"] + c["exemption_age_blind"]["value"] * ex_b[p] for p in ("taxpayer", "spouse")}
    W = {"1": (you, sp), "2": (ex["taxpayer"], ex["spouse"])}
    l3 = (you - ex["taxpayer"], sp - ex["spouse"])
    W["3"] = l3
    if min(l3) <= 0:
        return 0, sp, W
    W["4"] = L["15"]
    W["5"] = min(l3)
    if W["5"] > a["bracket"] and W["4"] > 2 * a["bracket"]:
        W["12"] = a["max"]
        return a["max"], sp, W
    W["6"] = max(0, W["4"] - W["5"])
    W["7"] = W["4"] // 2 if W["4"] % 2 == 0 else int((D(W["4"]) / 2).to_integral_value(rounding=ROUND_HALF_UP))
    W["8"] = tax_on(min(W["5"], W["7"]), Y, c)
    W["9"] = tax_on(max(W["6"], W["7"]), Y, c)
    W["10"] = W["8"] + W["9"]
    W["11"] = L["16"]
    W["12"] = min(a["max"], max(0, W["11"] - W["10"]))
    return W["12"], sp, W


def schedule_osc(va, L, others, notes):
    """Schedule OSC: for each other state, Virginia tax times the share of Virginia taxable income taxed there (one
    decimal place of a percent, 0.1% to 100%), but not more than the other state's tax on that income."""
    states = list(va.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"], "filing_status": 2 if L.get("_mfj") else 1})
        notes.append(f"Schedule OSC uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    if not states:
        return None
    rows, total = [], 0
    for s in states[:2]:
        q = dollars(s.get("income"))
        pct = Decimal(100) if not L["15"] or q >= L["15"] else max(Decimal("0.1"), (D(q) * 100 / D(L["15"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        r = {"1": s.get("filing_status", 1), "2": s.get("who", 3 if L.get("_mfj") else 1), "3": q, "4": L["15"], "5": dollars(s.get("tax")),
             "6": str(s.get("state")).upper()[:2], "7": L["18"], "8": pct}
        r["9"] = dollars(D(r["7"]) * pct / 100)
        r["10"] = min(r["5"], r["9"])
        total += r["10"]
        rows.append(r)
    if len(states) > 2:
        notes.append("More than two other states: a second Schedule OSC is needed and is not prepared here.")
    return {"rows": rows, "21": min(total, L["18"])}


OPTIONS = ("age", "credit", "credit_no_b")


def run(facts, fed, tax_year=2025, others=None):
    """Virginia makes the taxpayer choose: the age deduction rules out the Credit for Low-Income Individuals and both
    Virginia earned income credits, and the 65-or-older and blind exemptions rule out the low-income credit. Compute
    each choice and keep the one with the best result (the first on a tie)."""
    best = None
    for opt in OPTIONS:
        r = _run(facts, fed, tax_year, others, opt)
        if r is None:
            continue
        if best is None or r["summary"]["refund"] - r["summary"]["amount_owed"] > best["summary"]["refund"] - best["summary"]["amount_owed"]:
            best = r
    L = best["lines"]
    if best["option"] != "age" and best["_age_available"]:
        best["notes"].append("You give up the age deduction to claim the Virginia earned income or low-income credit, which is worth more.")
    if best["option"] == "credit_no_b":
        best["notes"].append("You give up the 65-or-older and blind exemptions to claim the Credit for Low-Income Individuals, which is worth more.")
    best.pop("_age_available", None)
    return best


def _run(facts, fed, Y, others, opt):
    drop_b = opt == "credit_no_b"
    c = load_rules(Y)
    va = facts.get("virginia") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    open_items, oos, notes = [], [], []
    if va.get("residency", "full_year") != "full_year":
        oos.append({"item": "va_760py_763", "why": "Part-year residents (Form 760PY) and nonresidents (Form 763). Not built."})
    for k, why in (("partnerships", "Pass-through entity income and Virginia elective PTE tax credits."),
                   ("business_credits", "Schedule CR credits (Line 25)."),
                   ("net_operating_loss", "Virginia net operating loss.")):
        if va.get(k) or facts.get(k):
            oos.append({"item": f"va_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "va_conformity", "why": "Assets placed in service in 2025: Virginia's fixed-date conformity can require additions for bonus depreciation (Schedule ADJ Line 2a). Not built."})
    if va.get("dependent_on_another_return"):
        oos.append({"item": "va_dependent_standard_deduction", "why": "Claimed as a dependent on someone else's return: the standard deduction is limited to earned income. Not built."})
    people = _people(facts)
    L = {"_mfj": status == "mfj"}

    # Exemptions
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent") is not False]
    blind = {p: bool(facts.get(f"{p}_blind")) for p in ("taxpayer", "spouse")}
    old = {p: _born_by(facts, p, f"{Y - 64}-01-01") for p in ("taxpayer", "spouse")}
    L["ex_you"], L["ex_spouse"], L["ex_deps"] = 1, 1 if status == "mfj" else 0, len(deps)
    L["exA_n"] = L["ex_you"] + L["ex_spouse"] + L["ex_deps"]
    L["exA"] = L["exA_n"] * c["exemption"]["value"]
    ex_b = {p: (int(old[p]) + int(blind[p])) if p in people else 0 for p in ("taxpayer", "spouse")}
    if drop_b and not any(ex_b.values()):
        return None
    L["over65"] = {p: old[p] and p in people and not drop_b for p in ("taxpayer", "spouse")}
    L["blind"] = {p: blind[p] and p in people and not drop_b for p in ("taxpayer", "spouse")}
    L["exB_n"] = 0 if drop_b else sum(ex_b.values())
    L["exB"] = L["exB_n"] * c["exemption_age_blind"]["value"]

    # Schedule ADJ
    J = {}
    exempt = dollars(F.get("2a"))
    if exempt and va.get("tax_exempt_interest_from_va") is None:
        open_items.append({"gap_id": "va_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Virginia state or local bonds? Virginia taxes the rest."})
    J["1"] = max(0, exempt - dollars(va.get("tax_exempt_interest_from_va")))
    J["3"] = J["1"]
    J["4"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(va.get("us_obligation_fund_dividends"))
    subs, bars_credit = [], False
    mil = va.get("military_benefits") or {}
    per = {"taxpayer": 0, "spouse": 0}
    for p in people:
        amt = min(dollars(mil.get(p)), c["military_benefits_max"]["value"])
        if amt:
            subs.append(("60", amt)); per[p] += amt
    bm = va.get("basic_military_pay") or {}
    b = c["basic_military_pay"]["value"]
    for p in people:
        pay = dollars(bm.get(p))
        if pay:
            amt = min(pay, max(0, b["max"] - max(0, pay - b["max"])))
            if amt:
                subs.append(("38", amt)); per[p] += amt; bars_credit = True
    for i, (code, amt) in enumerate(subs[:3]):
        J[f"6{'bcd'[i]}_code"], J[f"6{'bcd'[i]}"] = code, amt
    if len(subs) > 3:
        notes.append("More than three Schedule ADJ subtraction codes: list the rest on Schedule ADJS.")
    J["7"] = J["4"] + sum(a for _, a in subs)
    deds = []
    f2441 = FM.get("form_2441") or {}
    if dollars(f2441.get("6")):
        deds.append(("101", dollars(f2441.get("6"))))
    cs = va.get("commonwealth_savers") or []
    if cs:
        lim = c["plan_529_limit"]["value"]
        tot = sum(dollars(a.get("amount")) if a.get("owner_age_70_or_older") else min(lim, dollars(a.get("amount"))) for a in cs)
        if tot:
            deds.append(("104", tot))
    for i, (code, amt) in enumerate(deds[:3]):
        J[f"8{'abc'[i]}_code"], J[f"8{'abc'[i]}"] = code, amt
    J["9"] = sum(a for _, a in deds)

    # Form 760 Lines 1-15
    L["1"] = dollars(F.get("11b", F.get("11a")))
    L["2"] = J["3"]
    L["3"] = L["1"] + L["2"]
    ages_avail = age_deduction(facts, fed, va, c, status, open_items)
    age_available = bool(ages_avail["taxpayer"] or ages_avail["spouse"])
    ages = ages_avail if opt == "age" else {"taxpayer": 0, "spouse": 0}
    L["4_you"], L["4_spouse"] = ages["taxpayer"], ages["spouse"]
    L["4"] = ages["taxpayer"] + ages["spouse"]
    L["5"] = dollars(F.get("6b"))
    L["6"] = dollars(s1.get("1"))
    L["7"] = J["7"]
    L["7_taxpayer"], L["7_spouse"] = per["taxpayer"], per["spouse"]
    L["8"] = L["4"] + L["5"] + L["6"] + L["7"]
    L["9"] = L["3"] - L["8"]
    fed_itemized = bool(FM.get("schedule_a"))
    A = schedule_a(facts, fed, c, status, L["1"]) if fed_itemized else None
    L["10"] = A["19"] if A else 0
    L["11"] = 0 if fed_itemized else c["standard_deduction"]["value"][status]
    L["12"] = L["exA"] + L["exB"]
    L["13"] = J["9"]
    L["14"] = L["10"] + L["11"] + L["12"] + L["13"]
    L["15"] = L["9"] - L["14"]
    thr = c["filing_threshold"]["value"]["mfj" if status == "mfj" else "other"]
    L["below_threshold"] = L["9"] < thr
    L["16"] = 0 if L["below_threshold"] else tax_on(L["15"], Y, c)
    if L["below_threshold"]:
        notes.append(f"Virginia AGI (${L['9']:,}) is under the ${thr:,} filing threshold, so your Virginia tax is $0.")
    STA = None
    L["17"], L["17_spouse_vagi"] = 0, None
    if status == "mfj" and L["16"]:
        L["17"], L["17_spouse_vagi"], STA = spouse_tax_adjustment(facts, fed, L, ages, va, c, Y, {p: (0 if drop_b else ex_b[p]) for p in ex_b})
    L["18"] = L["16"] - L["17"]

    # Payments and credits
    wit = [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "VA"]
    if va.get("withholding") is not None:
        L["19a"], L["19b"] = dollars(va["withholding"]), 0
    else:
        L["19a"] = sum(dollars(w.get("box17_state_tax")) for w in wit if w.get("person", "taxpayer") != "spouse") + dollars(va.get("withholding_1099"))
        L["19b"] = sum(dollars(w.get("box17_state_tax")) for w in wit if w.get("person") == "spouse")
    if any(not w.get("box15_state") for w in facts.get("w2s") or []) and va.get("withholding") is None:
        open_items.append({"gap_id": "va_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["20"] = dollars(va.get("estimated_payments"))
    L["21"] = dollars(va.get("prior_year_overpayment_applied"))
    L["22"] = dollars(va.get("extension_payments"))
    OSC = schedule_osc(va, L, others, notes)
    L["24"] = OSC["21"] if OSC else 0
    eic = dollars((fed.get("values") or {}).get("earned_income_credit"))
    LI = None
    if bars_credit:
        notes.append("The basic military pay subtraction rules out the Credit for Low-Income Individuals and the Virginia earned income credit.")
    elif opt != "age":
        if status == "mfs" and va.get("spouse_vagi") is None:
            open_items.append({"gap_id": "va_low_income_spouse_vagi", "question": "For Virginia's Credit for Low-Income Individuals on a separate return, what is your spouse's Virginia AGI?"})
        family_vagi = L["9"] + (dollars(va.get("spouse_vagi")) if status == "mfs" else 0) + dollars(va.get("dependents_vagi"))
        n_family = L["exA_n"] + (1 if status == "mfs" else 0)
        lic = c["low_income_credit"]["value"]
        pov = lic["poverty"][n_family - 1] if n_family <= len(lic["poverty"]) else lic["poverty"][-1] + lic["poverty_each_additional"] * (n_family - len(lic["poverty"]))
        qualifies = family_vagi <= pov and L["exB_n"] == 0
        LI = {"10": family_vagi, "11": n_family, "qualifies": qualifies, "poverty": pov}
        LI["12"] = L["exA_n"] if qualifies else 0
        LI["13"] = LI["12"] * lic["per_exemption"]
        LI["14"] = eic
        LI["16b"] = dollars(D(eic) * D(c["eitc_rate"]["value"]))
        nonref = min(LI["13"], max(0, L["18"] - L["24"]))
        LI["refundable"] = LI["16b"] > 0 and LI["16b"] >= nonref
        LI["17"] = LI["16b"] if LI["refundable"] else nonref
        if LI["17"] == 0:
            LI = None
    if opt != "age" and not LI:
        return None
    if opt == "credit_no_b" and not (LI and LI["qualifies"] and not LI["refundable"]):
        return None
    L["23"] = LI["17"] if LI else 0
    L["25"] = 0
    L["26"] = L["19a"] + L["19b"] + L["20"] + L["21"] + L["22"] + L["23"] + L["24"] + L["25"]
    L["27"] = max(0, L["18"] - L["26"])
    L["28"] = max(0, L["26"] - L["18"])
    L["29"] = min(dollars(va.get("apply_to_next_year")), L["28"])
    L["30"] = dollars(va.get("commonwealth_savers_refund_contribution"))
    L["31"] = dollars(va.get("voluntary_contributions"))
    L["32"] = 0
    code, rate = locality(va, Y)
    L["locality_code"] = code
    if not code:
        open_items.append({"gap_id": "va_locality", "question": "Which Virginia city or county did you live in on January 1, 2026 (the locality code on Form 760)?"})
    ut = va.get("use_tax")
    if ut is None and va.get("untaxed_purchases") is None:
        open_items.append({"gap_id": "va_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying Virginia sales tax? Give the amount of those purchases (general merchandise and, separately, food or hygiene items) or the use tax owed, or 0 (then the 'no sales tax due' oval is filled)."})
    if ut is not None:
        L["33"] = dollars(ut)
    elif va.get("untaxed_purchases") is not None:
        up = va["untaxed_purchases"]
        g, f = (up.get("general", 0), up.get("food_hygiene", 0)) if isinstance(up, dict) else (up, 0)
        if not rate:
            rate = _json(Y, "localities.json")["general_rate"]
        L["33"] = dollars(D(dollars(g)) * D(rate)) + dollars(D(dollars(f)) * D(_json(Y, "localities.json")["food_rate"]))
    else:
        L["33"] = 0
    L["33_none"] = (ut is not None or va.get("untaxed_purchases") is not None) and L["33"] == 0
    L["34"] = L["29"] + L["30"] + L["31"] + L["32"] + L["33"]
    if L["27"]:
        L["35"] = L["27"] + L["34"]
    else:
        L["35"] = max(0, L["34"] - L["28"])
    L["36"] = max(0, L["28"] - L["34"])

    if A and A["worksheet"]:
        notes.append("Your federal AGI is over the Virginia threshold, so itemized deductions are limited (Schedule A worksheet).")
    if fed_itemized and A and A["19"] < c["standard_deduction"]["value"][status]:
        notes.append("You itemized on your federal return, so Virginia requires you to itemize too, even though the Virginia standard deduction would be larger.")
    has_adj = J["3"] or J["7"] or J["9"] or LI
    return {"skill": SKILL, "option": opt, "_age_available": age_available, "tax_year": Y, "rules_status": c["status"], "lines": L, "schedule_adj": J if has_adj else None, "adj_credit": LI,
            "schedule_a": A, "osc": OSC, "sta": STA, "va_status": VA_STATUS.get(status, 1), "va_withholding": wit,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"virginia_agi": L["9"], "deductions": L["10"] + L["11"] + L["13"], "exemptions": L["12"], "taxable_income": L["15"],
                        "tax": L["16"], "spouse_tax_adjustment": L["17"], "credits": L["23"] + L["24"], "use_tax": L["33"],
                        "payments": L["19a"] + L["19b"] + L["20"] + L["21"] + L["22"], "refund": L["36"], "amount_owed": L["35"]}}


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, k in (("Schedule ADJ", "schedule_adj"), ("Virginia Schedule A", "schedule_a"), ("Schedule OSC with a copy of the other state's return", "osc")) if r.get(k)]
    if L["19a"] or L["19b"]:
        att.append("your W-2s and 1099s showing Virginia withholding")
    out = ["Sign page 2 (both spouses on a joint return) and enter your locality code" + (f" ({L['locality_code']})" if L.get("locality_code") else "") + ".",
           "Attach: " + (", ".join(att) if att else "nothing else") + "."]
    out.append("Mail to " + (m["payment"] + f" with Form 760-PMT and your payment of ${L['35']:,}" if L["35"] else m["refund"]) +
               " (or to your local Commissioner of the Revenue).")
    return out
