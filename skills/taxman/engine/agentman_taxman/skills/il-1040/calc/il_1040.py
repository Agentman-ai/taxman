"""Illinois Form IL-1040 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Illinois starts from federal AGI (line 1), adds federally tax-exempt interest (line 2) and Schedule M additions,
subtracts federally taxed Social Security and retirement income (line 5), the Illinois refund in federal income (line
6) and Schedule M subtractions (U.S. obligation interest, Bright Start and ABLE contributions, other states' refunds),
then the exemption allowance, 4.95% tax, Schedule CR (tax paid to another state; New York's figures from a New York
nonresident return prepared here), Schedule ICR (property tax and K-12 credits), use tax, withholding and the
refundable Illinois EITC and child tax credit (Schedule IL-E/EITC). Amounts and sources: rules/2025/constants.json.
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
SKILL = "il-1040"


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Illinois")


def exemption_10a(status, claimed, base, c):
    """IL-1040 Instructions, Line 10a chart. claimed: how many of you (and spouse on a joint return) someone else can claim."""
    e = c["exemption"]["value"]
    if status == "mfj":
        if not claimed:
            return 2 * e
        if claimed == 1:
            return 2 * e if base <= e else e
        return 2 * e if base <= 2 * e else 0
    if not claimed:
        return e
    return e if base <= e else 0


def use_tax_table(agi, c):
    t = c["use_tax_table"]["value"]
    for top, amt in t["rows"]:
        if agi <= top:
            return amt
    return dollars(D(agi) * D(t["over_rate"]))


def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    il = facts.get("illinois") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g1 = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    if il.get("residency", "full_year") != "full_year":
        oos.append({"item": "il_schedule_nr", "why": "Part-year residents and nonresidents (Schedule NR). Not built."})
    for k, why in (("partnerships", "Partnership, S corporation, trust or estate income with Illinois K-1-P or K-1-T additions, subtractions and credits."),
                   ("estates_trusts", "Estate or trust income with Illinois K-1-T items."),
                   ("schedule_1299c_credits", "Schedule 1299-C credits."), ("military_pay", "Military pay subtraction (Schedule M Line 21)."),
                   ("exempt_illinois_bond_interest", "Interest on the Illinois obligations listed on Schedule M Line 34.")):
        if facts.get(k) or il.get(k):
            oos.append({"item": f"il_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "il_4562", "why": "Assets placed in service in 2025: Illinois adds back federal bonus depreciation (Form IL-4562). Not built."})

    L, M = {}, {}
    agi = dollars(F.get("11b", F.get("11a")))
    L["1"] = agi
    L["2"] = dollars(F.get("2a"))
    L["3"] = M["12"] = 0
    L["4"] = L["1"] + L["2"] + L["3"]

    # ---- subtractions
    L["5"] = dollars(F.get("4b")) + dollars(F.get("5b")) + dollars(F.get("6b"))
    refunds = g1("1")
    il_ref = dollars(il["illinois_refund_in_agi"]) if il.get("illinois_refund_in_agi") is not None else refunds
    L["6"] = min(refunds, il_ref)
    cap = c["college_savings_cap"]["value"]["mfj" if status == "mfj" else "other"]
    bs = il.get("college_savings_contributions") or []
    M["13a"] = sum(dollars(x.get("amount")) for x in bs); M["13"] = min(M["13a"], cap)
    able = il.get("able_contributions") or []
    M["20a"] = sum(dollars(x.get("amount")) for x in able); M["20"] = min(M["20a"], cap)
    M["22"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(il.get("us_obligation_fund_dividends"))
    M["25"] = refunds - L["6"]
    M["32"] = M["13"] + M["20"] + M["22"] + M["25"]
    M["33"] = M["32"]; M["42"] = M["33"]
    L["7"] = M["42"]
    L["8"] = L["5"] + L["6"] + L["7"]
    L["9"] = max(0, L["4"] - L["8"])

    # ---- exemptions
    limit = c["income_limit"]["value"]["mfj" if status == "mfj" else "other"]
    claimed = int(bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))) + int(bool(facts.get("spouse_claimed_as_dependent")))
    def age65(p):  # IL-1040 Line 10b: born before January 2, (Y - 64)
        dob = facts.get(f"{p}_date_of_birth")
        return bool(dob) and date.fromisoformat(dob) <= date(Y - 64, 1, 1)
    people = ("taxpayer", "spouse") if status == "mfj" else ("taxpayer",)
    blind = il.get("blind") or {}
    L["10b_boxes"] = [p for p in people if age65(p)]
    L["10c_boxes"] = [p for p in people if blind.get(p) or facts.get(f"{p}_blind")]
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent", True)]
    if agi > limit:
        L["10a"] = L["10b"] = L["10c"] = L["10d"] = 0
        notes.append(f"Federal AGI over ${limit:,}: no Illinois exemption allowance, property tax credit or K-12 credit.")
    else:
        L["10a"] = exemption_10a(status, claimed, L["9"], c)
        L["10b"] = c["exemption_extra"]["value"] * len(L["10b_boxes"])
        L["10c"] = c["exemption_extra"]["value"] * len(L["10c_boxes"])
        L["10d"] = c["exemption"]["value"] * len(deps)
    L["10"] = L["10a"] + L["10b"] + L["10c"] + L["10d"]
    L["11"] = max(0, L["9"] - L["10"])
    L["12"] = dollars(D(L["11"]) * D(c["tax_rate"]["value"]))
    L["13"] = 0
    L["14"] = L["12"] + L["13"]

    # ---- Schedule CR, then Schedule ICR
    CR = schedule_cr(facts, fed, il, c, L, others, notes)
    L["15"] = CR["55"] if CR else 0
    ICR = schedule_icr(il, c, L, agi, limit, open_items)
    L["16"] = ICR["13"]
    L["17"] = 0
    L["18"] = min(L["14"], L["15"] + L["16"] + L["17"])
    L["19"] = L["14"] - L["18"]

    # ---- other taxes
    L["20"] = 0
    if facts.get("household_employees"):
        notes.append("Household employees: Illinois withholding for them goes on Line 20 if not already paid on Form IL-941 (not figured here).")
    ut = il.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "il_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying Illinois sales tax? Give the use tax owed, 'table' for the department's estimate, or 0. Line 21 can't be blank."})
        L["21"] = 0
    elif str(ut).lower() == "table":
        L["21"] = use_tax_table(agi, c)
    else:
        L["21"] = dollars(ut)
    L["22"] = 0
    L["23"] = L["19"] + L["20"] + L["21"] + L["22"]
    L["24"] = L["23"]

    # ---- payments and refundable credits
    wit = [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "IL"]
    L["25"] = dollars(il["withholding"]) if il.get("withholding") is not None else sum(dollars(w.get("box17_state_tax")) for w in wit) + dollars(il.get("withholding_1099"))
    if any(not w.get("box15_state") for w in facts.get("w2s") or []) and il.get("withholding") is None:
        open_items.append({"gap_id": "il_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["26"] = dollars(il.get("estimated_payments")); L["27"] = L["28"] = 0
    eic = dollars((fed.get("values") or {}).get("earned_income_credit"))
    E = {"6": eic, "7": dollars(D(eic) * D(c["eitc_rate"]["value"])), "8": Decimal(1)}
    E["9"] = E["7"]
    kids12 = [d for d in facts.get("dependents") or [] if d.get("date_of_birth") and date.fromisoformat(d["date_of_birth"]) > date(Y - c["ctc_child_age"]["value"], 12, 31)]
    E["10"] = bool(kids12) and E["9"] > 0
    E["11"] = E["9"] if E["10"] else 0
    E["12"] = dollars(D(E["11"]) * D(c["ctc_rate"]["value"])) if E["10"] else 0
    if not eic and dollars(F.get("1z")) and agi < 20000 and not deps:
        notes.append("No federal EIC: Illinois also allows its EITC to filers 18 or older without a qualifying child, and to ITIN filers, who don't get the federal credit (Illinois Expanded EITC Worksheet). Not figured here.")
    L["29"] = E["9"]; L["30"] = E["12"]
    L["31"] = sum(L[k] for k in ("25", "26", "27", "28", "29", "30"))
    L["32"] = max(0, L["31"] - L["24"]); L["33"] = max(0, L["24"] - L["31"])
    L["34"] = 0; L["35"] = 0; L["36"] = 0
    L["37"] = max(0, L["32"] - L["36"])
    L["40"] = min(dollars(il.get("apply_to_next_year")), L["37"])
    L["38"] = L["37"] - L["40"]
    L["41"] = L["33"] + L["36"] if L["33"] else max(0, L["36"] - L["32"])

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "schedule_m": M if (L["3"] or L["7"]) else None,
            "schedule_icr": ICR if ICR["13"] or ICR.get("4a") or ICR.get("7a") else None, "schedule_cr": CR,
            "schedule_il_e": {"dependents": deps, "eitc": E} if (deps or E["9"]) else None, "il_withholding": wit,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"base_income": L["9"], "net_income": L["11"], "tax": L["14"], "credits": L["18"], "use_tax": L["21"],
                        "total_tax": L["24"], "payments": L["25"] + L["26"], "eitc": L["29"], "child_tax_credit": L["30"],
                        "refund": L["38"], "amount_owed": L["41"]}}


def schedule_icr(il, c, L, agi, limit, open_items):
    I = {"1": L["14"], "2": L["15"]}
    I["3"] = max(0, I["1"] - I["2"])
    over = agi > limit
    pt = il.get("property_tax_paid")
    if pt is None and il.get("homeowner") is not False and not over:
        open_items.append({"gap_id": "il_property_tax", "question": "Did you own and live in your home in Illinois? If so, how much Illinois property tax did you pay in 2025 on it (the 2024 tax bill), and any part deductible as a business expense? Illinois gives a credit of 5%. Say 'renter' or 0 if none."})
    I["4a"] = 0 if over else dollars(pt)
    I["4e"] = min(I["4a"], dollars(il.get("property_tax_business_portion")))
    I["4f"] = I["4a"] - I["4e"]
    I["4g"] = dollars(D(I["4f"]) * D(c["property_tax_rate"]["value"]))
    I["5"] = min(I["3"], I["4g"]); I["6"] = I["3"] - I["5"]
    k = c["k12"]["value"]
    I["7a"] = 0 if over else dollars(il.get("k12_expenses")) or sum(dollars(s.get("expenses")) for s in il.get("k12_students") or [])
    I["7b"] = k["floor"]; I["7c"] = max(0, I["7a"] - I["7b"])
    I["7d"] = min(k["max"], dollars(D(I["7c"]) * D(k["rate"])))
    I["8"] = min(I["6"], I["7d"]); I["9"] = I["6"] - I["8"]
    I["10c"] = 0; I["11"] = 0; I["12"] = I["9"]
    I["13"] = I["5"] + I["8"] + I["11"]
    return I


def schedule_cr(facts, fed, il, c, L, others, notes):
    """Schedule CR: Column A federal amounts, Column B the part taxed by other states; the credit is the lesser of the
    tax paid and the Illinois tax times B/A (three places, at most 1)."""
    states = list(il.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income_by_line": {"1": ny["income"]}, "tax": ny["tax"]})
        notes.append(f"Schedule CR uses your New York nonresident return (Form IT-203): ${ny['income']:,} of wages and ${ny['tax']:,} of New York tax.")
    keep = []
    for s in states:
        if str(s.get("state")).upper()[:2] in c["reciprocal_states"]["value"]:
            notes.append(f"{s['state']}: reciprocal state; no Illinois credit on wages taxed there. Ask that state for a refund.")
            continue
        keep.append(s)
    if not keep:
        return None
    F = fed["lines"]; s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    g = lambda k: dollars(F.get(k)); g1 = lambda k: dollars(s1.get(k))
    A = {"1": g("1z"), "2": g("2b"), "3": g("3b"), "4": g1("1"), "5": g1("2a"), "6": g1("3"), "7": dollars(F.get("7a", F.get("7"))), "8": g1("4"),
         "9": g("4b"), "10": g("5b"), "11": g1("5"), "12": g1("6"), "13": g1("7"), "14": g("6b")}
    A["15"] = g("9") - sum(A.values())
    B = {k: 0 for k in A}
    for s in keep:
        for k, v in (s.get("income_by_line") or {}).items():
            B[str(k)] = B.get(str(k), 0) + dollars(v)
    A["16"] = sum(A[str(k)] for k in range(1, 16)); B["16"] = sum(B[str(k)] for k in range(1, 16))
    adj = {"18": "11", "19": "12", "20": "13", "21": "14", "22": "15", "23": "16", "24": "17", "25": "18", "26": "19a", "27": "20", "28": "21", "30": "23"}
    for k, f in adj.items():
        A[k] = g1(f); B[k] = 0
    A["31"] = g("10") - sum(A[k] for k in adj); B["31"] = 0
    A["17"], B["17"] = A["16"], B["16"]
    A["32"] = sum(A[k] for k in list(adj) + ["31"]); B["32"] = 0
    A["33"] = A["17"] - A["32"]; B["33"] = B["17"] - B["32"]
    A["34"], B["34"] = L["2"], 0
    A["35"], B["35"] = L["3"], 0
    A["36"] = A["33"] + A["34"] + A["35"]; B["36"] = B["33"] + B["34"] + B["35"]
    A["37"], A["38"], A["39"] = L["5"], L["6"], L["7"]
    B["37"] = B["38"] = B["39"] = 0
    A["40"] = A["37"] + A["38"] + A["39"]; B["40"] = 0
    A["41"] = max(0, A["36"] - A["40"]); B["41"] = max(0, B["36"] - B["40"])
    A["42"], B["42"] = A["41"], B["41"]
    dec = Decimal(1) if B["42"] >= A["42"] or not A["42"] else round(D(B["42"]) / D(A["42"]), c["cr_decimal_places"]["value"])
    R = {"A": A, "B": B, "43": dec, "states": [s["state"] for s in keep]}
    R["51"] = sum(dollars(s.get("tax")) for s in keep)
    R["52"] = L["12"]; R["53"] = dec
    R["54"] = dollars(D(R["52"]) * dec)
    R["55"] = min(R["51"], R["54"])
    if any(B[k] for k in ("2", "3", "7", "9", "10")):
        notes.append("Schedule CR Column B for investment or retirement income: only income the other state actually taxed (Pub. 111).")
    return R


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = ["Schedule IL-WIT (W-2s and 1099s with Illinois tax)"] if L["25"] else []
    att += [n for n, k in (("Schedule M", "schedule_m"), ("Schedule ICR (with K-12 receipts)", "schedule_icr"), ("Schedule CR (keep the other state's return)", "schedule_cr"),
                           ("Schedule IL-E/EITC", "schedule_il_e")) if r.get(k)]
    if L["5"] or L["29"]:
        att.append("federal Form 1040 pages 1-2" + (" and Schedule 1" if L["5"] else ""))
    return ["Sign and date page 2 (both spouses on a joint return).",
            "Attach: " + (", ".join(att) if att else "your W-2s") + ".",
            "Mail to " + (m["payment"] + f" with Form IL-1040-V and your payment of ${L['41']:,}" if L["41"] else m["no_payment"]) + "."]
