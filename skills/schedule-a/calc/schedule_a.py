"""Schedule A (itemized deductions). Rules per tax year live in rules/{year}/.

Deterministic. Standard library only. No network. Whole dollars, rounded
half up. Values are computed under plain names, then mapped to that year's
official line numbers from rules/{year}/lines.json.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def load_rules(tax_year):
    base = os.path.join(_HERE, "..", "rules", str(tax_year))
    if not os.path.isdir(base):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(os.path.join(base, "constants.json")) as f:
        c = json.load(f)
    with open(os.path.join(base, "lines.json")) as f:
        d = json.load(f)
        d["lines"] = [dict(zip(d["row_format"], r)) for r in d["lines"]]
        return c, d


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _c(c, name, status=None):
    item = c[name]
    return item["by_filing_status"][status] if "by_filing_status" in item else item["value"]


def medical(expenses, agi, c):
    exp, floor = dollars(expenses), dollars(D(dollars(agi)) * D(_c(c, "medical_floor_rate")))
    return {"medical_expenses": exp, "agi": dollars(agi), "medical_floor": floor, "medical_allowed": max(0, exp - floor)}


def salt(income_or_sales_tax, real_estate_tax, personal_property_tax, agi, status, c, excluded_foreign_income=0):
    """State and Local Tax Deduction Worksheet. excluded_foreign_income is
    Puerto Rico, foreign earned income, housing and American Samoa exclusions."""
    a, b, p = dollars(income_or_sales_tax), dollars(real_estate_tax), dollars(personal_property_tax)
    total = a + b + p
    out = {"salt_income_or_sales": a, "salt_real_estate": b, "salt_personal_property": p, "salt_total": total}
    if total <= _c(c, "salt_small_amount", status):          # step 1
        out["salt_allowed"] = total
        return out
    cap = _c(c, "salt_cap")                                   # step 1
    magi = dollars(agi) + dollars(excluded_foreign_income)    # steps 2-4
    threshold = _c(c, "salt_magi_threshold", status)          # step 5
    if magi > threshold:                                      # steps 6-8
        cap = dollars(D(cap) - D(magi - threshold) * D(_c(c, "salt_phase_down_rate")))
    limit = max(cap, _c(c, "salt_floor"))                     # step 9
    if status == "mfs":                                       # step 10
        limit = dollars(D(limit) / 2)
    out["salt_allowed"] = min(limit, total)
    return out


def mortgage_insurance(premiums, agi, status, c):
    """Cut 10% for each $1,000 ($500 married filing separately), or part of
    it, that income is over the threshold. Only in years that allow it."""
    p = dollars(premiums)
    if p == 0 or not c["features"]["mortgage_insurance"]:
        return 0
    over = dollars(agi) - _c(c, "mip_agi_threshold", status)
    if over <= 0:
        return p
    steps = (D(over) / D(_c(c, "mip_step", status))).to_integral_value(rounding=ROUND_CEILING)
    return dollars(D(p) * (1 - min(Decimal(1), steps * D(_c(c, "mip_step_rate")))))


def average_balance_from_interest(interest, rate):
    """Pub. 936, Table 1 average balance method: interest paid for the year divided by the annual interest rate
    (the lowest rate if it varied). Only for a mortgage with no prepaid points and interest paid at least monthly."""
    return dollars(D(interest) / D(rate))

def table_1(grandfathered, before_2017, after_2017, interest, status, c, other_use=0):
    """Pub. 936 (2025) Table 1: qualified loan limit (Part I) and deductible home mortgage interest (Part II).
    grandfathered: average balance of debt from before October 14, 1987 (line 1); before_2017: home acquisition debt from
    October 14, 1987 to December 15, 2017 (line 2); after_2017: home acquisition debt after December 15, 2017 (line 7);
    interest: interest paid on all of them (line 13: lender statements plus other qualifying interest, no points or insurance)."""
    L = {1: dollars(grandfathered), 2: dollars(before_2017), 3: _c(c, "mortgage_debt_limit_before_2017_12_16", status)}
    L[4] = max(L[1], L[3]); L[5] = L[1] + L[2]; L[6] = min(L[4], L[5])
    post, lim = dollars(after_2017), _c(c, "mortgage_debt_limit_after_2017", status)
    if not post or L[6] >= lim:
        L[11] = L[6]
    else:
        L[7], L[8] = post, lim
        L[9] = max(L[6], L[8]); L[10] = L[6] + L[7]; L[11] = min(L[9], L[10])
    L[12] = L[1] + L[2] + post + dollars(other_use)   # all home mortgages, including debt not used to buy, build or improve the home
    L[13] = dollars(interest)
    if L[11] >= L[12]:
        L["deductible"] = L[13]
        return L
    r = (D(L[11]) / D(L[12])).quantize(D("0.001"), rounding=ROUND_HALF_UP)
    L[14] = f"{r:.3f}"
    L[15] = dollars(D(L[13]) * r)
    L[16] = L[13] - L[15]
    L["deductible"] = L[15]
    return L

def points_this_year(pt):
    """Pub. 936 (2025), Points. pt: amount (points charged, as prepaid interest; leave out service charges), seller_paid (points
    the seller paid), purpose ("buy_main_home"|"improve_main_home"|"refinance"|"second_home"), meets_tests (the tests to deduct
    in the year paid), funds_provided (down payment and other funds you provided at or before closing, not borrowed from the lender),
    improve_share (refinance: share of the proceeds used to improve the main home), loan_months, payments_this_year,
    first_year (bool: the year the points were paid), prior_deducted, paid_off_this_year, same_lender_refinance.
    Returns (deductible this year, amount left to spread over the loan)."""
    total = dollars(pt.get("amount")) + dollars(pt.get("seller_paid"))
    purpose = pt.get("purpose", "buy_main_home")
    full = 0
    if pt.get("first_year", True) and pt.get("meets_tests"):
        if purpose == "buy_main_home":
            full = min(total, dollars(pt.get("funds_provided")) + dollars(pt.get("seller_paid"))) if pt.get("funds_provided") is not None else total
        elif purpose == "improve_main_home":
            full = total
        elif purpose == "refinance" and pt.get("improve_share"):
            full = dollars(D(total) * D(pt["improve_share"]))
    spread = total - full
    if not spread:
        return full, 0
    if pt.get("paid_off_this_year") and not pt.get("same_lender_refinance"):
        return full + spread - dollars(pt.get("prior_deducted")), 0
    if not pt.get("loan_months"):
        raise ValueError("points to spread need loan_months and payments_this_year")
    this = dollars(D(spread) / D(pt["loan_months"]) * D(pt.get("payments_this_year") or 0))
    this = min(this, spread - dollars(pt.get("prior_deducted")))
    return full + this, spread - dollars(pt.get("prior_deducted")) - this


def allocate_line_16(line_13, line_12, line_16, uses):
    """Pub. 936 Table 1 line 16: interest that isn't home mortgage interest. Each activity that received mortgage proceeds can take
    up to line 13 x (its share of line 12); allocated here to business, then rental, then investment (any order is allowed).
    uses: {activity: average balance allocated to it}. Returns {activity: interest}; what's left is personal (not deductible)."""
    out, left = {}, dollars(line_16)
    for act in ("business", "rental", "investment"):
        if uses.get(act) and left:
            cap = dollars(D(line_13) * D(uses[act]) / D(line_12)) if line_12 else 0
            out[act] = min(left, cap)
            left -= out[act]
    out["personal"] = left
    return out


def mixed_use_average(start_month, balances, payments):
    """Pub. 936, Mixed-use mortgages: each month's balance per category (home_equity: not used for the home; grandfathered;
    acquisition) after that month's principal payment, applied first to home equity, then grandfathered, then acquisition.
    balances: proceeds by category when the loan began (or at January 1); payments: 12 monthly principal payments.
    Returns each category's average balance for Table 1."""
    bal = {k: D(balances.get(k, 0)) for k in ("home_equity", "grandfathered", "acquisition")}
    tot = {k: D(0) for k in bal}
    for m in range(1, 13):
        if m < start_month:
            continue
        pay = D(payments[m - 1] or 0)
        for k in ("home_equity", "grandfathered", "acquisition"):
            take = min(pay, bal[k]); bal[k] -= take; pay -= take
        for k in bal:
            tot[k] += bal[k]
    return {k: dollars(v / 12) for k, v in tot.items()}


def charity_simple(cash, noncash, agi, c):
    """Simple case only: this year's gifts to public charities, no carryover.
    In years with the floor, only giving above 0.5% of income counts."""
    cash, noncash = dollars(cash), dollars(noncash)
    floor = dollars(D(dollars(agi)) * D(_c(c, "charity_floor_rate"))) if c["features"]["charity_floor"] else 0
    allowed = max(0, cash + noncash - floor)
    return {"gifts_cash": cash, "gifts_noncash": noncash, "gifts_allowed": allowed, "gifts_carryover": 0, "gifts_total": allowed, "_floor": floor}


CATS = ("cash60", "noncash50", "other30", "cg30", "cg20")


def worksheet_2(agi, x):
    """Pub. 526 (2025) Worksheet 2, Applying the Deduction Limits, lines 4-41 (qualified conservation contributions, lines
    1-2 and 42-51, aren't built). x: amounts for lines 4-10. Returns every line; negative results are entered as 0."""
    W = {k: dollars(x.get(k)) for k in ("4", "5", "6", "7", "8", "9", "10")}
    W["11"] = dollars(agi)
    a = D(W["11"])
    p = lambda r: dollars(a * D(r))
    W["12"] = p("0.6") if W["10"] else 0
    W["13"] = min(W["10"], W["12"]) if W["10"] else 0
    W["14"] = W["10"] - W["13"]
    if W["9"]:
        W["15"] = p("0.5"); W["16"] = max(0, W["15"] - W["13"]); W["17"] = min(W["9"], W["16"]); W["18"] = W["9"] - W["17"]
    else:
        W["15"] = W["16"] = W["17"] = W["18"] = 0
    if W["5"] or W["7"]:
        W["19"] = p("0.5"); W["20"] = W["8"] + W["9"] + W["10"]; W["21"] = max(0, W["19"] - W["20"]); W["22"] = p("0.3")
        W["23"] = W["5"] + W["7"]; W["24"] = min(W["21"], W["22"], W["23"]); W["25"] = W["23"] - W["24"]
    else:
        for k in ("19", "20", "21", "22", "23", "24", "25"): W[k] = 0
    if W["8"]:
        W["26"] = p("0.5"); W["27"] = W["9"] + W["10"]; W["28"] = max(0, W["26"] - W["27"]); W["29"] = p("0.3")
        W["30"] = min(W["8"], W["28"], W["29"]); W["31"] = W["8"] - W["30"]
    else:
        for k in ("26", "27", "28", "29", "30", "31"): W[k] = 0
    if W["4"] or W["6"]:
        W["32"] = p("0.5"); W["33"] = W["13"] + W["17"] + W["24"] + W["30"]; W["34"] = max(0, W["32"] - W["33"])
        W["35"] = p("0.3"); W["36"] = max(0, W["35"] - W["24"]); W["37"] = max(0, W["35"] - W["30"]); W["38"] = p("0.2")
        W["39"] = W["4"] + W["6"]; W["40"] = min(W["34"], W["36"], W["37"], W["38"], W["39"]); W["41"] = W["39"] - W["40"]
    else:
        for k in ("32", "33", "34", "35", "36", "37", "38", "39", "40", "41"): W[k] = 0
    W["52"] = W["13"] + W["17"] + W["24"] + W["30"] + W["40"]
    return W


def charity_limits(facts, agi, tax_year):
    """Gifts to charity under the AGI percentage limits (Pub. 526, 2025). Current-year gifts by kind and organization, plus
    carryovers [{category, year, amount}] (categories: cash60, noncash50, other30, cg30, cg20). Carryovers are added to their
    category's line; within a category this year's gifts are used first, then carryovers, oldest first (Pub. 526, Carryovers).
    A carryover lasts 5 years. Returns Schedule A lines 11-14 and the carryover to next year."""
    g = lambda k: dollars(facts.get(k))
    elect = bool(facts.get("charity_elect_50_percent_limit"))     # capital gain property reduced by appreciation (generally to basis)
    cur = {"cash60": g("charitable_cash"), "noncash50": g("charitable_noncash") + (g("charitable_capital_gain_50_basis") if elect else 0),
           "other30": g("charitable_cash_other_orgs") + g("charitable_noncash_other_orgs") + g("charitable_for_use_of"),
           "cg30": 0 if elect else g("charitable_capital_gain_50"),
           "cg20": g("charitable_capital_gain_other_orgs") + g("charitable_capital_gain_for_use_of")}
    carry = [dict(x) for x in (facts.get("charity_carryovers") or []) if int(x["year"]) >= tax_year - 5 and dollars(x["amount"])]
    tot = {k: cur[k] + sum(dollars(x["amount"]) for x in carry if x["category"] == k) for k in CATS}
    x = {"10": tot["cash60"], "9": tot["noncash50"], "8": tot["cg30"],
         "5": g("charitable_for_use_of"), "7": tot["other30"] - g("charitable_for_use_of"),
         "4": g("charitable_capital_gain_for_use_of"), "6": tot["cg20"] - g("charitable_capital_gain_for_use_of")}
    W = worksheet_2(agi, x)
    allowed = {"cash60": W["13"], "noncash50": W["17"], "other30": W["24"], "cg30": W["30"], "cg20": W["40"]}
    line11 = line12 = line13 = 0
    out = []
    for k in CATS:
        left = allowed[k]
        use_cur = min(left, cur[k]); left -= use_cur
        cash_part = {"cash60": use_cur, "other30": min(use_cur, g("charitable_cash_other_orgs"))}.get(k, 0)
        line11 += cash_part; line12 += use_cur - cash_part
        if cur[k] - use_cur:
            out.append({"category": k, "year": tax_year, "amount": cur[k] - use_cur})
        for co in sorted((y for y in carry if y["category"] == k), key=lambda y: int(y["year"])):
            u = min(left, dollars(co["amount"])); left -= u; line13 += u
            rest = dollars(co["amount"]) - u
            if rest and int(co["year"]) > tax_year - 5:
                out.append({"category": k, "year": int(co["year"]), "amount": rest})
    expired = sum(dollars(co["amount"]) for co in carry) + sum(cur.values()) - (line11 + line12 + line13) - sum(o["amount"] for o in out)
    return {"gifts_cash": line11, "gifts_noncash": line12, "gifts_carryover": line13, "gifts_total": line11 + line12 + line13,
            "_floor": 0, "_worksheet_2": W, "_carryover_out": out, "_expired": expired}


def overall_limit(total_before, income_before_itemized, status, c):
    """Years with the high-income limit: cut the total by 2/37 of the smaller
    of the total or the income above where the top rate starts."""
    if not c["features"]["overall_limit"] or income_before_itemized <= _c(c, "overall_limit_screen"):
        return 0
    excess = max(0, income_before_itemized - _c(c, "top_bracket_start", status))
    num, den = _c(c, "overall_limit_fraction").split("/")
    return dollars(D(min(total_before, excess)) * D(num) / D(den))


def run(facts, tax_year):
    """facts: plain dict (see contract.json). Returns values by plain name,
    the same values by official line number, and anything referred out."""
    c, lines_def = load_rules(tax_year)
    status = facts["filing_status"]
    if status not in STATUSES:
        raise ValueError(f"filing_status must be one of {STATUSES}")
    agi = facts["adjusted_gross_income"]
    feat = c["features"]
    oos, gaps = [], []
    g = lambda k: facts.get(k, 0) or 0

    t1_keys = ("mortgage_avg_grandfathered", "mortgage_avg_before_2017_12_16", "mortgage_avg_after_2017_12_15")
    use_t1 = any(facts.get(k) is not None for k in t1_keys) or bool(facts.get("mortgage_avg_other_use"))
    if not use_t1 and g("mortgage_average_balance") > _c(c, "mortgage_debt_limit_after_2017", status):
        gaps.append({"gap_id": "mortgage_loan_dates", "question": "Your home loans may be over the limit for fully deductible interest. For each loan on your main or second home: when was it taken out, and what was its average balance in the year?"})
    if facts.get("mortgage_not_all_for_home") and not facts.get("mortgage_avg_other_use"):
        gaps.append({"gap_id": "mortgage_other_use", "question": "Part of a home loan wasn't used to buy, build or improve the home. For each loan: its average balance for the year split between the home and the other use (and what that use was: business, rental, investment or personal), and the interest paid."})
    ws2 = feat.get("charity_worksheet_2", False)
    if g("charity_carryover") and not ws2:
        oos.append({"item": "charity_carryover", "why": "Gifts carried over from earlier years need the full limits calculation, which is not built yet."})
    if facts.get("charity_special_gifts") and not ws2:
        oos.append({"item": "charity_special_gifts", "why": "Gifts of appreciated property, or gifts to private foundations, follow different limits that are not built yet."})
    if g("charity_carryover") and ws2:
        gaps.append({"gap_id": "charity_carryover_detail", "question": "For the charity carryover from earlier years: which year was each amount from, and what kind of gift and organization was it (cash or property, a public charity or a private foundation)?"})
    if facts.get("charity_special_gifts") and ws2 and not any(g(k) for k in ("charitable_capital_gain_50", "charitable_capital_gain_other_orgs", "charitable_noncash_other_orgs", "charitable_cash_other_orgs")):
        gaps.append({"gap_id": "charity_special_gifts_detail", "question": "For gifts of property that went up in value, or to private foundations: how much went to each kind of organization, and was it capital gain property?"})
    if facts.get("qualified_conservation_contribution"):
        oos.append({"item": "charity_qualified_conservation", "why": "Qualified conservation contributions (Pub. 526 Worksheet 2 lines 1-2 and 42-51) aren't built."})
    if not ws2 and dollars(g("charitable_cash")) + dollars(g("charitable_noncash")) > D(dollars(agi)) * D(_c(c, "charity_simple_case_max_share_of_agi")):
        oos.append({"item": "charity_large_share_of_income", "why": "Gifts are a large share of income, so percentage limits may apply. That calculation is not built yet."})
    if g("other_itemized_deductions"):
        oos.append({"item": "other_itemized_deductions", "why": "The less common listed deductions are not built yet."})
    if g("gambling_losses") and feat["gambling"] == "not_supported":
        oos.append({"item": "gambling_losses", "why": "The gambling loss rule changed for this year and is not built yet."})
    if g("mortgage_insurance_premiums") and not feat["mortgage_insurance"]:
        gaps.append({"gap_id": "mortgage_insurance_not_deductible", "note": f"Mortgage insurance premiums are not deductible for {tax_year}. Left out."})
    if g("medical_miles") and _c(c, "medical_mileage_rate") is None:
        gaps.append({"gap_id": "medical_mileage", "question": "What did you spend on gas and oil for trips to get medical care? This year's per-mile rate is not confirmed yet."})
    if dollars(g("charitable_noncash")) > 500 and not facts.get("form_8283_completed"):
        gaps.append({"gap_id": "noncash_over_500", "question": "Noncash gifts over $500 need the noncash gifts schedule (Form 8283).", "requires": "form-8283"})
    if g("investment_interest") and not facts.get("form_4952_completed"):
        gaps.append({"gap_id": "investment_interest", "question": "Investment interest usually needs its own limit calculation (Form 4952).", "requires": "form-4952"})

    med_miles = dollars(D(g("medical_miles")) * D(_c(c, "medical_mileage_rate"))) if _c(c, "medical_mileage_rate") else 0
    later = c["medical_mileage_rate"].get("after_2026_06_30")   # 2026: the rate changed on July 1 (Announcement 2026-11)
    if later and g("medical_miles_after_june_30"):
        med_miles += dollars(D(g("medical_miles_after_june_30")) * D(later))
    v = {}
    v.update(medical(dollars(g("medical_expense")) + med_miles, agi, c))
    v.update(salt(g("state_income_or_sales_tax"), g("real_estate_tax"), g("personal_property_tax"), agi, status, c, g("excluded_foreign_income")))
    v["other_taxes"] = dollars(g("other_taxes"))
    v["taxes_total"] = v["salt_allowed"] + v["other_taxes"]
    v["mortgage_1098"], v["mortgage_other"], v["points"] = dollars(g("mortgage_interest_1098")), dollars(g("mortgage_interest_other")), dollars(g("points_not_on_1098"))
    pts, pts_1098, spread_left = [], 0, 0
    for pt in facts.get("points") or []:
        if pt.get("purpose") == "second_home" and pt.get("meets_tests"):
            pt = {**pt, "meets_tests": False}      # points on a second home are never deductible in full in the year paid
        this, left = points_this_year(pt)
        pts.append({"amount": dollars(pt.get("amount")) + dollars(pt.get("seller_paid")), "this_year": this, "left_to_spread": left,
                    "basis_reduction": dollars(pt.get("seller_paid"))})
        spread_left += left
        if pt.get("on_1098"):
            pts_1098 += this
        else:
            v["points"] += this
    t1, line16 = None, {}
    if use_t1:
        t1 = table_1(g(t1_keys[0]), g(t1_keys[1]), g(t1_keys[2]), v["mortgage_1098"] + v["mortgage_other"], status, c, g("mortgage_avg_other_use"))
        if t1[13] and t1["deductible"] < t1[13]:
            on_1098 = dollars(D(v["mortgage_1098"]) * D(t1["deductible"]) / D(t1[13]))
            v["mortgage_1098"], v["mortgage_other"] = on_1098, t1["deductible"] - on_1098
            if 14 in t1:     # points on a limited loan: deductible points x line 14 (Pub. 936, line 13 instructions)
                pts_1098, v["points"] = dollars(D(pts_1098) * D(t1[14])), dollars(D(v["points"]) * D(t1[14]))
            if t1.get(16):
                line16 = allocate_line_16(t1[13], t1[12], t1[16], facts.get("mortgage_proceeds_use") or {})
    v["mortgage_1098"] += pts_1098
    v["mortgage_insurance"] = mortgage_insurance(g("mortgage_insurance_premiums"), agi, status, c)
    v["mortgage_total"] = v["mortgage_1098"] + v["mortgage_other"] + v["points"] + v["mortgage_insurance"]
    v["investment_interest"] = dollars(g("investment_interest")) + line16.get("investment", 0)
    if line16.get("investment") and not g("investment_interest"):
        gaps.append({"gap_id": "investment_interest", "question": "Investment interest usually needs its own limit calculation (Form 4952).", "requires": "form-4952"})
    v["interest_total"] = v["mortgage_total"] + v["investment_interest"]
    ch = charity_limits(facts, agi, tax_year) if ws2 else charity_simple(g("charitable_cash"), g("charitable_noncash"), agi, c)
    if ws2 and feat.get("charity_floor"):
        # 2026 on: Charitable Contribution Limitation Worksheet. Lines 11, 12 and 14 after the percentage limits (Pub. 526),
        # less 0.5% of AGI, go on line 15.
        ch["_floor"] = dollars(D(dollars(agi)) * D(_c(c, "charity_floor_rate")))
        ch["gifts_allowed"] = max(0, ch["gifts_total"] - ch["_floor"])
        ch["gifts_total"] = ch["gifts_allowed"]
        if ch.get("_carryover_out"):
            gaps.append({"gap_id": "charity_floor_carryover", "note": "The carryover to next year is figured before the 0.5% floor. Pub. 526 says which part of the floor comes out of this year's gifts; check it before relying on the carryover."})
    floor = ch.pop("_floor")
    ws2_lines, carry_out, expired = ch.pop("_worksheet_2", None), ch.pop("_carryover_out", []), ch.pop("_expired", 0)
    v.update(ch)
    v["casualty"] = dollars(g("casualty_loss_from_form_4684"))
    if feat["gambling"] == "up_to_winnings":
        v["other_total"] = min(dollars(g("gambling_losses")), dollars(g("gambling_winnings")))
    elif feat["gambling"] == "ninety_percent_up_to_winnings":   # 2026 line 17a: the lesser of 90% of losses or winnings
        v["other_total"] = min(dollars(D(dollars(g("gambling_losses"))) * D(_c(c, "gambling_loss_share"))), dollars(g("gambling_winnings")))
    else:
        v["other_total"] = 0
    if feat.get("educator_itemized"):   # 2026 line 17k: educator expenses not taken on Schedule 1, no dollar limit
        v["educator_expenses"] = dollars(g("educator_expenses_itemized"))
        v["other_total"] += v["educator_expenses"]
    v["net_qualified_disaster_loss"] = dollars(g("net_qualified_disaster_loss"))   # line 16, from Form 4684 line 15
    v["other_total"] += v["net_qualified_disaster_loss"]
    before = v["medical_allowed"] + v["taxes_total"] + v["interest_total"] + v["gifts_total"] + v["casualty"] + v["other_total"]
    income_before = dollars(agi) - dollars(g("additional_deductions_schedule_1a")) - dollars(g("business_income_deduction"))
    cut = overall_limit(before, income_before, status, c)
    v["total"] = before - cut

    lines = {d["line"]: v[d["key"]] for d in lines_def["lines"] if d["key"] in v}
    return {
        "skill": "schedule-a", "tax_year": tax_year, "rules_status": c["status"],
        "values": v, "lines": lines,
        "worksheets": {"charity_floor": floor, "pub_526_worksheet_2": ws2_lines, "charity_carryover_to_next_year": carry_out,
                       "charity_carryover_expired": expired, "pub_936_table_1": t1, "table_1_line_16": line16, "points": pts,
                       "total_before_overall_limit": before, "overall_limit_reduction": cut},
        "gives_lines": {"schedule_a.total_itemized_deductions": v["total"],
                        "schedule_c.home_loan_interest_for_business": line16.get("business", 0),
                        "schedule_e.home_loan_interest_for_rental": line16.get("rental", 0),
                        "points_left_to_spread": spread_left},
        "out_of_scope": oos, "open_items": gaps, "ready": not oos and not [x for x in gaps if "question" in x],
    }
