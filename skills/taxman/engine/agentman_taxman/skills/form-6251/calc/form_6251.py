"""Form 6251 (alternative minimum tax). Runs on every return; most households owe none.
Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def mul(a, r):
    return dollars(Decimal(a) * Decimal(r))

def rate_tax(amount, st, c):
    if amount <= c["rate_breakpoint"]["by_filing_status"][st]:
        return mul(amount, c["rates"]["low"])
    return mul(amount, c["rates"]["high"]) - c["rate_breakpoint_subtract"]["by_filing_status"][st]

NOT_BUILT = {"qualified_small_business_stock": "2h small business stock exclusion",
             "disposition_adjustment": "2k disposition of property",
             "passive_activity_adjustment": "2m passive activities", "loss_limitation_adjustment": "2n loss limitations",
             "other_adjustments": "2o-2t and line 3 adjustments", "foreign_tax_credit": "8 AMT foreign tax credit",
             "form_2555": "foreign earned income exclusion", "prior_year_amt_credit": "credit for prior-year minimum tax (Form 8801)",
             "collectibles_gain": "Part III with 28% rate gain (Schedule D line 18)", "atnol_excepted_losses": "2f ATNOLs exempt from the 90% limit (pre-2005 disaster, GO Zone, Kansas, Midwestern, 2008-2009 5-year carrybacks)"}
# foreign_earned_income_tax_worksheet keys from tax-computation: 2a, 2b, qdcg_line4/5 (gains worksheet) or sdtw_6, 9, 10, sd18, sd19, 14, 21

def g_(d, k):
    return dollars((d or {}).get(k))

def run(facts, tax_year):
    """facts: filing_status, agi (1040 line 11b), total_deductions (1040 line 14), senior_deduction (Schedule 1-A line 37),
    itemized (bool), schedule_a_taxes (Schedule A line 7) or standard_deduction (1040 line 12e), tax_refund_included (Schedule 1 line 1),
    private_activity_bond_interest (1099-INT box 9 + 1099-DIV box 13), iso_bargain_element (exercise of incentive stock options, held at year end),
    qdcg_line4 (qualified dividends + net capital gain), qdcg_line5, taxable_income,
    schedule_d_tax_worksheet {10, 13, 14, 21} and schedule_d_line_19 when the regular tax used the Schedule D Tax Worksheet, regular_tax (1040 line 16), schedule_2_line_1z,
    schedule_3_line_1 (foreign tax credit), investment_interest {regular_line_8, amt_line_8} (the regular and AMT Forms 4952),
    depletion [{property, regular, amt_adjusted_basis_end, independent_producer_percentage (section 613A(c)), taxable_income_limit_applies}],
    nol_deduction (Schedule 1 line 8a, positive), atnol_carryover (alternative tax NOL carried to 2025), k1_estate_trust_box12a,
    depreciation_adjustment_2l (regular less AMT depreciation, from form-4562), plus any NOT_BUILT key with a nonzero amount (refers out)."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    g = lambda k: dollars(facts.get(k))
    oos, notes = [], []
    fe = facts.get("foreign_earned_income_tax_worksheet")
    for k, name in NOT_BUILT.items():
        if facts.get(k) and not (k == "form_2555" and fe):
            oos.append({"item": f"amt_{k}", "why": f"AMT item not built yet: {name}."})
    L = {}
    L["1a"] = g("total_deductions") - g("senior_deduction")
    L["1b"] = g("agi") - L["1a"]
    L["2a"] = g("schedule_a_taxes") if facts.get("itemized") else g("standard_deduction")
    L["2b"] = -g("tax_refund_included")
    L["2g"] = g("private_activity_bond_interest")
    L["2i"] = g("iso_bargain_element")
    if L["2i"]:
        notes.append("Incentive stock options exercised and held: keep a record of your AMT cost basis for when you sell; any AMT paid may become a credit in later years.")
    ii = facts.get("investment_interest") or {}
    L["2c"] = dollars(ii.get("regular_line_8")) - dollars(ii.get("amt_line_8")) if ii else 0   # i6251 line 2c: negative when the AMT amount is larger
    L["2d"] = 0
    for dp in facts.get("depletion") or []:   # i6251 line 2d: for section 611 property, no more than the AMT adjusted basis at year end
        if dp.get("taxable_income_limit_applies"):
            oos.append({"item": f"amt_depletion_{dp.get('property')}", "why": f"{dp.get('property')}: refiguring the 613(a)/613A(d)(1) taxable-income limits with AMT items isn't built."})
        reg = dollars(dp.get("regular"))
        amt_dep = reg if dp.get("independent_producer_percentage") else min(reg, max(0, dollars(dp.get("amt_adjusted_basis_end"))))
        L["2d"] += reg - amt_dep
    L["2e"] = g("nol_deduction")
    L["2j"] = g("k1_estate_trust_box12a")
    L["2l"] = g("depreciation_adjustment_2l")
    pre = L["1b"] + L["2a"] + L["2b"] + L["2c"] + L["2d"] + L["2e"] + L["2g"] + L["2i"] + L["2j"] + L["2l"]
    # line 2f: the ATNOLD can't be more than 90% of AMTI figured without it (i6251 line 2f)
    L["2f"] = -min(g("atnol_carryover"), max(0, dollars(Decimal(pre) * Decimal(c["atnold_limit"]["value"])))) if g("atnol_carryover") else 0
    if g("atnol_carryover") and -L["2f"] < g("atnol_carryover"):
        notes.append(f"${g('atnol_carryover') + L['2f']:,} of alternative tax NOL is left to carry forward (90% limit).")
    L["4"] = pre + L["2f"]
    if st == "mfs" and L["4"] > c["mfs_addback"]["start"]:
        a = c["mfs_addback"]
        L["4"] += a["max"] if L["4"] >= a["full_at"] else mul(L["4"] - a["start"], a["rate"])
    ex = c["exemption"]["by_filing_status"][st]
    over = max(0, L["4"] - c["phaseout_start"]["by_filing_status"][st])
    L["5"] = max(0, ex - mul(over, c["phaseout_rate"]["value"]))
    L["6"] = max(0, L["4"] - L["5"])
    L["10"] = max(0, g("regular_tax") + g("schedule_2_line_1z") - g("schedule_3_line_1"))
    if L["6"] == 0:
        L["7"] = L["9"] = L["11"] = 0
        return _out(c, tax_year, L, oos, notes)
    sw = facts.get("schedule_d_tax_worksheet") or {}
    sw = {int(k): v for k, v in sw.items()}
    q4 = sw[13] if sw else g("qdcg_line4")
    def part_iii(p12, p13, line19_cap, line20, line27, s19):
        """Part III lines 12-40. line19_cap: Schedule D Tax Worksheet line 10 (or None); s19: Schedule D line 19."""
        P = {12: p12, 13: p13}
        if line19_cap is not None:
            P[14] = s19; P[15] = min(P[13] + P[14], line19_cap)
        else:
            P[14] = 0; P[15] = P[13]
        P[16] = min(P[12], P[15]); P[17] = P[12] - P[16]; P[18] = rate_tax(P[17], st, c)
        P[19] = c["zero_rate_max"]["by_filing_status"][st]
        P[20] = max(0, line20); P[21] = max(0, P[19] - P[20])
        P[22] = min(P[12], P[13]); P[23] = min(P[21], P[22]); P[24] = P[22] - P[23]
        P[25] = c["fifteen_rate_max"]["by_filing_status"][st]; P[26] = P[21]; P[27] = max(0, line27)
        P[28] = P[26] + P[27]; P[29] = max(0, P[25] - P[28]); P[30] = min(P[24], P[29]); P[31] = mul(P[30], c["rates"]["cg15"])
        P[32] = P[23] + P[30]
        P[33] = P[22] - P[32] if P[32] != P[12] else 0
        P[34] = mul(P[33], c["rates"]["cg20"])
        P[37] = 0
        if P[32] != P[12] and P[14]:
            P[35] = P[17] + P[32] + P[33]
            P[36] = P[12] - P[35]
            P[37] = mul(P[36], c["rates"]["unrecaptured_1250"])
        P[38] = P[18] + P[31] + P[34] + P[37]
        P[39] = rate_tax(P[12], st, c)
        P[40] = min(P[38], P[39])
        return P
    if fe:   # Foreign Earned Income Tax Worksheet—Line 7 (2025 Instructions for Form 6251)
        W = {"1": L["6"], "2a": g_(fe, "2a"), "2b": g_(fe, "2b")}
        W["2c"] = max(0, W["2a"] - W["2b"]); W["3"] = W["1"] + W["2c"]
        if fe.get("sdtw_10") is not None:
            # Schedule D Tax Worksheet path: AMT capital gain excess = its line 10 less Form 6251 line 6; take it off line 9, then
            # line 6, and off Schedule D line 19 (a loss on the Unrecaptured Section 1250 Gain Worksheet line 16) for lines 13-15
            # (2025 Instructions for Form 6251, Form 2555 under Part III); lines 20 and 27 keep the regular-tax worksheet's 14 and 21
            excess = max(0, g_(fe, "sdtw_10") - W["1"])
            W["amt_capital_gain_excess"] = excess
            l9 = g_(fe, "sdtw_9"); used = min(excess, l9); l9 -= used
            l6 = max(0, g_(fe, "sdtw_6") - (excess - used))
            l10 = l6 + l9
            s19 = max(0, g_(fe, "sdtw_sd19") - excess); s18 = max(0, g_(fe, "sdtw_sd18") - excess)
            l13 = l10 - min(l9, s18 + s19)
            W["amt_sdtw"] = {"6": l6, "9": l9, "10": l10, "13": l13, "schedule_d_19": s19}
            P = part_iii(W["3"], l13, l10, g_(fe, "sdtw_14"), g_(fe, "sdtw_21"), s19)
            L["part_iii"] = P
            W["4"] = P[40]
        elif q4 > 0:
            # line 4: Part III on line 3, with the AMT capital gain excess (QDCG line 4 over Form 6251 line 6) taken off the
            # worksheet's line 3 and then line 2 for lines 13-15; lines 20 and 27 keep the regular-tax capital gain excess
            # (Form 2555 sections under Part III, lines 20 and 27)
            excess = max(0, q4 - W["1"])
            W["amt_capital_gain_excess"] = excess
            if fe.get("qdcg_line5") is None:
                oos.append({"item": "amt_feitw_line5", "why": "The regular-tax Qualified Dividends and Capital Gain Tax Worksheet line 5 (as figured on the Foreign Earned Income Tax Worksheet) is needed for Part III lines 20 and 27."})
            l5 = g_(fe, "qdcg_line5")
            P = part_iii(W["3"], max(0, q4 - excess), None, l5, l5, 0)
            L["part_iii"] = P
            W["4"] = P[40]
        else:
            W["4"] = rate_tax(W["3"], st, c)
        W["5"] = rate_tax(W["2c"], st, c); W["6"] = W["4"] - W["5"]
        L["feitw"] = W
        L["7"] = W["6"]
    elif q4 > 0:
        line5 = dollars(sw[14]) if sw else g("qdcg_line5")
        P = part_iii(L["6"], q4, dollars(sw[10]) if sw else None, line5, dollars(sw[21]) if sw else g("qdcg_line5"), g("schedule_d_line_19"))
        L["part_iii"] = P
        L["7"] = P[40]
    else:
        L["7"] = rate_tax(L["6"], st, c)
    L["8"] = 0
    L["9"] = L["7"] - L["8"]
    L["11"] = max(0, L["9"] - L["10"])
    return _out(c, tax_year, L, oos, notes)

def _out(c, tax_year, L, oos, notes):
    must_file = L.get("7", 0) > L["10"]
    return {"skill": "form-6251", "tax_year": tax_year, "rules_status": c["status"], "required": must_file, "lines": L,
            "gives_lines": {"schedule_2.alternative_minimum_tax": L["11"]}, "notes": notes,
            "out_of_scope": oos, "open_items": [], "ready": not oos}
