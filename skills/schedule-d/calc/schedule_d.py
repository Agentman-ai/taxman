"""Schedule D (capital gains and losses) with Form 8949 (the sale-by-sale
list). Rules per year in rules/{year}/.

Each sale is sorted into its Form 8949 box by holding period, the statement
it was reported on, and whether the broker reported the cost to the IRS.
Sales reported with basis and needing no adjustment go straight to Schedule D
lines 1a and 8a as totals; everything else is listed on Form 8949.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def load_rules(tax_year):
    base = os.path.join(_HERE, "..", "rules", str(tax_year))
    if not os.path.isdir(base):
        raise ValueError(f"No rules for tax year {tax_year}")
    c = json.load(open(os.path.join(base, "constants.json")))
    c["boxes"]["rows"] = [dict(zip(c["boxes"]["row_format"], r)) for r in c["boxes"]["rows"]]
    d = json.load(open(os.path.join(base, "lines.json")))
    d["lines"] = [dict(zip(d["row_format"], r)) for r in d["lines"]]
    return c, d


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _anniversary(d, years):
    try:
        return d.replace(year=d.year + years)
    except ValueError:                       # February 29
        return d.replace(year=d.year + years, day=28)


def term(acquired, sold, c):
    """'long' when sold after the anniversary of the acquisition date.
    acquired may be a date string, 'INHERITED' (always long) or 'VARIOUS'
    (needs the broker's term)."""
    if acquired == "INHERITED":
        return "long"
    if acquired in (None, "", "VARIOUS"):
        return None
    a, s = date.fromisoformat(acquired), date.fromisoformat(sold)
    return "long" if s > _anniversary(a, c["long_term_after_years"]["value"]) else "short"


def box_for(sale, t, c):
    src = sale.get("reported_on", "1099-B")
    if src in ("none", None):
        src = "none-digital" if sale.get("digital_asset") else "none-securities"
    for r in c["boxes"]["rows"]:
        if r["term"] == t and r["reported_on"] == src and (r["basis_reported"] is None or r["basis_reported"] == bool(sale.get("basis_reported"))):
            return r
    raise ValueError(f"no Form 8949 box for {src} {t}")


def wash_sale(sold, purchases, c=None):
    """Pub. 550 (2025), Wash Sales: a loss on stock or securities sold is not allowed to the extent substantially identical
    stock is bought (or acquired for an IRA or Roth IRA) within 30 days before or after the sale. Shares bought are matched
    to the shares sold in the order bought. The disallowed loss is added to the basis of the matched shares (not for IRA
    purchases, where it is lost) and their holding period includes the sold shares' holding period.
    sold: {shares, date_acquired, date_sold, proceeds, basis}; purchases: [{date, shares, cost, ira}] (not the shares sold).
    Returns {disallowed, allowed_loss, replacements: [{date, shares, basis_increase, new_basis, holding_period_from}]}."""
    loss = dollars(sold["basis"]) - dollars(sold["proceeds"])
    out = {"disallowed": 0, "allowed_loss": max(0, loss), "replacements": []}
    if loss <= 0:
        return out
    ds = date.fromisoformat(sold["date_sold"])
    shares = Decimal(str(sold["shares"]))
    left = shares
    held = (ds - date.fromisoformat(sold["date_acquired"])) if sold.get("date_acquired") not in (None, "", "VARIOUS", "INHERITED") else None
    window = sorted((p for p in purchases if abs((date.fromisoformat(p["date"]) - ds).days) <= 30), key=lambda p: p["date"])
    total = Decimal(0)
    for p in window:
        if left <= 0:
            break
        n = min(Decimal(str(p["shares"])), left)
        part = Decimal(loss) * n / shares
        left -= n
        total += part
        bump = Decimal(0) if p.get("ira") else part
        frac = n / Decimal(str(p["shares"]))
        out["replacements"].append({"date": p["date"], "shares": float(n), "ira": bool(p.get("ira")),
                                    "basis_increase": dollars(bump), "new_basis": dollars(Decimal(str(p.get("cost", 0))) * frac + bump),
                                    "holding_period_from": (date.fromisoformat(p["date"]) - held).isoformat() if held is not None and not p.get("ira") else None})
    out["disallowed"] = dollars(total)
    out["allowed_loss"] = loss - out["disallowed"]
    return out


def classify(sales, c):
    """Returns per-sale rows with box, codes, adjustment and gain, plus
    anything that needs a question or must be referred out.
    Form 8949 column (f) codes built (2025 Instructions for Form 8949): B (basis on the 1099-B wrong: correct_basis),
    D (accrued market discount worksheet), E (selling expenses or option premiums not on the statement), L (nondeductible
    loss other than a wash sale), M (several transactions on one row), N (nominee), O (other adjustment), T (type of gain on
    the 1099-B wrong: corrected_term), W (wash sale)."""
    rows, gaps, oos = [], [], []
    for i, s in enumerate(sales):
        name = s.get("description", "sale " + str(i + 1))
        codes, adj = [], 0
        t = term(s.get("date_acquired"), s["date_sold"], c) or s.get("broker_term")
        if s.get("corrected_term") in ("short", "long") and s.get("broker_term") and s["corrected_term"] != s["broker_term"]:
            t = s["corrected_term"]; codes.append("T")          # report on the correct part; -0- in column (g)
        if t not in ("short", "long"):
            gaps.append({"gap_id": f"sale_{i}_term", "question": f"For '{name}': was this held more than one year? The statement does not say."})
            continue
        if s.get("basis") is None and s.get("correct_basis") is None:
            gaps.append({"gap_id": f"sale_{i}_basis", "question": f"For '{name}': the cost was not reported. What did you pay for it, including commissions?", "why": "Without the cost, the whole sale price is taxed as gain."})
            continue
        for flag, why in (("collectible", "Gains on collectibles are taxed at up to 28% and need a worksheet that is not built yet."),
                          ("section_1202", "The small business stock exclusion is not built yet."),
                          ("ordinary", "The statement marks this gain as ordinary income. Not built yet."),
                          ("qof", "Qualified opportunity fund investments are not built yet."),
                          ("contingent_payment_debt", "A contingent payment debt instrument (code O worksheet) is not built yet.")):
            if s.get(flag):
                oos.append({"item": f"sale_{i}_{flag}", "why": why})
        other = [k for k in s.get("adjustment_codes", []) if k not in c["supported_adjustment_codes"]["value"]]
        if other:
            oos.append({"item": f"sale_{i}_codes_{''.join(other)}", "why": f"Adjustment code(s) {', '.join(other)} are not built yet."})
        box = box_for(s, t, c)
        proceeds = dollars(s["proceeds"])
        reported = s.get("basis")
        if s.get("correct_basis") is not None and (reported is None or dollars(s["correct_basis"]) != dollars(reported)):
            codes.append("B")
            if box["box"] in ("A", "D", "G", "J") and reported is not None:   # basis reported to the IRS: keep it in (e), fix in (g)
                basis = dollars(reported)
                adj += basis - dollars(s["correct_basis"])          # Worksheet for Basis Adjustments: line 4 positive, line 3 negative
            else:
                basis = dollars(s["correct_basis"])                  # basis not reported to the IRS: correct basis in (e), -0- in (g)
        else:
            basis = dollars(reported)
        if dollars(s.get("accrued_market_discount")):
            codes.append("D")
            if not s.get("market_discount_included_currently"):     # Worksheet for Accrued Market Discount Adjustment
                corrected = dollars(s["correct_basis"]) if s.get("correct_basis") is not None else basis
                md = min(max(0, proceeds - corrected), dollars(s["accrued_market_discount"]))
                adj -= md
                s = {**s, "_market_discount_interest": md}
        if dollars(s.get("selling_expenses_not_reflected")) or dollars(s.get("option_premium_received_not_reflected")):
            codes.append("E")
            adj += dollars(s.get("option_premium_received_not_reflected")) - dollars(s.get("selling_expenses_not_reflected"))
        if dollars(s.get("nondeductible_loss")):
            codes.append("L"); adj += dollars(s["nondeductible_loss"])
        if s.get("multiple_transactions"):
            codes.append("M")
        if dollars(s.get("other_adjustment")):
            codes.append("O"); adj += dollars(s["other_adjustment"])
        if dollars(s.get("wash_sale_disallowed")):
            codes.append("W"); adj += dollars(s["wash_sale_disallowed"])
        if s.get("nominee"):                                         # gain (or loss) reversed so column (h) is zero
            codes.append("N"); adj = -(proceeds - basis)
        gain = proceeds - basis + adj
        rows.append({"description": name, "date_acquired": s.get("date_acquired"), "date_sold": s["date_sold"],
                     "term": t, "box": box["box"], "schedule_d_line": box["schedule_d_line"], "proceeds": proceeds, "basis": basis,
                     "codes": "".join(sorted(set(codes))), "adjustment": adj, "gain": gain,
                     "market_discount_interest": s.get("_market_discount_interest", 0),
                     "totals_only": box["box"] in ("A", "D") and not codes})
    return rows, gaps, oos


def carryover_out(taxable_income_before_floor, prior):
    """Capital Loss Carryover Worksheet, run on this year's numbers to give
    next year's carryovers. prior: this year's lines 7, 15 and 21 (21 positive)."""
    L = {}
    L[1] = taxable_income_before_floor
    L[2] = prior["l21_positive"]
    L[3] = max(0, L[1] + L[2])
    L[4] = min(L[2], L[3])
    L[5] = -prior["l7"] if prior["l7"] < 0 else 0
    if L[5]:
        L[6] = max(0, prior["l15"]); L[7] = L[4] + L[6]; L[8] = max(0, L[5] - L[7])
    else:
        L[6] = L[7] = L[8] = 0
    L[9] = -prior["l15"] if prior["l15"] < 0 else 0
    if L[9]:
        L[10] = max(0, prior["l7"]); L[11] = max(0, L[4] - L[5]); L[12] = L[10] + L[11]; L[13] = max(0, L[9] - L[12])
    else:
        L[10] = L[11] = L[12] = L[13] = 0
    return {"short_term_carryover": L[8], "long_term_carryover": L[13], "worksheet": L}


def run(facts, tax_year):
    """facts:
      filing_status
      sales: [{"description", "date_acquired" (YYYY-MM-DD | "INHERITED" | "VARIOUS"), "date_sold",
               "proceeds", "basis" (None if not reported and unknown), "basis_reported": bool,
               "reported_on": "1099-B" | "1099-DA" | "none", "digital_asset": bool,
               "broker_term": "short"|"long" (used only when dates don't decide),
               "wash_sale_disallowed", "adjustment_codes": [...],
               "correct_basis" (code B), "corrected_term" (code T, with broker_term), "accrued_market_discount" and
               "market_discount_included_currently" (code D), "selling_expenses_not_reflected" / "option_premium_received_not_reflected"
               (code E), "nondeductible_loss" (code L), "multiple_transactions" (code M), "nominee" (code N), "other_adjustment" (code O),
               flags: collectible, section_1202, ordinary, qof, contingent_payment_debt}]
      capital_gain_distributions          (from schedule-b, 1099-DIV box 2a)
      distributions_need_rate_worksheets  (from schedule-b)
      short_term_carryover, long_term_carryover   (from last year's worksheet)
      other_short_term, other_long_term   (from other forms; refer out if present)
      form_4797_gain                      (Form 4797 line 7 or 9 gain, to line 11)
      form_6252_short, form_6252_long     (Form 6252 line 26 or 37 gain on capital assets: line 4 or line 11)
      form_6781_short, form_6781_long     (Form 6781 lines 8, 11a, 13a: line 4; lines 9, 11b, 13b: line 11)
      unrecaptured_1250_ws_line_9         (Unrecaptured Section 1250 Gain Worksheet line 9, from form-4797)
      k1_short_term, k1_long_term          (from partnership and trust statements; refer out if present)
    """
    c, lines_def = load_rules(tax_year)
    status = facts["filing_status"]
    if status not in STATUSES:
        raise ValueError(f"filing_status must be one of {STATUSES}")
    g = lambda k: dollars(facts.get(k))
    rows, gaps, oos = classify(facts.get("sales", []), c)
    for k, why in (("other_short_term", "Short-term gains from other forms (installment sales, casualties, straddles, exchanges) are not built yet."),
                   ("other_long_term", "Long-term gains from other forms (business property, installment sales, exchanges) are not built yet."),
                   ("k1_short_term", "Gains from partnership, S corporation, estate or trust statements need the statements skill, which is not built yet."),
                   ("k1_long_term", "Gains from partnership, S corporation, estate or trust statements need the statements skill, which is not built yet.")):
        if g(k):
            oos.append({"item": k, "why": why})
    if facts.get("distributions_need_rate_worksheets"):
        oos.append({"item": "distribution_rate_worksheets", "why": "Your fund statements show gain taxed at special rates (depreciated real estate, small business stock or collectibles). The worksheets for those are not built yet."})

    cgd = g("capital_gain_distributions")
    only_distributions = not facts.get("sales") and not any(g(k) for k in ("short_term_carryover", "long_term_carryover", "other_short_term", "other_long_term", "k1_short_term", "k1_long_term", "form_4797_gain", "form_6252_short", "form_6252_long", "form_6781_short", "form_6781_long")) and not facts.get("distributions_need_rate_worksheets")
    if only_distributions:
        return {"skill": "schedule-d", "tax_year": tax_year, "rules_status": c["status"], "required": False,
                "values": {"capital_gain_distributions": cgd}, "lines": {}, "form_8949": [],
                "gives_lines": {"form_1040.capital_gain": cgd, "form_1040.line_7b_no_schedule_d": cgd > 0,
                                "schedule_d.net_capital_gain_for_tax": cgd},
                "carryover": None, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}

    def total(line, totals_only):
        sel = [r for r in rows if r["schedule_d_line"] == line and r["totals_only"] == totals_only] if line in ("1b", "8b") or totals_only else [r for r in rows if r["schedule_d_line"] == line]
        return sum(r["gain"] for r in sel)
    v = {}
    v["l1a"] = sum(r["gain"] for r in rows if r["box"] == "A" and r["totals_only"])
    v["l1b"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "1b" and not (r["box"] == "A" and r["totals_only"]))
    v["l2"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "2")
    v["l3"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "3")
    v["l4"], v["l5"] = g("other_short_term") + g("form_6252_short") + g("form_6781_short"), g("k1_short_term")
    v["l6"] = -g("short_term_carryover")
    v["l7"] = sum(v[k] for k in ("l1a", "l1b", "l2", "l3", "l4", "l5", "l6"))
    v["l8a"] = sum(r["gain"] for r in rows if r["box"] == "D" and r["totals_only"])
    v["l8b"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "8b" and not (r["box"] == "D" and r["totals_only"]))
    v["l9"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "9")
    v["l10"] = sum(r["gain"] for r in rows if r["schedule_d_line"] == "10")
    v["l11"], v["l12"] = g("other_long_term") + g("form_4797_gain") + g("form_6252_long") + g("form_6781_long"), g("k1_long_term")
    v["l13"] = cgd
    v["l14"] = -g("long_term_carryover")
    v["l15"] = sum(v[k] for k in ("l8a", "l8b", "l9", "l10", "l11", "l12", "l13", "l14"))
    v["l16"] = v["l7"] + v["l15"]
    if v["l16"] < 0:
        v["l21"] = -min(-v["l16"], c["loss_limit"]["by_filing_status"][status])
        to_1040, for_tax = v["l21"], 0
    else:
        to_1040 = v["l16"]
        for_tax = min(v["l15"], v["l16"]) if v["l15"] > 0 and v["l16"] > 0 else 0
    # Line 17-19: Unrecaptured Section 1250 Gain Worksheet, lines 10-18 (lines 1-9 come from form-4797)
    U = {}
    if v["l15"] > 0 and v["l16"] > 0:
        v["l17"] = "yes"
        if g("unrecaptured_1250_ws_line_9"):
            U = {"9": g("unrecaptured_1250_ws_line_9"), "10": 0, "11": 0, "12": 0}
            U["13"] = U["9"] + U["10"] + U["11"] + U["12"]
            U["14"] = 0          # collectibles and section 1202 refer out above
            U["15"] = min(0, v["l7"])
            U["16"] = v["l14"]
            comb = U["14"] + U["15"] + U["16"]
            U["17"] = -comb if comb < 0 else 0
            U["18"] = max(0, U["13"] - U["17"])
        v["l18"] = 0
        v["l19"] = U.get("18", 0)
    lines = {d["line"]: v[d["key"]] for d in lines_def["lines"] if d["key"] in v}
    form_8949 = [r for r in rows if not r["totals_only"]]
    return {"skill": "schedule-d", "tax_year": tax_year, "rules_status": c["status"], "required": True,
            "values": v, "lines": lines, "form_8949": form_8949, "totals_only_sales": [r for r in rows if r["totals_only"]],
            "gives_lines": {"form_1040.capital_gain": to_1040, "form_1040.line_7b_no_schedule_d": False,
                            "schedule_d.net_capital_gain_for_tax": for_tax,
                            "schedule_d.line_7": v["l7"], "schedule_d.line_15": v["l15"], "schedule_d.line_16": v["l16"], "schedule_d.line_18": v.get("l18", 0),
                            "schedule_d.line_19": v.get("l19", 0), "schedule_d.line_21_positive": -v.get("l21", 0),
                            "schedule_b.market_discount_interest": sum(r["market_discount_interest"] for r in rows)},
            "unrecaptured_1250_worksheet": U,
            "carryover": "run carryover_out(taxable income before the zero floor, gives_lines) once taxable income is known",
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
