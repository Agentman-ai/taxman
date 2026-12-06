"""Form 1116 (2025): foreign tax credit for individuals, passive and general categories.
One Form 1116 per category; Part IV sums them; line 35 goes to Schedule 3 line 1."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def adjustment_exception(facts, c):
    """Instructions: adjustment exception = QDCGTW line 5 <= $197,300 ($394,600 MFJ/QSS) and foreign
    source qualified dividends + capital gain distributions < $20,000. Returns (qualifies, worksheet_needed)."""
    st = facts["filing_status"]
    ws = {str(k): v for k, v in (facts.get("qdcg_worksheet") or {}).items()}
    needed = bool(ws) and dollars(ws.get("5")) > 0 and dollars(ws.get("23")) < dollars(ws.get("24"))
    lim = c["adjustment_exception"]["qdcgtw_line5_max"].get(st, c["adjustment_exception"]["qdcgtw_line5_max"]["other"])
    fqd = sum(dollars(i.get("qualified_dividends_and_cgd")) for cat in (facts.get("categories") or {}).values() for i in cat.get("items", []))
    ok = dollars(ws.get("5")) <= lim and fqd < c["adjustment_exception"]["foreign_qd_plus_cgd_under"]
    return ok, needed

def category_form(cat, data, common, c):
    """One Form 1116, Parts I-III, for one category."""
    items = data.get("items") or []
    L = {"category": cat, "countries": sorted({i.get("country", "RIC") for i in items})}
    L["1a"] = sum(dollars(i.get("gross_income")) for i in items)
    L["1b"] = bool(data.get("employee_compensation"))
    L["2"] = dollars(data.get("definitely_related_expenses"))
    L["3a"] = common["line_3a"]
    L["3b"] = 0
    L["3c"] = L["3a"] + L["3b"]
    L["3d"] = L["1a"]
    L["3e"] = common["gross_income_all_sources"]
    f = (Decimal(L["3d"]) / Decimal(L["3e"])).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if L["3e"] else Decimal(0)
    f = min(f, Decimal(1))
    L["3f"] = str(f)
    L["3g"] = dollars(Decimal(L["3c"]) * f)
    L["4a"], L["4b"] = 0, 0          # interest allocated to U.S. source (gross foreign income <= $5,000), else referred out
    L["5"] = 0
    L["6"] = L["2"] + L["3g"] + L["4a"] + L["4b"] + L["5"]
    L["7"] = L["1a"] - L["6"]
    L["8"] = sum(dollars(i.get("foreign_tax")) for i in items)
    L["9"] = L["8"]; L["10"] = 0; L["11"] = L["9"] + L["10"]; L["12"] = 0; L["13"] = 0
    L["14"] = L["11"] + L["12"] + L["13"]
    L["15"] = L["7"]; L["16"] = 0
    L["17"] = L["15"] + L["16"]
    L["18"] = common["line_18"]
    if L["17"] <= 0 or L["18"] <= 0:
        L["19"] = "0"; r = Decimal(0)
    else:
        # the form gives no rounding rule for line 19; the exact fraction is used and shown to 4 places
        r = min(Decimal(1), Decimal(L["17"]) / Decimal(L["18"]))
        L["19"] = str(r.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
    L["20"] = common["line_20"]
    L["21"] = dollars(Decimal(L["20"]) * r)
    L["22"] = 0
    L["23"] = L["21"] + L["22"]
    L["24"] = min(L["14"], L["23"])
    L["excess_foreign_tax"] = max(0, L["14"] - L["23"])
    return L

def run(facts, tax_year):
    """facts: filing_status, categories {passive|general: {items: [{country ('RIC' for funds), gross_income,
    qualified_dividends_and_cgd (foreign source part), foreign_tax}], definitely_related_expenses, employee_compensation}},
    itemized (bool), standard_deduction, gross_income_all_sources (IRC 61 gross income from all sources),
    form_1040_line_11b, form_1040_line_14, schedule_1a_line_37, schedule_1a_other_deductions, qbi_deduction,
    form_1040_line_16, schedule_2_line_1z, form_4972_tax, qdcg_worksheet {5, 23, 24}, interest_expense,
    prior_carryover, foreign_losses, form_2555, international_boycott, other_categories."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    cats = {k: v for k, v in (facts.get("categories") or {}).items() if (v.get("items"))}
    def refer(item, why):
        oos.append({"item": item, "why": why})
    for k in (facts.get("other_categories") or []):
        refer(f"form_1116_{k}", f"{k} category income is not built (section 951A, foreign branch, 901(j), treaty re-sourced and lump-sum are referred out).")
    if facts.get("itemized"):
        refer("form_1116_itemized_apportionment", "Apportioning itemized deductions (lines 3a-4b) is not built; only the standard deduction is.")
    if dollars(facts.get("schedule_1a_other_deductions")) or dollars(facts.get("qbi_deduction")):
        refer("form_1116_line_3b", "Schedule 1-A tips/overtime/car-loan deductions or a QBI deduction: their line 3b treatment is not built.")
    if dollars(facts.get("prior_carryover")):
        refer("form_1116_schedule_b", "Foreign tax carryover from earlier years (line 10, Schedule B) is not built.")
    if facts.get("foreign_losses"):
        refer("form_1116_line_5_16", "Foreign or U.S. source losses (lines 5 and 16 allocations and recapture) are not built.")
    if facts.get("form_2555"):
        refer("form_1116_2555", "Foreign earned income exclusion (line 12 reduction; excluded income in 3d/3e) is not built.")
    if facts.get("international_boycott"):
        refer("form_1116_boycott", "International boycott reduction (line 34) is not built.")
    gross_foreign = sum(dollars(i.get("gross_income")) for v in cats.values() for i in v["items"])
    if dollars(facts.get("interest_expense")) and gross_foreign > c["interest_allocation_threshold"]:
        refer("form_1116_line_4", "Gross foreign income over $5,000 with interest expense: the interest apportionment (lines 4a-4b) is not built.")
    if "passive" in cats:
        p_inc = sum(dollars(i.get("gross_income")) for i in cats["passive"]["items"])
        p_tax = sum(dollars(i.get("foreign_tax")) for i in cats["passive"]["items"])
        if p_inc and Decimal(p_tax) / Decimal(p_inc) > Decimal(c["high_tax_kickout_rate"]):
            refer("form_1116_high_tax_kickout", "Passive income may be high-taxed (line 13 kickout to general category); not built.")
    ok, needed = adjustment_exception(facts, c)
    if needed and not ok:
        refer("form_1116_qd_adjustments", "Qualified dividends / capital gain adjustments (line 1a multipliers and Worksheet for Line 18) are required; not built.")
    if not dollars(facts.get("gross_income_all_sources")):
        gaps.append({"gap_id": "form_1116_gross_income", "question": "Gross income from all sources (line 3e) is missing."})
    line_18 = max(0, dollars(facts.get("form_1040_line_11b")) - dollars(facts.get("form_1040_line_14")) + dollars(facts.get("schedule_1a_line_37")))
    line_20 = max(0, dollars(facts.get("form_1040_line_16")) + dollars(facts.get("schedule_2_line_1z")) - dollars(facts.get("form_4972_tax")))
    common = {"line_3a": 0 if facts.get("itemized") else dollars(facts.get("standard_deduction")),
              "gross_income_all_sources": dollars(facts.get("gross_income_all_sources")), "line_18": line_18, "line_20": line_20}
    forms = {k: category_form(k, v, common, c) for k, v in cats.items()}
    P4 = {ln: 0 for ln in ("25", "26", "27", "28", "29", "30", "31")}
    for k, L in forms.items():
        P4[c["part_iv_line"][k]] = L["24"]
    P4["32"] = sum(P4[ln] for ln in ("25", "26", "27", "28", "29", "30", "31"))
    P4["33"] = min(line_20, P4["32"])
    P4["34"] = 0
    P4["35"] = P4["33"] - P4["34"]
    excess = {k: L["excess_foreign_tax"] for k, L in forms.items() if L["excess_foreign_tax"]}
    notes = []
    if excess:
        notes.append(f"Unused foreign tax {excess} can be carried back 1 year and forward 10 years; track it with Schedule B (Form 1116), not built.")
    credit = 0 if oos else P4["35"]
    return {"skill": "form-1116", "tax_year": tax_year, "rules_status": c["status"], "required": bool(forms),
            "forms": forms, "part_iv": P4, "adjustment_exception": {"qualifies": ok, "worksheet_needed": needed},
            "excess_foreign_tax": excess, "notes": notes,
            "gives_lines": {"schedule_3.foreign_tax_credit": credit},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
