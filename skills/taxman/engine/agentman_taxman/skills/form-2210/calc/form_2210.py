"""Form 2210 (2025): underpayment of estimated tax by individuals, regular method.

Part I (required annual payment), Part II (which boxes apply), Part III Section A (underpayment by due date, with
withholding treated as paid evenly on the four due dates) and the Section B Penalty Worksheet (7% a year in all four
2025-2026 rate periods, days counted per payment). Standard library only.

Schedule AI (annualized income installment method, box C): Part I lines 1-27 and Part II lines 28-36 for individuals; the
deductible part of SE tax on line 1 is annualized SE tax divided by 8, 4.8, 3, 2 (Pub. 505 (2025) Worksheet 2-7, lines 42-43).

Not built (refers out): Schedule AI periods with qualified dividends or capital gains (the instructions don't say how to
annualize them on line 14), withholding on the actual dates (box D), farmers and fishers (Form 2210-F), the section 1062
farmland election, fiscal years, Form 1040-NR column rules."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
CENT = Decimal("0.01")


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def D(x):
    return Decimal(str(x or 0))


def cents(x):
    return D(x).quantize(CENT, rounding=ROUND_HALF_UP)


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def effective_date(d, due_dates):
    """A payment made on the next business day after a due date that falls on a weekend counts as made on the due date."""
    d = date.fromisoformat(d) if isinstance(d, str) else d
    for due in due_dates:
        nd = date.fromisoformat(due)
        if nd.weekday() >= 5 and nd < d:
            nxt = nd
            while nxt.weekday() >= 5:
                nxt += timedelta(days=1)
            if d == nxt:
                return nd
    return d


def part_i(f, c):
    """Lines 1-9. f: tax_after_credits (Form 1040 line 22), other_taxes (the Schedule 2 lines the instructions list for line 2),
    refundable_credits, withholding (Form 1040 line 25d plus Schedule 3 line 11), prior_year_tax (2024 tax figured as the
    line 8 instructions say), prior_year_agi, prior_year_return_full_year (False: no 2024 return or a short year)."""
    L = {"1": dollars(f.get("tax_after_credits")), "2": dollars(f.get("other_taxes")), "3": -dollars(f.get("refundable_credits"))}
    L["4"] = L["1"] + L["2"] + L["3"]
    L["5"] = cents(D(L["4"]) * D(c["current_year_share"]["value"]))
    L["6"] = dollars(f.get("withholding"))
    L["7"] = L["4"] - L["6"]
    if f.get("prior_year_return_full_year", True) and f.get("prior_year_tax") is not None:
        st = f["filing_status"]
        share = c["prior_year_share"]["high_income_value"] if dollars(f.get("prior_year_agi")) > c["prior_year_share"]["high_income_agi"]["by_filing_status"][st] \
            else c["prior_year_share"]["value"]
        L["8"] = cents(D(dollars(f["prior_year_tax"])) * D(share))
        L["9"] = min(L["5"], L["8"])
    else:
        L["9"] = L["5"]
    return L


def schedule_ai(ai, L9, c, taxfn):
    """Schedule AI. ai: periods [4 x {income (total income less adjustments other than the SE tax deduction, from January 1 to the
    period end), itemized_deductions, se_net_profit (all trades or businesses), ss_wages (wages subject to social security tax,
    plus Form 4137/8919 line 10), qbi_deduction (figured on the annualized amounts), other_taxes, credits}], itemizing (bool),
    standard_deduction, qbi_from_se (bool: line 9 is Form 8995 on the annualized self-employment profit, with no other QBI items). taxfn(taxable_income) -> tax. Returns (columns, line 27 amounts)."""
    a = c["schedule_ai"]
    cols, prev = [], None
    for i, p in enumerate(ai["periods"]):
        A = {}
        # Part II: annualized self-employment tax
        ne = D(p.get("se_net_profit")) * D(a["net_earnings_factor"])
        A["28"] = dollars(ne) if ne >= a["se_minimum"] else 0
        A["29"] = a["ss_limit"][i]; A["30"] = dollars(p.get("ss_wages")); A["31"] = max(0, A["29"] - A["30"])
        A["32"] = a["se_ss_factor"][i]; A["33"] = dollars(D(A["32"]) * min(A["28"], A["31"]))
        A["34"] = a["se_medicare_factor"][i]; A["35"] = dollars(D(A["28"]) * D(A["34"]))
        A["36"] = A["33"] + A["35"]
        A["se_deduction"] = dollars(D(A["36"]) / D(a["se_deduction_divisor"][i]))
        # Part I
        A["1"] = dollars(p.get("income")) - A["se_deduction"]
        A["2"] = a["annualization"][i]; A["3"] = dollars(D(A["1"]) * D(A["2"]))
        A["4"] = dollars(p.get("itemized_deductions")) if ai.get("itemizing") else 0
        A["5"] = A["2"]; A["6"] = dollars(D(A["4"]) * D(A["5"]))
        A["7"] = dollars(ai.get("standard_deduction"))
        A["8"] = max(A["6"], A["7"])
        if ai.get("qbi_from_se"):   # Form 8995 (below the threshold, no other QBI items) on the annualized amounts: 20% of the smaller of
            qbi = dollars((D(p.get("se_net_profit")) - A["se_deduction"]) * D(A["2"]))   # QBI (profit less the SE tax deduction) and
            A["9"] = dollars(D("0.20") * max(0, min(qbi, A["3"] - A["8"])))           # taxable income before the deduction
        else:
            A["9"] = dollars(p.get("qbi_deduction"))
        A["10"] = A["8"] + A["9"]; A["11"] = A["3"] - A["10"]; A["12"] = 0; A["13"] = max(0, A["11"] - A["12"])
        A["14"] = dollars(taxfn(A["13"]))
        A["15"] = A["36"]; A["16"] = dollars(p.get("other_taxes"))
        A["17"] = A["14"] + A["15"] + A["16"]
        A["18"] = dollars(p.get("credits")); A["19"] = max(0, A["17"] - A["18"])
        A["20"] = a["applicable_percentage"][i]; A["21"] = cents(D(A["19"]) * D(A["20"]))
        A["22"] = sum((x["27"] for x in cols), D(0)); A["23"] = max(D(0), A["21"] - A["22"])
        A["24"] = cents(D(L9) * D("0.25"))
        if prev:
            A["25"] = prev["26"] - prev["27"]
        A["26"] = A["24"] + A.get("25", D(0))
        A["27"] = min(A["23"], A["26"])
        cols.append(A); prev = A
    return cols, [x["27"] for x in cols]


def section_a(L9, withholding, payments, c, installments=None, extra_column_d=0):
    """Part III lines 10-18 for columns (a)-(d). payments: [(date, amount)] of estimated tax (not withholding);
    extra_column_d: tax paid with a return filed by January 31, 2026 (line 11, column (d))."""
    due = c["due_dates"]["value"]
    w4 = D(withholding) / 4
    cols = []
    prev = None
    for i, (lo, hi) in enumerate(c["column_windows"]["value"]):
        lo, hi = date.fromisoformat(lo), date.fromisoformat(hi)
        col = {"10": cents(installments[i]) if installments else cents(D(L9) * D("0.25"))}
        col["11"] = cents(w4 + sum(D(a) for d, a in payments if lo <= effective_date(d, due) <= hi) + (D(extra_column_d) if i == 3 else 0))
        if i == 0:
            col["15"] = col["11"]
        else:
            col["12"] = prev["18"]
            col["13"] = col["11"] + col["12"]
            col["14"] = prev["16"] + prev["17"]
            col["15"] = max(D(0), col["13"] - col["14"])
        col["16"] = (col.get("14", D(0)) - col.get("13", D(0))) if (i > 0 and col["15"] == 0) else D(0)
        col["17"] = col["10"] - col["15"] if col["10"] >= col["15"] else D(0)
        col["18"] = col["15"] - col["10"] if col["15"] > col["10"] else D(0)
        cols.append(col)
        prev = col
    return cols


def penalty_worksheet(cols, payments, c, end=None):
    """Applies each estimated payment, in date order, to the earliest unpaid underpayment whose due date is before the payment
    date (worksheet line 1b), and figures the penalty for each piece by rate period (lines 2-13)."""
    due = [date.fromisoformat(x) for x in c["due_dates"]["value"]]
    periods = [(date.fromisoformat(p["start"]), date.fromisoformat(p["end"]), D(p["rate"])) for p in c["rate_periods"]["value"]]
    days_year = c["rate_periods"]["days_in_year"]
    last = date.fromisoformat(c["rate_periods"]["value"][-1]["end"])
    owed = [D(col["17"]) for col in cols]
    pieces = []                                   # (column, amount, paid_on)
    for d, a in sorted(((effective_date(d, c["due_dates"]["value"]), D(a)) for d, a in payments), key=lambda x: x[0]):
        left = a
        for j in range(4):
            if left <= 0:
                break
            if owed[j] > 0 and due[j] < d:
                use = min(owed[j], left)
                pieces.append((j, use, d))
                owed[j] -= use
                left -= use
    for j in range(4):
        if owed[j] > 0:
            pieces.append((j, owed[j], last))
    rows, total = [], D(0)
    for j, amt, paid in pieces:
        row = {"column": "abcd"[j], "amount": cents(amt), "paid": paid.isoformat() if paid != last else None, "periods": []}
        for k, (p_start, p_end, rate) in enumerate(periods):
            start = max(due[j], p_start)
            stop = min(paid, p_end)
            days = (stop - start).days
            if days <= 0:
                continue
            pen = cents(amt * days / days_year * rate)
            row["periods"].append({"rate_period": k + 1, "days": days, "penalty": pen})
            total += pen
        rows.append(row)
    return rows, cents(total)


def run(facts, tax_year, taxfn=None):
    """facts: filing_status, tax_after_credits, other_taxes, refundable_credits, withholding, prior_year_tax, prior_year_agi,
    prior_year_return_full_year, prior_year_no_liability (2024 tax was zero, a full 12-month year, citizen or resident all year),
    estimated_payments [{date, amount}] (include a 2024 overpayment applied to 2025, dated 2025-04-15), balance_paid_with_return
    {date, amount} (the payment with the return; dated the filing date or April 15, 2026, whichever is earlier),
    joint_one_year_only (filed jointly for 2024 or 2025 but not both), waiver ("full" or an amount, with a reason: retired after
    62, disabled, casualty or disaster), annualized_income, actual_withholding_dates, farmer_or_fisher, section_1062_election."""
    c = load_rules(tax_year)
    base = {"skill": "form-2210", "tax_year": tax_year, "rules_status": c["status"]}
    oos = []
    ai = facts.get("annualized_income")
    if ai and (not isinstance(ai, dict) or taxfn is None):
        oos.append({"item": "form_2210_annualized_income", "why": "Schedule AI needs the income, deductions and payments by period (and a tax function)."})
        ai = None
    elif ai and any(D(p.get("qualified_dividends")) or D(p.get("net_capital_gain")) for p in ai.get("periods", [])):
        oos.append({"item": "form_2210_schedule_ai_capital_gains", "why": "Schedule AI with qualified dividends or capital gains in a period isn't built (line 14 annualization isn't stated in the instructions)."})
        ai = None
    for k, why in (("actual_withholding_dates", "Treating withholding as paid on the actual dates (box D) isn't built."),
                   ("farmer_or_fisher", "Farmers and fishers use Form 2210-F, which isn't built."),
                   ("section_1062_election", "The section 1062 farmland election relief (Notice 2026-3) isn't built.")):
        if facts.get(k):
            oos.append({"item": f"form_2210_{k}", "why": why})
    none = lambda why, L=None: {**base, "required": False, "penalty": 0, "reason": why, "lines": L or {}, "boxes": [],
                                "file_form_2210": False, "gives_lines": {"form_1040.line_38": 0},
                                "out_of_scope": oos, "open_items": [], "ready": not oos}
    if facts.get("prior_year_no_liability"):
        return none(f"No tax liability for {tax_year - 1} (full 12-month year, citizen or resident all year): no penalty.")
    min_owed = c["minimum_owed"]["value"]
    L = part_i(facts, c)
    if L["4"] < min_owed or L["7"] < min_owed:
        return none("Line 4 or line 7 is less than $1,000: no penalty.", L)
    boxes = []
    if facts.get("joint_one_year_only") and "8" in L and L["8"] < L["5"]:
        boxes.append("E")
    if D(L["9"]) <= L["6"]:
        r = none("Withholding (line 6) is at least the required annual payment (line 9): no penalty.", L)
        return {**r, "boxes": boxes, "file_form_2210": bool(boxes)}
    w = facts.get("waiver")
    if w == "full":
        boxes.append("A")
    elif w:
        boxes.append("B")
    payments = [(p["date"], p["amount"]) for p in facts.get("estimated_payments") or []]
    ret = facts.get("balance_paid_with_return")
    jan31 = date.fromisoformat(c["return_payment_by_january_31"]["value"])
    early = bool(ret) and date.fromisoformat(ret["date"]) <= jan31   # line 11, column (d): return filed and tax paid by January 31, 2026
    ai_cols = None
    if ai:   # box C: Schedule AI installments replace 25% of line 9 in every column (i2210: all due dates)
        ai_cols, inst = schedule_ai(ai, L["9"], c, taxfn)
        cols_reg = section_a(L["9"], L["6"], payments, c, extra_column_d=ret["amount"] if early else 0)
        cols = section_a(L["9"], L["6"], payments, c, installments=inst, extra_column_d=ret["amount"] if early else 0)
        pen_reg = penalty_worksheet(cols_reg, payments + ([(ret["date"], ret["amount"])] if ret else []), c)[1]
        pen_ai = penalty_worksheet(cols, payments + ([(ret["date"], ret["amount"])] if ret else []), c)[1]
        if pen_ai < pen_reg:
            boxes.append("C")
        else:   # Schedule AI doesn't lower the penalty: use the regular method
            ai_cols, cols = None, cols_reg
    else:
        cols = section_a(L["9"], L["6"], payments, c, extra_column_d=ret["amount"] if early else 0)
    if all(col["17"] == 0 for col in cols):
        return {**none("No underpayment on line 17 in any column.", L), "lines": {**L, "part_iii": cols, "schedule_ai": ai_cols}, "boxes": boxes, "file_form_2210": bool(boxes)}
    pays = payments + ([(ret["date"], ret["amount"])] if ret else [])
    rows, pen = penalty_worksheet(cols, pays, c)
    if "A" in boxes:
        return {**base, "required": True, "penalty": 0, "reason": "Full waiver requested (box A): file page 1 with a statement and documentation; the IRS decides.",
                "lines": {**L, "part_iii": cols}, "worksheet": rows, "penalty_before_waiver": pen, "boxes": boxes, "file_form_2210": True,
                "gives_lines": {"form_1040.line_38": 0}, "out_of_scope": oos, "open_items": [], "ready": not oos}
    waived = cents(min(D(w), pen)) if "B" in boxes else D(0)
    line19 = dollars(pen - waived)
    return {**base, "required": True, "penalty": line19, "reason": None, "lines": {**L, "part_iii": cols, "19": line19, "schedule_ai": ai_cols},
            "worksheet": rows, "penalty_before_waiver": pen, "waived": waived, "boxes": boxes,
            "file_form_2210": bool(boxes), "gives_lines": {"form_1040.line_38": line19},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
