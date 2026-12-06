"""Form 8829 (2025): expenses for business use of your home, or the simplified method (Schedule C, line 30).
Gives Schedule C line 30 and, for itemizers, the business share of mortgage interest and real estate taxes to take off
Schedule A. Standard library only; whole dollars, rounded half up."""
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


def pct(x):
    """A percentage to two places (0.3425 = 34.25%), rounded half up."""
    return D(x).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def gross_income_limit(line_29, home_gain=0, other_loss=0):
    """Form 8829 line 8 / Simplified Method Worksheet line 1: Schedule C line 29, plus gain from the business use of the home,
    minus loss from the business not derived from the business use of the home."""
    return dollars(line_29) + dollars(home_gain) - dollars(other_loss)


def average_square_feet(monthly, c):
    """Pub. 587: add the allowable square feet for each of the 12 months (no month over 300; a month with fewer than 15 days
    of qualified use counts as 0, so enter 0 for it) and divide by 12."""
    cap = c["simplified_max_square_feet"]["value"]
    if len(monthly) != 12:
        raise ValueError("monthly square feet needs 12 values")
    return dollars(D(sum(min(cap, dollars(m)) for m in monthly)) / 12)


def simplified(h, line_29, c):
    """Simplified Method Worksheet (2025 Instructions for Schedule C, line 30)."""
    L = {"1": gross_income_limit(line_29, h.get("home_gain"), h.get("other_loss"))}
    cap = c["simplified_max_square_feet"]["value"]
    L["2"] = average_square_feet(h["monthly_square_feet"], c) if h.get("monthly_square_feet") else min(cap, dollars(h.get("business_square_feet")))
    L["3a"] = dollars(c["simplified_rate"]["value"])
    frac = D(h["daycare_hours"]) / D(h["daycare_hours_available"]) if h.get("daycare_not_exclusive") else D(1)
    L["3b"] = str(frac.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)) if h.get("daycare_not_exclusive") else "1.0"
    L["3c"] = str((D(L["3a"]) * frac).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    L["4"] = dollars(D(L["2"]) * D(L["3c"]))
    L["5"] = max(0, min(L["1"], L["4"]))
    return L


def depreciation_rate(h, tax_year, c):
    first = h.get("first_business_use")   # "YYYY-MM-DD"
    if not first:
        return None
    y, m = int(first[:4]), int(first[5:7])
    if y == tax_year:
        return D(c["depreciation_rate_first_used_2025"]["value"][str(m)])
    if (y, m, int(first[8:10])) > (1993, 5, 12):
        return D(c["depreciation_rate_after_may_12_1993"]["value"])
    return None


def overall_limit(magi, st, c):
    """Schedule A State and Local Tax Deduction Worksheet steps 5-9 (the 2025 overall limit), for the Line 11 Worksheet line 8."""
    w = c["line_11_worksheet"]
    cap, floor, thr = (w[k]["by_filing_status"][st] for k in ("cap", "floor", "magi_threshold"))
    if magi <= thr:
        return cap
    return max(floor, cap - dollars(D(magi - thr) * D("0.30")))


def line_11_worksheet(h, taxes, st, c, magi=None, given_limit=None):
    """2025 Instructions for Form 8829, Line 11 Worksheet. h: income_or_sales_tax (personal), real_estate_taxes (this home: line 2),
    other_real_estate_tax, personal_property_tax. magi: line 4 of the SALT Deduction Worksheet figured with $40,000 on line 8
    (7d); given_limit: the overall limit from Step 6 of the Iteration Instructions."""
    w = c["line_11_worksheet"]
    bp = h["_bp"]
    W = {"1": dollars(h.get("income_or_sales_tax")), "2": taxes, "3": dollars(h.get("other_real_estate_tax")), "4": dollars(h.get("personal_property_tax"))}
    W["5"] = W["1"] + W["2"] + W["3"] + W["4"]
    W["6"] = dollars(D(W["2"]) * bp)
    W["7a"] = W["5"] - W["6"]
    floor, cap, thr = (w[k]["by_filing_status"][st] for k in ("floor", "cap", "magi_threshold"))
    if given_limit is not None:
        W["8"], W["path"] = dollars(given_limit), "iteration"
    elif W["5"] <= floor:
        W["8"], W["path"] = floor, "7b"
    elif W["7a"] >= cap:
        W["8"], W["path"] = floor, "7c"
    elif magi is not None:
        W["8"], W["path"] = (cap, "7d") if magi <= thr else (overall_limit(magi, st, c), "iteration")
    else:
        W["8"], W["path"] = cap, "7d_assumed"   # the caller checks the final MAGI against the threshold (7d); see the pipeline
    W["9"] = max(0, W["8"] - W["7a"])
    W["10"] = min(W["6"], W["9"])
    W["11"] = W["6"] - W["10"]
    return W


def run(facts, tax_year):
    """facts: filing_status, schedule_c_line_29, itemizing (bool), home: {
      method: "form_8829" | "simplified",
      business_square_feet, home_square_feet (or monthly_square_feet: 12 values for the simplified method),
      daycare_not_exclusive, daycare_hours, daycare_hours_available (defaults to 8,760),
      home_gain, other_loss,
      direct: {line: amount}, indirect: {line: amount} for lines 18-22 (insurance, rent, repairs, utilities, other),
      mortgage_interest_paid (on loans to buy, build or improve this home), mortgage_interest_deductible (as figured on Schedule A;
        defaults to paid), real_estate_taxes, state_local_taxes_total (income or sales + real estate + personal property);
        over $10,000 ($5,000 separate) the Line 11 Worksheet also needs income_or_sales_tax, other_real_estate_tax and personal_property_tax,
      and the top-level facts salt_magi (7d) or salt_overall_limit (Iteration Instructions step 6) when the limit is near the threshold,
      basis (smaller of adjusted basis or FMV when business use began, including land), land_value, first_business_use (YYYY-MM-DD),
      prior_operating_carryover (2024 line 43), prior_depreciation_carryover (2024 line 44),
      casualty_loss, improvements_after_business_use, stopped_or_sold_in_year, more_than_one_business}."""
    c = load_rules(tax_year)
    h = facts.get("home") or {}
    st = facts["filing_status"]
    oos, gaps, notes = [], [], []
    base = {"skill": "form-8829", "tax_year": tax_year, "rules_status": c["status"]}
    if not h:
        return {**base, "required": False, "method": None, "lines": {}, "gives_lines": {"schedule_c.line_30": 0,
                "schedule_a.mortgage_interest_business_part": 0, "schedule_a.real_estate_tax_business_part": 0},
                "carryover_to_2026": {}, "out_of_scope": [], "open_items": [], "ready": True}
    for k, why in (("casualty_loss", "Casualty losses on the home (lines 9, 29 and 35) aren't built."),
                   ("improvements_after_business_use", "Improvements placed in service after business use began need their own depreciation statement; not built."),
                   ("stopped_or_sold_in_year", "Depreciation for the year business use stopped or the home was sold isn't built."),
                   ("more_than_one_business", "Splitting the deduction among more than one business isn't built.")):
        if h.get(k):
            oos.append({"item": f"form_8829_{k}", "why": why})
    line_29 = facts["schedule_c_line_29"]
    if h.get("method") == "simplified":
        if h.get("prior_operating_carryover") or h.get("prior_depreciation_carryover"):
            notes.append("Carryovers from earlier years can't be used in a year you use the simplified method; they stay available for a later Form 8829 year.")
        L = simplified(h, line_29, c)
        ok = not oos
        return {**base, "required": True, "method": "simplified", "lines": L, "notes": notes,
                "gives_lines": {"schedule_c.line_30": L["5"] if ok else 0, "schedule_c.line_30_home_square_feet": dollars(h.get("home_square_feet")),
                                "schedule_c.line_30_business_square_feet": L["2"],
                                "schedule_a.mortgage_interest_business_part": 0, "schedule_a.real_estate_tax_business_part": 0},
                "carryover_to_2026": {}, "out_of_scope": oos, "open_items": gaps, "ready": ok}

    L = {"1": dollars(h.get("business_square_feet")), "2": dollars(h.get("home_square_feet"))}
    if not L["2"]:
        raise ValueError("home_square_feet is required")
    L["3"] = pct(D(L["1"]) / D(L["2"]))
    line6 = None
    if h.get("daycare_not_exclusive"):
        L["4"] = dollars(h.get("daycare_hours"))
        L["5"] = dollars(h.get("daycare_hours_available") or c["hours_in_year"]["value"])
        line6 = D(L["4"]) / D(L["5"])
        L["6"] = str(line6.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
        L["7"] = pct(line6 * L["3"])
    else:
        L["7"] = L["3"]
    bp = L["7"]
    h = {**h, "_bp": bp}
    L["8"] = gross_income_limit(line_29, h.get("home_gain"), h.get("other_loss"))

    itemizing = bool(facts.get("itemizing"))
    paid = dollars(h.get("mortgage_interest_paid"))
    deductible = dollars(h.get("mortgage_interest_deductible") if h.get("mortgage_interest_deductible") is not None else paid)
    taxes = dollars(h.get("real_estate_taxes"))
    a, b = {}, {}
    worksheet_11 = None
    if itemizing:
        b["10"] = deductible
        b["16"] = paid - deductible
        if dollars(h.get("state_local_taxes_total")) <= c["salt_small_amount"]["by_filing_status"][st]:
            b["11"] = taxes
        else:   # Line 11 Worksheet: the business share of real estate taxes within the SALT limit goes in column (a)
            ws = line_11_worksheet(h, taxes, st, c, facts.get("salt_magi"), facts.get("salt_overall_limit"))
            worksheet_11 = ws
            a["11"], a["17"] = ws["10"], ws["11"]
    else:
        b["16"] = paid
        b["17"] = taxes
    direct = {k: dollars(v) for k, v in (h.get("direct") or {}).items()}
    if line6 is not None:   # Pub. 587: a direct expense of a daycare area not used only for business counts for its daycare share
        direct = {k: dollars(D(v) * line6) for k, v in direct.items()}
    a.update(direct)
    for k, v in (h.get("indirect") or {}).items():
        b[k] = b.get(k, 0) + dollars(v)
    bad = [k for k in list(a) + list(b) if k not in ("10", "11", "16", "17", "18", "19", "20", "21", "22")]
    if bad:
        raise ValueError(f"Unknown Form 8829 expense lines: {bad}")
    for k in ("10", "11", "16", "17", "18", "19", "20", "21", "22"):
        if a.get(k) or b.get(k):
            L[k] = {"a": a.get(k, 0), "b": b.get(k, 0)}
    col = lambda ks, x: sum((a if x == "a" else b).get(k, 0) for k in ks)
    L["12"] = {"a": col(("10", "11"), "a"), "b": col(("10", "11"), "b")}
    L["13"] = dollars(D(L["12"]["b"]) * bp)
    L["14"] = L["12"]["a"] + L["13"]
    L["15"] = max(0, L["8"] - L["14"])
    L["23"] = {"a": col(("16", "17", "18", "19", "20", "21", "22"), "a"), "b": col(("16", "17", "18", "19", "20", "21", "22"), "b")}
    L["24"] = dollars(D(L["23"]["b"]) * bp)
    L["25"] = dollars(h.get("prior_operating_carryover"))
    L["26"] = L["23"]["a"] + L["24"] + L["25"]
    L["27"] = min(L["15"], L["26"])
    L["28"] = L["15"] - L["27"]

    # Part III
    if h.get("basis"):
        L["37"] = dollars(h["basis"])
        L["38"] = dollars(h.get("land_value"))
        L["39"] = L["37"] - L["38"]
        L["40"] = dollars(D(L["39"]) * bp)
        rate = depreciation_rate(h, tax_year, c)
        if rate is None:
            if h.get("first_business_use"):
                oos.append({"item": "form_8829_old_home_depreciation", "why": "Home first used for business before May 13, 1993: its depreciation rate comes from Pub. 534 or Pub. 946; not built."})
            else:
                gaps.append({"gap_id": "8829_first_business_use", "question": "When did you first use this home for business (month and year)? The depreciation rate depends on it."})
            rate = D(0)
        L["41"] = str((rate * 100).quantize(Decimal("0.001")))
        L["42"] = dollars(D(L["40"]) * rate)
        if (h.get("first_business_use") or "")[:4] == str(tax_year):
            notes.append("First business use of the home this year: attach Form 4562 (don't put line 42 on Schedule C line 13).")
    elif h.get("owns_home", True) and not b.get("19"):
        gaps.append({"gap_id": "8829_basis", "question": "To figure depreciation of the business part of your home: what did the home cost (or its value when you started using it for business, if lower), and how much of that is the land?"})
    L["29"] = 0
    L["30"] = L.get("42", 0)
    L["31"] = dollars(h.get("prior_depreciation_carryover"))
    L["32"] = L["29"] + L["30"] + L["31"]
    L["33"] = min(L["28"], L["32"])
    L["34"] = L["14"] + L["27"] + L["33"]
    L["35"] = 0
    L["36"] = L["34"] - L["35"]
    L["43"] = max(0, L["26"] - L["27"])
    L["44"] = max(0, L["32"] - L["33"])
    L["3"], L["7"] = f"{L['3'] * 100:.2f}%", f"{bp * 100:.2f}%"

    # Itemizers: the business part of lines 10 and 11 moves from Schedule A to this form.
    sa_int = dollars(D(b.get("10", 0)) * bp) if itemizing else 0
    sa_tax = (worksheet_11["6"] if worksheet_11 else dollars(D(b.get("11", 0)) * bp)) if itemizing else 0
    ok = not oos and not [g for g in gaps if "question" in g]
    return {**base, "required": True, "method": "form_8829", "lines": L, "notes": notes,
            "gives_lines": {"schedule_c.line_30": L["36"] if ok else 0,
                            "schedule_a.mortgage_interest_business_part": sa_int if ok else 0,
                            "schedule_a.real_estate_tax_business_part": sa_tax if ok else 0},
            "carryover_to_2026": {"operating_expenses": L["43"], "excess_casualty_and_depreciation": L["44"]},
            "line_11_worksheet": worksheet_11,
            "out_of_scope": oos, "open_items": gaps, "ready": ok}
