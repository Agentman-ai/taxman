"""Form 1116 (2025, 2026 draft): foreign tax credit for individuals.
Categories built: passive, general, foreign branch, and income re-sourced by treaty (one form per treaty country).
One Form 1116 per category; Part IV sums them; line 35 goes to Schedule 3 line 1.
Also built: Schedule B (Form 1116) carryover reconciliation per category, and the line 12 reduction for
foreign tax on income excluded on Form 2555 (with the excluded income added to line 3d)."""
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

def category_form(cat, data, common, c, extra=None):
    """One Form 1116, Parts I-III, for one category. extra: {excluded_income (Form 2555 income in this
    category, added to 3d and taken out of 1a), line_12 (reduction, positive), line_10 (carryover in)}."""
    extra = extra or {}
    items = data.get("items") or []
    L = {"category": cat, "countries": sorted({i.get("country", "RIC") for i in items})}
    if data.get("treaty_country"):
        L["treaty_country"] = data["treaty_country"]
    excluded = dollars(extra.get("excluded_income"))
    L["1a"] = max(0, sum(dollars(i.get("gross_income")) for i in items) - excluded)
    L["1b"] = bool(data.get("employee_compensation"))
    L["2"] = dollars(data.get("definitely_related_expenses"))
    L["3a"] = common["line_3a"]
    L["3b"] = 0
    L["3c"] = L["3a"] + L["3b"]
    L["3d"] = L["1a"] + excluded      # instructions: line 3d includes foreign earned income excluded on Form 2555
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
    L["9"] = L["8"]; L["10"] = dollars(extra.get("line_10")); L["11"] = L["9"] + L["10"]
    L["12"] = min(L["9"], dollars(extra.get("line_12")))   # a reduction: shown in parentheses on the form
    L["13"] = 0
    L["14"] = L["11"] - L["12"] + L["13"]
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
    L["excess_foreign_tax"] = max(0, current_taxes(L) - L["23"])
    return L

def current_taxes(L):
    """Schedule B definitions: this year's foreign taxes available for credit, the sum of lines 9, 12 and 13."""
    return L["9"] - L["12"] + L["13"]

def schedule_b(L, carry, tax_year, c):
    """Schedule B (Form 1116), one per category. carry: {by_year: {year: prior Schedule B line 8 amount},
    adjustments: {year: amount} (line 2), carryback: amount of this year's excess carried back (line 7)}.
    Line 4 uses carryover oldest year first, up to the excess limitation; the 10th preceding year's unused
    carryover expires (line 5); this year's excess foreign tax is generated on line 6."""
    n = c["carryover"]["carryforward_years"]
    years = [tax_year - k for k in range(n, 0, -1)]          # columns (i)-(xii): 10th .. 1st preceding
    by = {int(k): dollars(v) for k, v in ((carry or {}).get("by_year") or {}).items()}
    adj = {int(k): dollars(v) for k, v in ((carry or {}).get("adjustments") or {}).items()}
    old = sorted(y for y in set(by) | set(adj) if y < years[0] and (by.get(y) or adj.get(y)))
    rows = {y: {"1": by.get(y, 0), "2": adj.get(y, 0)} for y in years}
    for y in years:
        rows[y]["3"] = rows[y]["1"] + rows[y]["2"]
    excess_limitation = max(0, L["23"] - current_taxes(L))
    left = excess_limitation
    for y in years:
        use = min(max(0, rows[y]["3"]), left); left -= use
        rows[y]["4"] = -use
    first = years[0]
    rows[first]["5"] = -(rows[first]["3"] + rows[first]["4"])
    for y in years[1:]:
        rows[y]["5"] = 0
    gen = L["excess_foreign_tax"]
    back = min(gen, dollars((carry or {}).get("carryback")))
    cur = {"6": gen, "7": -back, "8": gen - back}
    for y in years:
        rows[y]["8"] = rows[y]["3"] + rows[y]["4"] + rows[y]["5"]
    tot = {ln: sum(rows[y][ln] for y in years) for ln in ("1", "2", "3", "4", "5")}
    tot.update({"6": gen, "7": -back, "8": sum(rows[y]["8"] for y in years) + cur["8"]})
    out = {str(y): rows[y]["8"] for y in years if rows[y]["8"]}
    if cur["8"]:
        out[str(tax_year)] = cur["8"]
    return {"category": L["category"], "treaty_country": L.get("treaty_country"), "columns": {str(y): rows[y] for y in years if any(rows[y].values())},
            "current_year": cur, "totals": tot, "excess_limitation": excess_limitation, "carryover_out": out,
            "too_old": [str(y) for y in old]}

def excluded_income_and_reduction(items, people):
    """Form 2555 with Form 1116 (instructions, lines 1a, 3d and 12). items: general category items, each with
    person (default taxpayer). people: {person: Form 2555 lines plus optional deductions_allocable_to_foreign_earned_income
    and foreign_tax_base_if_not_segregable}. Returns (excluded income in these items, line 12 reduction, gaps, refer)."""
    excluded, reduction, gaps, refer = Decimal(0), Decimal(0), [], []
    for person, P in sorted((people or {}).items()):
        mine = [i for i in items if i.get("person", "taxpayer") == person]
        G = sum(dollars(i.get("gross_income")) for i in mine)
        T = sum(dollars(i.get("foreign_tax")) for i in mine)
        L27, L43, L44, L45, L50 = (dollars(P.get(k)) for k in ("27", "43", "44", "45", "50"))
        if not mine or not L43:
            continue
        if L50:
            refer.append({"item": f"form_1116_housing_deduction_{person}", "why": "A foreign housing deduction (Form 2555 line 50) with Form 1116: its allocation is not built."})
            continue
        # share of the excluded amount that is in these items (all of it when the items are all the foreign earned income)
        excluded += min(Decimal(G), Decimal(L43) * Decimal(G) / Decimal(L27)) if L27 else Decimal(0)
        num = Decimal(L45)                                   # excluded amounts minus deductions allocable to them
        if P.get("foreign_tax_base_if_not_segregable") is not None:
            den = Decimal(dollars(P["foreign_tax_base_if_not_segregable"]))
        elif L44 and P.get("deductions_allocable_to_foreign_earned_income") is None:
            gaps.append({"gap_id": f"form_1116_2555_deductions_{person}", "question": f"Form 2555 ({person}) has deductions allocable to excluded income. "
                         "What are the total deductions allocable to all of the foreign earned income (needed for the Form 1116 line 12 fraction)?"})
            continue
        else:
            den = Decimal(L27 - dollars(P.get("deductions_allocable_to_foreign_earned_income", L44)) - L50)
        if den > 0:
            reduction += Decimal(T) * min(Decimal(1), num / den)
    return dollars(excluded), dollars(reduction), gaps, refer

KINDS = ("dividends", "interest", "royalties", "capital_gain", "earned", "rent", "other")

def citizen_resident_worksheet(w, facts, c):
    """Pub. 514 Worksheet. Additional Foreign Tax Credit on U.S. Income, for a U.S. citizen resident in a treaty
    country whose treaty limits re-sourcing (one worksheet per category). w: {country, category, items: [{kind
    (dividends|interest|royalties|capital_gain|earned|rent|other), gross, net (earned: after allocable employee
    expenses; rent: after direct expenses; default gross), us_tax_at_source: full|treaty_rate|exempt, treaty_rate}],
    residence_tax_on_us_income (line 17), residence_credit_for_us_tax (line 18)}.
    Returns (lines, gaps, refer)."""
    t = c["citizen_resident_treaty"]
    country = t["country_codes"].get(str(w.get("country", "")).upper(), w.get("country"))
    gaps, refer = [], []
    if country in t["not_by_worksheet"]:
        refer.append({"item": "form_1116_citizen_resident_treaty_credit", "why": f"The additional credit under the treaty with {country} isn't figured with the Pub. 514 worksheet; not built."})
        return None, gaps, refer
    if country not in t["countries"]:
        refer.append({"item": "form_1116_citizen_resident_treaty_credit", "why": f"{country}: not one of the treaties with the limited re-sourcing rule listed in Pub. 514; not built."})
        return None, gaps, refer
    L = {"country": country, "category": w.get("category", "passive")}
    col_a = col_b = 0
    full, rated, exempt = 0, [], []
    for it in w.get("items") or []:
        g = dollars(it.get("gross")); n = dollars(it.get("net", it.get("gross")))
        if it.get("kind") not in KINDS:
            gaps.append({"gap_id": "treaty_credit_kind", "question": f"What kind of U.S. income is {it.get('kind')!r} (dividends, interest, royalties, capital gain, earned, rent, other)?"})
        col_a += g; col_b += n
        mode = it.get("us_tax_at_source")
        if mode == "full":
            full += n
        elif mode == "treaty_rate":
            if it.get("treaty_rate") is None:
                gaps.append({"gap_id": "treaty_credit_rate", "question": f"What U.S. tax rate does the {country} treaty allow on this {it.get('kind')} (IRS tax treaty tables)?"})
            else:
                rated.append(dollars(Decimal(g) * Decimal(str(it["treaty_rate"]))))
        elif mode == "exempt":
            exempt.append(it.get("kind"))
        else:
            gaps.append({"gap_id": "treaty_credit_source_tax", "question": f"Under the {country} treaty, may the U.S. tax this {it.get('kind')} of a resident who isn't a U.S. citizen fully, at a reduced treaty rate, or not at all?"})
    for k in ("residence_tax_on_us_income", "residence_credit_for_us_tax"):
        if w.get(k) is None:
            gaps.append({"gap_id": f"treaty_credit_{k}", "question": {"residence_tax_on_us_income": f"How much {country} tax was there on this U.S. income before any {country} credit for U.S. tax (in dollars)?",
                         "residence_credit_for_us_tax": f"How much credit did {country} allow for U.S. tax on this income (in dollars)?"}[k]})
    L["8_col_a"], L["8_col_b"] = col_a, col_b
    L["9"] = max(0, dollars(facts.get("form_1040_line_16")) + dollars(facts.get("schedule_2_line_1z")))
    L["10"] = dollars(facts.get("form_1040_line_11b"))
    r = (Decimal(L["9"]) / Decimal(L["10"])) if L["10"] > 0 else Decimal(0)
    L["11"] = str(r.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))   # no rounding rule given; exact ratio used
    L["12"] = dollars(r * col_b)
    L["13b"] = dollars(r * full)
    L["14c"] = sum(rated)
    L["16"] = L["13b"] + L["14c"]
    L["not_taxable_at_source"] = exempt
    L["17"] = dollars(w.get("residence_tax_on_us_income"))
    L["18"] = dollars(w.get("residence_credit_for_us_tax"))
    hi = max(L["16"], L["18"])
    L["19"] = max(0, L["12"] - hi)
    L["20a"], L["20b"] = L["17"], hi
    L["20c"] = max(0, L["17"] - hi)
    L["21"] = min(L["19"], L["20c"])
    return L, gaps, refer

def run(facts, tax_year):
    """facts: filing_status; categories {passive|general|foreign_branch: {items: [{country ('RIC' for funds), gross_income,
    qualified_dividends_and_cgd (foreign source part), foreign_tax, person (general category with Form 2555)}],
    definitely_related_expenses, employee_compensation}}; citizen_resident_credit [Pub. 514 worksheet inputs, see
    citizen_resident_worksheet]; treaty_resourced [{country, items, definitely_related_expenses,
    citizen_resident_relief}]; carryovers {category (or treaty_resourced_<country>): {by_year {year: prior Schedule B
    line 8}, adjustments {year: amount}, carryback}}; form_2555 {person: Form 2555 lines} (or True when not built);
    itemized (bool), standard_deduction, gross_income_all_sources (IRC 61 gross income from all sources, including
    income excluded on Form 2555), form_1040_line_11b, form_1040_line_14, schedule_1a_line_37,
    schedule_1a_other_deductions, qbi_deduction, form_1040_line_16, schedule_2_line_1z, form_4972_tax,
    qdcg_worksheet {5, 23, 24}, interest_expense, prior_carryover (a total without the year detail),
    foreign_losses, international_boycott, other_categories."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    cats = {k: v for k, v in (facts.get("categories") or {}).items() if (v.get("items"))}
    def refer(item, why):
        oos.append({"item": item, "why": why})
    for k in list(cats):
        if k not in c["categories_built"]:
            refer(f"form_1116_{k}", f"{k} category income is not built."); cats.pop(k)
    for t in facts.get("treaty_resourced") or []:
        cc = t.get("country")
        if t.get("citizen_resident_relief"):
            gaps.append({"gap_id": "form_1116_citizen_resident_worksheet", "question": "This U.S. income is re-sourced only under the treaty's rule for U.S. citizens "
                         "living there: give it as citizen_resident_credit (Pub. 514 worksheet) instead - its kind, amount, the treaty's U.S. tax at source, "
                         "and the residence country's tax and credit on it."})
        elif not cc:
            gaps.append({"gap_id": "form_1116_treaty_country", "question": "Which treaty country re-sources this income?"})
        elif t.get("items"):
            cats[f"treaty_resourced_{cc}"] = {**t, "treaty_country": cc}
    if any(k.startswith("treaty_resourced_") for k in cats):
        notes.append("Income re-sourced by treaty: a treaty-based return position is usually disclosed on Form 8833 (not built); see Form 1116 instructions, category f.")
    for k in (facts.get("other_categories") or []):
        refer(f"form_1116_{k}", f"{k} category income is not built (section 951A, section 901(j) and lump-sum distributions are referred out).")
    if facts.get("itemized"):
        refer("form_1116_itemized_apportionment", "Apportioning itemized deductions (lines 3a-4b) is not built; only the standard deduction is.")
    if dollars(facts.get("schedule_1a_other_deductions")) or dollars(facts.get("qbi_deduction")):
        refer("form_1116_line_3b", "Schedule 1-A tips/overtime/car-loan deductions or a QBI deduction: their line 3b treatment is not built.")
    carry = {k: v for k, v in (facts.get("carryovers") or {}).items() if v}
    if dollars(facts.get("prior_carryover")) and not carry:
        gaps.append({"gap_id": "form_1116_carryover_by_year", "question": "For the foreign tax carried over from earlier years: from last year's Schedule B (Form 1116) "
                     "line 8, what amount is left for each year and each category (passive, general, ...)?"})
    for k in carry:
        if k not in cats:
            cats[k] = {"items": [], **({"treaty_country": k[len("treaty_resourced_"):]} if k.startswith("treaty_resourced_") else {})}
            if k.split("_resourced_")[0] not in c["categories_built"] and not k.startswith("treaty_resourced_"):
                refer(f"form_1116_{k}", f"Carryover in the {k} category, which is not built."); cats.pop(k)
    if facts.get("foreign_losses"):
        refer("form_1116_line_5_16", "Foreign or U.S. source losses (lines 5 and 16 allocations and recapture) are not built.")
    people = facts.get("form_2555")
    if people and not isinstance(people, dict):
        refer("form_1116_2555", "Foreign earned income exclusion with Form 1116: the Form 2555 lines are needed (line 12 reduction; excluded income in 3d).")
        people = None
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
    extra = {k: {} for k in cats}
    if people and "general" in cats:
        exc, red, g2, r2 = excluded_income_and_reduction(cats["general"]["items"], people)
        gaps += g2; oos += r2
        extra["general"] = {"excluded_income": exc, "line_12": red}
    worksheets, additional = [], 0
    for w in facts.get("citizen_resident_credit") or []:
        W, g2, r2 = citizen_resident_worksheet(w, facts, c)
        gaps += g2; oos += r2
        if not W:
            continue
        k = W["category"]
        if k not in cats:
            cats[k] = {"items": []}; extra[k] = {}
        # the residence-country tax on U.S. income is foreign tax paid in this category (line 8); the additional
        # credit comes out of the regular limit on line 12 and is added on Part IV line 32 (Pub. 514, line 21)
        cats[k] = {**cats[k], "items": list(cats[k]["items"]) + [{"country": W["country"], "gross_income": 0, "foreign_tax": W["17"]}]}
        extra[k]["line_12"] = dollars(extra[k].get("line_12")) + W["21"]
        worksheets.append(W); additional += W["21"]
    if worksheets:
        notes.append("Attach the Pub. 514 worksheet (Additional Foreign Tax Credit on U.S. Income) to Form 1116; Form 8833 isn't needed for this credit.")
    sched_b_in = {}
    for k, v in carry.items():
        if k in cats:
            by = {int(y): dollars(a) for y, a in (v.get("by_year") or {}).items()}
            adj = {int(y): dollars(a) for y, a in (v.get("adjustments") or {}).items()}
            first = tax_year - c["carryover"]["carryforward_years"]
            extra[k]["line_10"] = sum(by.get(y, 0) + adj.get(y, 0) for y in set(by) | set(adj) if first <= y < tax_year)
            sched_b_in[k] = v
            old = sorted(y for y in by if y < first and by[y])
            if old:
                notes.append(f"Foreign tax carryover from {', '.join(map(str, old))} ({k}) is more than {c['carryover']['carryforward_years']} years old and has expired.")
    forms = {k: category_form(k, v, common, c, extra[k]) for k, v in cats.items()}
    P4 = {ln: 0 for ln in ("25", "26", "27", "28", "29", "30", "31")}
    for k, L in forms.items():
        ln = c["part_iv_line"]["treaty_resourced" if k.startswith("treaty_resourced_") else k]
        P4[ln] += L["24"]
    P4["32"] = sum(P4[ln] for ln in ("25", "26", "27", "28", "29", "30", "31")) + additional   # Pub. 514 worksheet line 21
    P4["33"] = min(line_20, P4["32"])
    P4["34"] = 0
    P4["35"] = P4["33"] - P4["34"]
    sched_b = {k: schedule_b(L, sched_b_in.get(k), tax_year, c) for k, L in forms.items() if k in sched_b_in or L["excess_foreign_tax"]}
    excess = {k: L["excess_foreign_tax"] for k, L in forms.items() if L["excess_foreign_tax"]}
    carry_out = {k: b["carryover_out"] for k, b in sched_b.items() if b["carryover_out"]}
    if excess:
        notes.append(f"Unused foreign tax {excess} carries forward 10 years (or back 1 year, to an excess limitation year); see schedule_b. "
                     "Keep each year's Schedule B (Form 1116); next year's line 1 comes from this year's line 8.")
    credit = 0 if oos else P4["35"]
    return {"skill": "form-1116", "tax_year": tax_year, "rules_status": c["status"], "required": bool(forms),
            "forms": forms, "part_iv": P4, **({"citizen_resident_worksheets": worksheets} if worksheets else {}), **({"schedule_b": sched_b} if sched_b else {}), **({"carryover_out": carry_out} if carry_out else {}),
            "adjustment_exception": {"qualifies": ok, "worksheet_needed": needed},
            "excess_foreign_tax": excess, "notes": notes,
            "gives_lines": {"schedule_3.foreign_tax_credit": credit},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
