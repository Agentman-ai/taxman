"""Schedule J (Form 1040) 2025: income averaging for farmers and fishermen. Spreads elected farm income (line 2a) over the
2022-2024 base years (2023-2025 for 2026), taxing a third in each at that year's rates, and gives Form 1040 line 16 when that is lower than the regular
tax. Base-year tax uses that year's Tax Rate Schedules (not the Tax Table) or, when the base year had qualified dividends or net
capital gain, that year's Qualified Dividends and Capital Gain Tax Worksheet. When elected farm income includes net capital gain
(lines 2b/2c), each base year uses its Schedule D Tax Worksheet with a third of 2b (and 2c) allocated to it, and line 4 is the 2025 tax
with that gain taken out. Base years with Form 2555 refer out. Standard library only."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _st(s):
    return "mfj" if s == "qss" else s


def schedule_tax(amount, year, status, c):
    """Tax from the base year's Tax Rate Schedule, rounded to the dollar."""
    if amount <= 0:
        return 0
    rows = c["rate_schedules"][str(year)][_st(status)]
    over, base, rate = [r for r in rows if amount > r[0] or r[0] == 0][-1]
    return dollars(Decimal(str(base)) + (Decimal(amount) - Decimal(over)) * Decimal(rate))


def base_qdcg(ti, qd, gain, year, status, c, f4952_4g=0):
    """Base-year Qualified Dividends and Capital Gain Tax Worksheet (2025 Schedule J instructions, 27 lines; Form 4952 line 4g
    on its line 5), with the base year's limits. Returned with the 25-line numbering of the Form 1040 worksheet (its lines 4-6
    folded into line 4)."""
    lim = c["qdcg_limits"][str(year)]
    r15, r20 = (Decimal(x) for x in c["gain_rates"]["value"])
    st = _st(status)
    W = {1: max(0, ti), 2: max(0, qd), 3: max(0, gain)}
    W[4] = max(0, W[2] + W[3] - max(0, dollars(f4952_4g)))
    W[5] = max(0, W[1] - W[4])
    W[6] = lim["zero"][st]
    W[7] = min(W[1], W[6]); W[8] = min(W[5], W[7]); W[9] = W[7] - W[8]
    W[10] = min(W[1], W[4]); W[11] = W[9]; W[12] = W[10] - W[11]
    W[13] = lim["fifteen"][st]
    W[14] = min(W[1], W[13]); W[15] = W[5] + W[9]; W[16] = max(0, W[14] - W[15]); W[17] = min(W[12], W[16])
    W[18] = dollars(W[17] * r15); W[19] = W[9] + W[17]; W[20] = W[10] - W[19]; W[21] = dollars(W[20] * r20)
    W[22] = schedule_tax(W[5], year, status, c)
    W[23] = W[18] + W[21] + W[22]
    W[24] = schedule_tax(W[1], year, status, c)
    W[25] = min(W[23], W[24])
    return W


def base_sdtw(ti, qd, sd15, sd16, sd18, sd19, year, status, c, f4952_4g=0, f4952_4e=0):
    """Base-year Schedule D Tax Worksheet (2022, 2023 and 2024 Instructions for Schedule D: the same 47 lines each year), with
    that year's limits and the Tax Rate Schedules in the Schedule J instructions for its tax lines (44 and 46)."""
    st = _st(status)
    r15, r20 = (Decimal(x) for x in c["gain_rates"]["value"])
    L = {1: max(0, dollars(ti)), 2: dollars(qd), 3: dollars(f4952_4g), 4: dollars(f4952_4e)}
    L[5] = max(0, L[3] - L[4]); L[6] = max(0, L[2] - L[5])
    L[7] = min(dollars(sd15), dollars(sd16)); L[8] = min(L[3], L[4]); L[9] = max(0, L[7] - L[8])
    L[10] = L[6] + L[9]; L[11] = dollars(sd18) + dollars(sd19); L[12] = min(L[9], L[11]); L[13] = L[10] - L[12]
    L[14] = max(0, L[1] - L[13])
    L[15] = c["qdcg_limits"][str(year)]["zero"][st]; L[16] = min(L[1], L[15]); L[17] = min(L[14], L[16])
    L[18] = max(0, L[1] - L[10]); L[19] = min(L[1], c["sdtw_line_19"][str(year)][st]); L[20] = min(L[14], L[19])
    L[21] = max(L[18], L[20]); L[22] = L[16] - L[17]
    for k in (31, 34, 40, 43):
        L[k] = 0
    if L[1] != L[16]:
        L[23] = min(L[1], L[13]); L[24] = L[22]; L[25] = max(0, L[23] - L[24])
        L[26] = c["qdcg_limits"][str(year)]["fifteen"][st]; L[27] = min(L[1], L[26]); L[28] = L[21] + L[22]
        L[29] = max(0, L[27] - L[28]); L[30] = min(L[25], L[29]); L[31] = dollars(L[30] * r15); L[32] = L[24] + L[30]
        if L[1] != L[32]:
            L[33] = L[23] - L[32]; L[34] = dollars(L[33] * r20)
            if dollars(sd19):
                L[35] = min(L[9], dollars(sd19)); L[36] = L[10] + L[21]; L[37] = L[1]; L[38] = max(0, L[36] - L[37])
                L[39] = max(0, L[35] - L[38]); L[40] = dollars(L[39] * Decimal(c["unrecaptured_1250_rate"]["value"]))
            if dollars(sd18):
                L[41] = L[21] + L[22] + L[30] + L[33] + L.get(39, 0); L[42] = L[1] - L[41]
                L[43] = dollars(L[42] * Decimal(c["collectibles_rate"]["value"]))
    L[44] = schedule_tax(L[21], year, status, c)
    L[45] = L[31] + L[34] + L[40] + L[43] + L[44]
    L[46] = schedule_tax(L[1], year, status, c)
    L[47] = min(L[45], L[46])
    return L


def _base_tax(amount, y, b, c, gain3=0, ur3=0):
    """Tax for a base year on amount. gain3, ur3: a third of Schedule J lines 2b and 2c. With elected capital gain the base year's
    Schedule D Tax Worksheet is required; its lines 15 and 16 get the third of 2b (a base-year capital loss doesn't reduce it)
    and line 19 the third of 2c."""
    if amount <= 0:
        return 0, None
    f49 = b.get("form_4952") or {}
    if gain3:
        sd = b.get("schedule_d") or {}
        ncg = dollars(b.get("net_capital_gain"))
        s15 = max(0, dollars(sd.get("15", ncg))) + gain3
        s16 = max(0, dollars(sd.get("16", ncg))) + gain3
        W = base_sdtw(amount, dollars(b.get("qualified_dividends")), s15, s16, sd.get("18"), dollars(sd.get("19")) + ur3, y, b["filing_status"], c,
                      f49.get("4g", 0), f49.get("4e", 0))
        return W[47], W
    sd = b.get("schedule_d") or {}
    if dollars(sd.get("18")) or (dollars(sd.get("19")) and dollars(sd.get("15")) > 0 and dollars(sd.get("16")) > 0) or (dollars(f49.get("4g")) and dollars(f49.get("4e"))):
        W = base_sdtw(amount, dollars(b.get("qualified_dividends")), sd.get("15"), sd.get("16"), sd.get("18"), sd.get("19"), y, b["filing_status"], c,
                      f49.get("4g", 0), f49.get("4e", 0))
        return W[47], W
    if dollars(b.get("qualified_dividends")) or dollars(b.get("net_capital_gain")):
        W = base_qdcg(amount, dollars(b.get("qualified_dividends")), dollars(b.get("net_capital_gain")), y, b["filing_status"], c, f49.get("4g", 0))
        return W[25], W
    return schedule_tax(amount, y, b["filing_status"], c), None


def run(facts, tax_year, taxfn):
    """facts: elected_farm_income (line 2a), elected_net_capital_gain (2b), elected_unrecaptured_1250 (2c), taxable_income
    (Form 1040 line 15), farm_taxable_income (taxable income from farming or fishing, the cap on 2a), regular_tax (Form 1040 line 16
    without Schedule J), base_years {2022|2023|2024: {filing_status, taxable_income (line 15, or the Schedule J amount or Taxable
    Income Worksheet result, may be negative), tax (line 16 section 1 tax, or the Schedule J amount), qualified_dividends,
    net_capital_gain (that year's worksheet inputs), schedule_d {15, 16, 18, 19} and form_4952 {4g, 4e} (that year's, needed
    with elected capital gain or when that year used the Schedule D Tax Worksheet), form_2555 (bool)}},
    total_net_capital_gain (2025 net capital gain, the cap on 2b), elected_unrecaptured_1250 (2c, no more than 2b).
    taxfn(taxable_income, gain_reduction=0, unrecaptured_1250_reduction=0) -> 2025 tax on that taxable income by the regular 2025
    method (line 4), with net capital gain (Schedule D lines 15/16) and Schedule D line 19 reduced by the elected amounts."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    by = facts.get("base_years") or {}
    for y in c["base_years"]["value"]:
        b = by.get(y) or by.get(str(y))
        if not b or b.get("taxable_income") is None or b.get("tax") is None or b.get("filing_status") not in STATUSES:
            gaps.append({"gap_id": f"schj_{y}", "question": f"For income averaging: your {y} filing status, taxable income (Form 1040 line 15, or the Schedule J figure if you averaged that year) and tax (line 16)?"})
        elif b.get("form_2555"):
            oos.append({"item": f"schj_{y}_2555", "why": f"{y}: the base-year Foreign Earned Income Tax Worksheet in the Schedule J instructions isn't built."})
    L = {"1": max(0, dollars(facts.get("taxable_income")))}
    efi = dollars(facts.get("elected_farm_income"))
    cap = min(L["1"], dollars(facts["farm_taxable_income"])) if facts.get("farm_taxable_income") is not None else L["1"]
    if efi > cap:
        notes.append(f"Elected farm income can't be more than taxable income or your taxable income from farming or fishing; limited to {cap:,}.")
        efi = cap
    L["2a"] = efi
    b2 = dollars(facts.get("elected_net_capital_gain"))
    lim2b = min(efi, dollars(facts["total_net_capital_gain"])) if facts.get("total_net_capital_gain") is not None else efi
    if b2 > lim2b:
        notes.append(f"Line 2b can't be more than line 2a or your total net capital gain; limited to {lim2b:,}.")
        b2 = lim2b
    c2 = min(b2, dollars(facts.get("elected_unrecaptured_1250")))
    L["2b"], L["2c"] = b2, c2
    L["3"] = L["1"] - L["2a"]
    # Line 4: the 2025 tax if taxable income were reduced by elected farm income (Reg. 1.1301-1(a)(2)(i)); the capital gain part
    # of it (2b, of which 2c unrecaptured section 1250 gain) comes out of the gain the 2025 worksheet taxes
    L["4"] = taxfn(L["3"], gain_reduction=b2, unrecaptured_1250_reduction=c2) if b2 else taxfn(L["3"])
    if gaps or oos:
        return {"skill": "schedule-j", "tax_year": tax_year, "rules_status": c["status"], "lines": L, "use_schedule_j": False,
                "out_of_scope": oos, "open_items": gaps, "notes": notes, "ready": False}
    y1, y2, y3 = c["base_years"]["value"]
    b22, b23, b24 = ((by.get(y) or by.get(str(y))) for y in (y1, y2, y3))
    L["5"] = dollars(b22["taxable_income"])
    L["6"] = dollars(Decimal(L["2a"]) / Decimal(c["divisor"]["value"]))
    g3 = dollars(Decimal(b2) / Decimal(c["divisor"]["value"])); u3 = dollars(Decimal(c2) / Decimal(c["divisor"]["value"]))
    L["7"] = max(0, L["5"] + L["6"])
    L["8"], W8 = _base_tax(L["7"], y1, b22, c, g3, u3)
    L["9"] = dollars(b23["taxable_income"]); L["10"] = L["6"]; L["11"] = L["9"] + L["10"]
    L["12"], W12 = _base_tax(L["11"], y2, b23, c, g3, u3)
    L["13"] = dollars(b24["taxable_income"]); L["14"] = L["6"]; L["15"] = L["13"] + L["14"]
    L["16"], W16 = _base_tax(L["15"], y3, b24, c, g3, u3)
    L["17"] = L["4"] + L["8"] + L["12"] + L["16"]
    L["18"] = L["17"]
    L["19"] = dollars(b22["tax"]); L["20"] = dollars(b23["tax"]); L["21"] = dollars(b24["tax"])
    L["22"] = L["19"] + L["20"] + L["21"]
    L["23"] = L["18"] - L["22"]
    regular = dollars(facts.get("regular_tax")) if facts.get("regular_tax") is not None else taxfn(L["1"])
    use = L["2a"] > 0 and L["23"] < regular
    if use:
        notes.append(f"Income averaging lowers the tax from {regular:,} to {L['23']:,}. Form 6251 line 10 uses the tax figured without Schedule J (2025 Instructions for Form 6251, line 10).")
    else:
        notes.append(f"Income averaging doesn't help ({L['23']:,} vs {regular:,}); don't attach Schedule J.")
    for_2026 = {"line_5_from_line_11": L["11"], "line_9_from_line_15": L["15"], "line_13_from_line_3": L["3"],
                "line_19_from_line_12": L["12"], "line_20_from_line_16": L["16"], "line_21_from_line_4": L["4"]}
    return {"skill": "schedule-j", "tax_year": tax_year, "rules_status": c["status"], "lines": L,
            "worksheets": {str(y1): W8, str(y2): W12, str(y3): W16}, "regular_tax": regular, "use_schedule_j": use,
            "for_2026_schedule_j": for_2026 if use else None,
            "gives_lines": {"form_1040.tax": L["23"] if use else regular, "form_6251.line_10_tax": regular},
            "out_of_scope": oos, "open_items": gaps, "notes": notes, "ready": True}
