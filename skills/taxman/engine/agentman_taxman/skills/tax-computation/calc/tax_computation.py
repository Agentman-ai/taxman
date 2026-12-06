"""Regular income tax on taxable income. Rules per year in rules/{year}/.

Under the table limit the tax is read the way the printed Tax Table works
(tax on the middle of the income band). At or above it, the rate schedule is
applied exactly. Qualified dividends and long-term gains use the worksheet.
"""
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def load_rules(tax_year):
    path = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(path):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(path) as f:
        return json.load(f)


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _status(status):
    return "mfj" if status == "qss" else status


def schedule_tax(amount, status, c):
    """Exact tax from the rate schedule, unrounded."""
    rows = c["rate_schedule"]["by_filing_status"][_status(status)]
    over, base, rate = [r for r in rows if D(amount) > r[0] or r[0] == 0][-1]
    return D(base) + (D(amount) - D(over)) * D(rate)


def tax_on(amount, status, c):
    """Tax on an amount of ordinary taxable income, whole dollars."""
    amount = max(0, dollars(amount))
    if amount >= c["table_limit"]["value"]:
        return dollars(schedule_tax(amount, status, c))
    for lo, hi, width in c["table_bands"]["value"]:
        if lo <= amount < hi:
            band_lo = lo + ((amount - lo) // width) * width
            return dollars(schedule_tax(D(band_lo) + D(width) / 2, status, c))
    raise ValueError("amount outside table bands")


def gains_worksheet(taxable_income, qualified_dividends, net_capital_gain, status, c):
    """Qualified Dividends and Capital Gain Tax Worksheet, lines 1 to 25."""
    L = {}
    L[1] = max(0, dollars(taxable_income))
    L[2] = dollars(qualified_dividends)
    L[3] = max(0, dollars(net_capital_gain))
    L[4] = L[2] + L[3]
    L[5] = max(0, L[1] - L[4])
    L[6] = c["zero_rate_max"]["by_filing_status"][status]
    L[7] = min(L[1], L[6])
    L[8] = min(L[5], L[7])
    L[9] = L[7] - L[8]                       # taxed at 0%
    L[10] = min(L[1], L[4])
    L[11] = L[9]
    L[12] = L[10] - L[11]
    L[13] = c["fifteen_rate_max"]["by_filing_status"][status]
    L[14] = min(L[1], L[13])
    L[15] = L[5] + L[9]
    L[16] = max(0, L[14] - L[15])
    L[17] = min(L[12], L[16])
    r15, r20 = c["gain_rates"]["value"]
    L[18] = dollars(D(L[17]) * D(r15))
    L[19] = L[9] + L[17]
    L[20] = L[10] - L[19]
    L[21] = dollars(D(L[20]) * D(r20))
    L[22] = tax_on(L[5], status, c)
    L[23] = L[18] + L[21] + L[22]
    L[24] = tax_on(L[1], status, c)
    L[25] = min(L[23], L[24])
    return L


def schedule_d_tax_worksheet(taxable_income, qualified_dividends, sd15, sd16, sd18, sd19, status, c, f4952_4g=0, f4952_4e=0, excess=0):
    """Schedule D Tax Worksheet (2025 Instructions for Schedule D), lines 1 to 47. Used when Schedule D line 18 or 19
    is more than zero and lines 15 and 16 are gains, or when Form 4952 line 4g has an amount. excess: the capital gain excess
    of the Foreign Earned Income Tax Worksheet footnote (taken off line 9, then line 6; off Schedule D line 18; and as a loss on
    line 16 of the Unrecaptured Section 1250 Gain Worksheet, so off Schedule D line 19)."""
    L = {}
    excess = max(0, dollars(excess))
    if excess:
        sd18 = max(0, dollars(sd18) - excess)
        sd19 = max(0, dollars(sd19) - excess)
    L[1] = max(0, dollars(taxable_income))
    L[2] = dollars(qualified_dividends)
    L[3] = dollars(f4952_4g)
    L[4] = dollars(f4952_4e)
    L[5] = max(0, L[3] - L[4])
    L[6] = max(0, L[2] - L[5])
    L[7] = min(dollars(sd15), dollars(sd16))
    L[8] = min(L[3], L[4])
    L[9] = max(0, L[7] - L[8])
    if excess:
        used = min(excess, L[9])
        L[9] -= used
        L[6] = max(0, L[6] - (excess - used))
    L[10] = L[6] + L[9]
    L[11] = dollars(sd18) + dollars(sd19)
    L[12] = min(L[9], L[11])
    L[13] = L[10] - L[12]
    L[14] = max(0, L[1] - L[13])
    L[15] = c["zero_rate_max"]["by_filing_status"][status]
    L[16] = min(L[1], L[15])
    L[17] = min(L[14], L[16])
    L[18] = max(0, L[1] - L[10])
    L[19] = min(L[1], c["sdtw_line_19"]["by_filing_status"][status])
    L[20] = min(L[14], L[19])
    L[21] = max(L[18], L[20])
    L[22] = L[16] - L[17]                     # taxed at 0%
    r15, r20 = c["gain_rates"]["value"]
    for k in (31, 34, 40, 43):
        L[k] = 0
    if L[1] != L[16]:
        L[23] = min(L[1], L[13])
        L[24] = L[22]
        L[25] = max(0, L[23] - L[24])
        L[26] = c["fifteen_rate_max"]["by_filing_status"][status]
        L[27] = min(L[1], L[26])
        L[28] = L[21] + L[22]
        L[29] = max(0, L[27] - L[28])
        L[30] = min(L[25], L[29])
        L[31] = dollars(D(L[30]) * D(r15))
        L[32] = L[24] + L[30]
        if L[1] != L[32]:
            L[33] = L[23] - L[32]
            L[34] = dollars(D(L[33]) * D(r20))
            if dollars(sd19):
                L[35] = min(L[9], dollars(sd19))
                L[36] = L[10] + L[21]
                L[37] = L[1]
                L[38] = max(0, L[36] - L[37])
                L[39] = max(0, L[35] - L[38])
                L[40] = dollars(D(L[39]) * D(c["unrecaptured_1250_rate"]["value"]))
            if dollars(sd18):
                L[41] = L[21] + L[22] + L[30] + L[33] + L.get(39, 0)
                L[42] = L[1] - L[41]
                L[43] = dollars(D(L[42]) * D(c["collectibles_rate"]["value"]))
    L[44] = tax_on(L[21], status, c)
    L[45] = L[31] + L[34] + L[40] + L[43] + L[44]
    L[46] = tax_on(L[1], status, c)
    L[47] = min(L[45], L[46])
    return L


def foreign_earned_income_worksheet_sdtw(ti, fe, qd, sd, f4952, status, c):
    """Foreign Earned Income Tax Worksheet with the Schedule D Tax Worksheet on line 4 (2025 Instructions for Form 1040, line 16,
    and its footnote): the worksheet on line 3 through line 10; capital gain excess = its line 10 less Form 1040 line 15; with an
    excess, a second worksheet with the four modifications. Gives the first worksheet's lines 6, 9 and 10 and Schedule D lines 18
    and 19 (Form 6251's own excess starts from them) and the final worksheet's lines 14 and 21 (Form 6251 lines 20 and 27)."""
    W = {"1": ti, "2a": dollars(fe.get("2a")), "2b": dollars(fe.get("2b"))}
    W["2c"] = max(0, W["2a"] - W["2b"])
    W["3"] = W["1"] + W["2c"]
    args = (W["3"], qd, sd.get("15"), sd.get("16"), sd.get("18"), sd.get("19"), status, c, f4952.get("4g", 0), f4952.get("4e", 0))
    S1 = schedule_d_tax_worksheet(*args)
    W["capital_gain_excess"] = max(0, S1[10] - ti)
    S = schedule_d_tax_worksheet(*args, excess=W["capital_gain_excess"]) if W["capital_gain_excess"] else S1
    W["4"] = S[47]
    W["5"] = tax_on(W["2c"], status, c)
    W["6"] = max(0, W["4"] - W["5"])
    W.update({"sdtw_6": S1[6], "sdtw_9": S1[9], "sdtw_10": S1[10], "sdtw_sd18": dollars(sd.get("18")), "sdtw_sd19": dollars(sd.get("19")),
              "sdtw_14": S[14], "sdtw_21": S[21]})
    return W, S


def foreign_earned_income_worksheet(ti, fe, qd, gain, status, c):
    """Foreign Earned Income Tax Worksheet, Form 1040 line 16 (2025 Instructions for Form 1040). Line 4 uses the Qualified
    Dividends and Capital Gain Tax Worksheet on line 3, with a capital gain excess (its line 4 over Form 1040 line 15) taken
    off its line 3 first and then line 2; line 5 is the Tax Table or Tax Computation Worksheet tax on line 2c."""
    W = {"1": ti, "2a": dollars(fe.get("2a")), "2b": dollars(fe.get("2b"))}
    W["2c"] = max(0, W["2a"] - W["2b"])
    W["3"] = W["1"] + W["2c"]
    if qd or gain:
        excess = max(0, qd + gain - ti)
        g2 = max(0, gain - excess)
        q2 = max(0, qd - max(0, excess - gain))
        W["capital_gain_excess"] = excess
        if q2 or g2:
            G = gains_worksheet(W["3"], q2, g2, status, c)
            W["4"], W["qdcg_line4"], W["qdcg_line5"] = G[25], G[4], G[5]      # lines 4 and 5 feed Form 6251 Part III (lines 20, 27)
        else:
            W["4"] = tax_on(W["3"], status, c)
    else:
        W["4"] = tax_on(W["3"], status, c)
    W["5"] = tax_on(W["2c"], status, c)
    W["6"] = max(0, W["4"] - W["5"])
    return W


def run(facts, tax_year):
    c = load_rules(tax_year)
    status = facts["filing_status"]
    if status not in STATUSES:
        raise ValueError(f"filing_status must be one of {STATUSES}")
    oos = []
    for flag, why in (("has_28_percent_gain_or_unrecaptured_1250", "Collectibles gain, or gain from depreciated real estate not handed over as Schedule D line 19, needs a worksheet that is not built yet."),
                      ("child_with_investment_income", "A child's investment income above the limit is taxed at the parent's rate: run form-8615, which uses this skill's tax for its lines."),
                      ("foreign_earned_income_exclusion", "Income excluded for working abroad changes the tax calculation. Not built yet."),
                      ("farm_or_fishing_income_averaging", "Income averaging for farmers and fishermen is not built yet.")):
        if facts.get(flag) and not (flag == "foreign_earned_income_exclusion" and facts.get("foreign_earned_income_tax_worksheet")):
            oos.append({"item": flag, "why": why})
    ti = max(0, dollars(facts["taxable_income"]))
    fe = facts.get("foreign_earned_income_tax_worksheet")
    qd, gain = dollars(facts.get("qualified_dividends", 0)), max(0, dollars(facts.get("net_capital_gain", 0)))
    sd = facts.get("schedule_d") or {}
    if facts.get("has_28_percent_gain") or dollars(sd.get("18")):
        oos.append({"item": "has_28_percent_gain", "why": "Collectibles or section 1202 gain (Schedule D line 18, 28% rate) isn't built yet."})
    f4952 = facts.get("form_4952") or {}       # Form 4952 lines 4g and 4e when the investment interest election is made
    if ti > 0 and ((dollars(sd.get("19")) and dollars(sd.get("15")) > 0 and dollars(sd.get("16")) > 0) or dollars(f4952.get("4g"))):
        s15, s16 = (sd.get("15"), sd.get("16")) if sd else (gain, gain)
        if fe:
            W, S = foreign_earned_income_worksheet_sdtw(ti, fe, qd, {"15": s15, "16": s16, "18": sd.get("18"), "19": sd.get("19")}, f4952, status, c)
            return {"skill": "tax-computation", "tax_year": tax_year, "rules_status": c["status"],
                    "values": {"tax": W["6"], "method": "foreign_earned_income_tax_worksheet"},
                    "worksheets": {"foreign_earned_income_tax_worksheet": W, "schedule_d_tax_worksheet_feitw": S},
                    "gives_lines": {"form_1040.tax": W["6"]}, "out_of_scope": oos, "open_items": [], "ready": not oos}
        ws = schedule_d_tax_worksheet(ti, qd, s15, s16, sd.get("18"), sd.get("19"), status, c, f4952.get("4g", 0), f4952.get("4e", 0))
        tax, method = ws[47], "schedule_d_tax_worksheet"
        return {"skill": "tax-computation", "tax_year": tax_year, "rules_status": c["status"],
                "values": {"tax": tax, "method": method}, "worksheets": {"schedule_d_tax_worksheet": ws},
                "gives_lines": {"form_1040.tax": tax}, "out_of_scope": oos, "open_items": [], "ready": not oos}
    if fe:
        W = foreign_earned_income_worksheet(ti, fe, qd, gain, status, c)
        return {"skill": "tax-computation", "tax_year": tax_year, "rules_status": c["status"],
                "values": {"tax": W["6"], "method": "foreign_earned_income_tax_worksheet"}, "worksheets": {"foreign_earned_income_tax_worksheet": W},
                "gives_lines": {"form_1040.tax": W["6"]}, "out_of_scope": oos, "open_items": [], "ready": not oos}
    if qd or gain:
        ws = gains_worksheet(ti, qd, gain, status, c)
        tax, method = ws[25], "gains_worksheet"
    else:
        ws, tax = None, tax_on(ti, status, c)
        method = "tax_table" if ti < c["table_limit"]["value"] else "rate_schedule"
    return {
        "skill": "tax-computation", "tax_year": tax_year, "rules_status": c["status"],
        "values": {"tax": tax, "method": method}, "worksheets": {"gains_worksheet": ws},
        "gives_lines": {"form_1040.tax": tax},
        "out_of_scope": oos, "open_items": [], "ready": not oos,
    }
