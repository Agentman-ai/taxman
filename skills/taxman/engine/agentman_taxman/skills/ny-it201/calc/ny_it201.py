"""New York resident return (Form IT-201) for a full-year New York State resident, built on the federal result.

run(facts, fed, tax_year) -> {"lines": IT-201 by line, "it196": {...} or None, "it213"/"it215"/"it216"/"it270"/"it272": {...} or None,
"open_items": [...], "out_of_scope": [...], "notes": [...], "summary": {...}}

facts is the person's facts file as given (W-2s still listed, so boxes 15-20 can be read); the New York answers are in
facts["new_york"]. fed is what the federal pipeline returns. Every amount is whole dollars. Rules per year in
rules/{year}/ (constants.json with sources; the 2025 NYS and NYC tax tables; the IT-216 limitation table).
New York City and Yonkers taxes are figured for full-year residents of those cities.
"""
from decimal import Decimal
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars, round4 = SC.D, SC.dollars, SC.round4
SKILL = "ny-it201"
SCHED = {"single": "single", "mfs": "single", "mfj": "mfj", "qss": "mfj", "qw": "mfj", "hoh": "hoh"}
COL = {"single": 2, "mfs": 2, "mfj": 3, "qss": 3, "qw": 3, "hoh": 4}       # tax table columns
CHILD = {"son", "daughter", "child", "stepchild", "stepson", "stepdaughter", "foster child", "foster_child", "adopted child",
         "brother", "sister", "half brother", "half sister", "stepbrother", "stepsister", "sibling", "grandchild", "grandson",
         "granddaughter", "niece", "nephew"}
YEAR_END = "{}-12-31"


def load_rules(tax_year, name="constants.json"):
    return SC.load_rules(SKILL, tax_year, name, label="New York")


def sk(status):
    return "qss" if status in ("qss", "qw") else status


# ---------------------------------------------------------------- tax
def table_tax(ti, status, rows):
    """A printed 2025 tax table (NYS or NYC): the row where at least <= taxable income < less than."""
    col = COL[status]
    for r in rows:
        if r[0] <= ti < r[1]:
            return r[col]
    raise ValueError("taxable income outside the tax table")


def nys_tax(ti, agi, status, c, Y):
    """IT-201 line 39 and how it was found: the tax table, the rate schedule, or a tax computation worksheet."""
    if ti <= 0:
        return 0, "none", None
    sched = c["nys_rate_schedule"]["value"][SCHED[status]]
    t = c["nys_tax_table"]["value"]
    if agi <= t["agi_up_to"]:
        if ti < t["taxable_income_under"]:
            return table_tax(ti, status, load_rules(Y, t["file"])["rows"]), "tax_table", None
        return dollars(SC.bracket_tax(ti, sched)), "rate_schedule", None
    rc = c["nys_recapture"]["value"]
    if agi > rc["flat_over_agi"]:
        return dollars(D(ti) * D(rc["flat_rate"])), "worksheet_flat", {"rate": rc["flat_rate"]}
    w = rc["by_status"][SCHED[status]]
    f = w["first"]
    if ti <= f["taxable_income_up_to"]:
        l3 = D(ti) * D(f["rate"])
        if agi >= f["stop_at_agi"]:
            return dollars(l3), "worksheet_1", {"3": l3}
        l4 = SC.bracket_tax(ti, sched)
        l7 = round4((D(agi) - rc["agi_over"]) / rc["phase_in"])
        ws = {"3": l3, "4": l4, "5": l3 - l4, "6": agi - rc["agi_over"], "7": l7, "8": (l3 - l4) * l7}
        return dollars(l4 + (l3 - l4) * l7), "worksheet_1", ws
    for s in w["segments"]:
        if ti > s["ti_over"] and (s["ti_up_to"] is None or ti <= s["ti_up_to"]):
            l3 = SC.bracket_tax(ti, sched)
            l7 = min(agi - s["agi_over"], rc["phase_in"])
            l8 = round4(D(l7) / rc["phase_in"])
            ws = {"3": l3, "4": s["recapture_base"], "5": s["incremental_benefit"], "6": agi - s["agi_over"], "7": l7, "8": l8,
                  "9": D(s["incremental_benefit"]) * l8}
            return dollars(l3 + s["recapture_base"] + D(s["incremental_benefit"]) * l8), "worksheet_recapture", ws
    raise ValueError("no tax computation worksheet")


def nyc_tax(ti, status, c, Y):
    if ti <= 0:
        return 0
    if ti < c["nyc_tax_table"]["value"]["taxable_income_under"]:
        return table_tax(ti, status, load_rules(Y, "nyc_tax_table.json")["rows"])
    return dollars(SC.bracket_tax(ti, c["nyc_rate_schedule"]["value"][SCHED[status]]))


def household(fagi, people, rows_or_list, single=False):
    """NYS and NYC household credit tables: rows are [not over, amounts by number of people 1-7, add per person over 7]."""
    if single:
        for top, amt in rows_or_list:
            if fagi <= top:
                return amt
        return 0
    for top, amts, extra in rows_or_list["rows"]:
        if fagi <= top:
            return amts[min(people, 7) - 1] + max(0, people - 7) * extra
    return 0


# ---------------------------------------------------------------- helpers
def _people(facts, status):
    p = [("taxpayer", facts.get("taxpayer_date_of_birth"))]
    if status == "mfj":
        p.append(("spouse", facts.get("spouse_date_of_birth")))
    return p


def _kids(facts, Y, under):
    """Dependents who are qualifying children by relationship, lived with you over half the year, under `under` on Dec 31."""
    out = []
    for d in facts.get("dependents") or []:
        rel = str(d.get("relationship") or "").lower().replace("_", " ")
        dob = d.get("date_of_birth")
        if not dob or rel not in CHILD or (d.get("months_lived_with_you") or 12) <= 6:
            continue
        age = SC.age_at(dob, YEAR_END.format(Y))
        if age < under and d.get("id_type", "ssn_valid_for_work") in ("ssn_valid_for_work", "ssn_not_valid_for_work", "itin"):
            out.append({**d, "age": age})
    return out


def _investment_income(L):
    return dollars(L.get("2a")) + dollars(L.get("2b")) + dollars(L.get("3b")) + max(0, dollars(L.get("7a", L.get("7"))))


def _lookup(table, x):
    for top, val in table:
        if top is None or x <= top:
            return val


def _eic_children(facts, fed):
    """The children on federal Schedule EIC, matched to the facts' dependents for SSNs and dates of birth."""
    by = {(d.get("name") or " ".join(x for x in (d.get("first_name"), d.get("last_name")) if x)): d for d in facts.get("dependents") or []}
    out = []
    for c in fed.get("schedule_eic") or []:
        d = by.get(c.get("name"), {})
        out.append({**d, "name": c.get("name"), "relationship": c.get("relationship") or d.get("relationship"),
                    "months_lived_with_you": c.get("months", 12), "full_time_student": c.get("student"), "disabled": c.get("disabled")})
    return out


# ---------------------------------------------------------------- IT-196
def it196(facts, fed, ny, c, status, fagi, nyagi, Y, open_items, oos):
    fsa = SC.federal_schedule_a(facts, fed, Y, oos, "ny", "New York")
    if fsa is None:
        return None
    r = c["itemized"]["value"]
    a = lambda k: dollars(fsa.get(k))
    L = {}
    L["1"] = a("1"); L["2"] = fagi; L["3"] = dollars(D(fagi) * D(r["medical_floor"])); L["4"] = max(0, L["1"] - L["3"])
    L["5"], L["6"], L["7"] = a("5a"), a("5b"), a("5c")
    L["5_box"] = "b" if fsa.get("5a_sales_tax") or (facts.get("itemized_facts") or {}).get("use_sales_tax") else "a"
    L["8"] = a("6") + dollars(ny.get("foreign_real_property_taxes"))
    L["9"] = sum(L[k] for k in ("5", "6", "7", "8"))
    over = dollars(ny.get("mortgage_interest_over_federal_limit")) + dollars(ny.get("home_equity_interest_not_for_home"))
    t1 = (facts.get("itemized_facts") or {})
    if t1.get("mortgage_average_balance") and D(t1.get("mortgage_average_balance")) > 750000 and ny.get("mortgage_interest_over_federal_limit") is None:
        open_items.append({"gap_id": "ny_mortgage_limit", "question": "Your mortgage is over $750,000. New York allows interest on up to $1,000,000 of mortgage debt (the 2017 rule): how much interest did you pay on the part between $750,000 and $1,000,000?"})
    L["10"] = a("8a") + over; L["11"] = a("8b"); L["12"] = a("8c"); L["14"] = a("9")
    L["15"] = L["10"] + L["11"] + L["12"] + L["14"]
    L["16"], L["17"], L["18"] = a("11"), a("12"), a("13")
    L["16a"] = L["16"]
    L["19"] = L["16"] + L["17"] + L["18"]
    if L["16"] > fagi * D("0.5"):
        oos.append({"item": "ny_charity_limit", "why": "Cash gifts over 50% of federal AGI: New York uses the 2017 federal percentage limits. Not built."})
    if dollars(ny.get("casualty_loss")) or a("15"):
        oos.append({"item": "ny_casualty", "why": "Casualty or theft losses on Form IT-196 line 20. Not built."})
    m = ny.get("misc_deductions") or {}
    L["21"], L["23"], L["24"] = dollars(m.get("unreimbursed_employee_expenses")), dollars(m.get("tax_preparation_fees")), dollars(m.get("other_expenses"))
    L["25"] = L["21"] + L["23"] + L["24"]; L["26"] = fagi; L["27"] = dollars(D(fagi) * D(r["misc_floor"])); L["28"] = max(0, L["25"] - L["27"])
    L["39"] = a("16")
    L["29"] = L["39"]
    total = L["4"] + L["9"] + L["15"] + L["19"] + L["28"] + L["39"]
    ws40 = None
    thr = r["total_limit_agi"][sk(status)]
    L["40"] = total
    if fagi > thr:
        w2 = L["4"] + L["14"] + L["16a"] + L["29"]
        if w2 < total:
            l3 = total - w2; l4 = dollars(D(l3) * D(r["total_limit_max"])); l8 = dollars((D(fagi) - thr) * D(r["total_limit_rate"]))
            l9 = min(l4, l8)
            L["40"] = total - l9
            ws40 = {"1": total, "2": w2, "3": l3, "4": l4, "5": fagi, "6": thr, "7": fagi - thr, "8": l8, "9": l9, "10": L["40"]}
    # line 41: state and local income (or sales) tax is not deductible in New York
    if ws40:
        ratio = round4(D(ws40["9"]) / ws40["3"])
        L["41"] = L["5"] - dollars(D(L["5"]) * ratio)
    else:
        L["41"] = L["5"]
    L["42"] = L["40"] - L["41"]; L["44"] = 0; L["45"] = L["42"] + L["44"]
    adj = r["adjustment"]
    if nyagi <= 100000:
        L["46"] = 0; L["47"] = L["45"]
    elif nyagi <= adj["half_up_to"]:
        st = adj["start"][sk(status)]
        if nyagi <= adj["band2_start"]:
            ex = nyagi - st
            L["46"] = 0 if ex <= 0 else dollars(round4(D(min(ex, adj["phase"])) / adj["phase"]) * D(L["45"]) * D(adj["rate"]))
        elif nyagi <= adj["band2_end"]:
            l3 = dollars(D(L["45"]) * D(adj["rate"]))
            L["46"] = l3 + dollars(round4(D(min(nyagi - adj["band2_start"], adj["phase"])) / adj["phase"]) * l3)
        else:
            L["46"] = dollars(D(L["45"]) * D(adj["half"]))
        L["47"] = L["45"] - L["46"]
    elif nyagi <= adj["over_10m"]:
        L["46"] = 0; L["47"] = dollars(D(L["19"]) * D(adj["over_1m_share_of_charity"]))
    else:
        L["46"] = 0; L["47"] = dollars(D(L["19"]) * D(adj["over_10m_share_of_charity"]))
    L["48"] = 0
    L["49"] = L["47"] + L["48"]
    return {"lines": L, "line_40_worksheet": ws40}


# ---------------------------------------------------------------- the return
def run(facts, fed, tax_year=2025):
    Y = tax_year
    c = load_rules(Y)
    ny = facts.get("new_york") or {}
    status = facts.get("filing_status", "single")
    open_items, oos, notes = [], [], []
    F = fed["lines"]; s1 = (fed.get("forms") or {}).get("schedule_1") or {}; V = fed.get("values") or {}
    g = lambda k: dollars(s1.get(k))
    nyc = bool(ny.get("nyc_resident")); yonkers = bool(ny.get("yonkers_resident"))
    dependent = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))

    if ny.get("residency", "full_year") != "full_year":
        oos.append({"item": "ny_part_year", "why": "Part-year residents and nonresidents file Form IT-203. Not built."})
    if ny.get("filing_status") and ny["filing_status"] != status:
        oos.append({"item": "ny_filing_status", "why": "A New York filing status different from federal (one spouse a nonresident). Not built."})
    if nyc and ny.get("nyc_part_year"):
        oos.append({"item": "ny_nyc_part_year", "why": "Part-year New York City residents complete Form IT-360.1. Not built."})
    if nyc and status == "mfj" and ny.get("spouse_nyc_resident") is False:
        oos.append({"item": "ny_nyc_one_spouse", "why": "Only one spouse lived in New York City: the city tax is figured as if filing separately (line 51). Not built."})
    others = SC.other_state_w2s(facts, "NY")
    if others or ny.get("other_state_income"):
        oos.append({"item": "ny_resident_credit", "why": "Income taxed by another state (" + (", ".join(others) if others else "other state") + "): the resident credit (Form IT-112-R, line 41) isn't built."})
    if ny.get("nyc_resident") is None and str(ny.get("county") or "").strip().lower() in ("bronx", "kings", "new york", "queens", "richmond"):
        nyc = True
    if ny.get("nyc_resident") is None and ny.get("county") is None:
        open_items.append({"gap_id": "ny_city", "question": "Did you live in New York City (any of the five boroughs) or Yonkers all year? Which New York county?"})

    L = {}
    # ---- federal income and adjustments (lines 1-19)
    L["1"] = dollars(F.get("1z")); L["2"] = dollars(F.get("2b")); L["3"] = dollars(F.get("3b")); L["4"] = g("1"); L["5"] = g("2a")
    L["6"] = g("3"); L["7"] = dollars(F.get("7a", F.get("7"))); L["8"] = g("4"); L["9"] = dollars(F.get("4b")); L["10"] = dollars(F.get("5b"))
    L["11"] = g("5"); L["12"] = dollars(ny.get("rental_real_estate_in_line_11", 0)); L["13"] = g("6"); L["14"] = g("7"); L["15"] = dollars(F.get("6b"))
    total_income = dollars(F.get("9"))
    L["16"] = total_income - sum(L[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "13", "14", "15"))
    L["17"] = total_income
    L["18"] = dollars(F.get("10"))
    L["19"] = dollars(F.get("11b", F.get("11a")))
    fagi = L["19"]
    if L["11"] and ny.get("rental_real_estate_in_line_11") is None and (fed.get("forms") or {}).get("schedule_e"):
        open_items.append({"gap_id": "ny_rental_line_12", "question": "How much of your Schedule E income (rentals, royalties, partnerships) was from rental real estate? IT-201 line 12 asks for it."})

    # ---- New York additions (20-24)
    exempt = dollars(F.get("2a"))
    if exempt and ny.get("tax_exempt_interest_from_new_york") is None:
        open_items.append({"gap_id": "ny_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from New York State or New York municipal bonds (or New York municipal funds)? New York taxes the rest."})
    L["20"] = max(0, exempt - dollars(ny.get("tax_exempt_interest_from_new_york", exempt)))
    L["21"] = dollars(ny.get("public_employee_414h"))
    if dollars(ny.get("ny_529_nonqualified_withdrawal")):
        oos.append({"item": "ny_529_addition", "why": "A nonqualified withdrawal from a New York 529 account (line 22 worksheet). Not built."})
    if ny.get("other_additions") or ny.get("other_subtractions"):
        oos.append({"item": "ny_it225", "why": "Other New York additions or subtractions (Form IT-225). Not built."})
    L["22"] = 0; L["23"] = 0
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "ny_depreciation", "why": "Assets placed in service in 2025: New York doesn't follow federal bonus depreciation (Form IT-398, IT-225 addition A-205). Not built."})
    L["24"] = L["19"] + L["20"] + L["21"] + L["22"] + L["23"]

    # ---- New York subtractions (25-32)
    L["25"] = L["4"]
    gov = ny.get("government_pension") or {}
    L["26"] = sum(dollars(v) for v in gov.values()) if isinstance(gov, dict) else dollars(gov)
    L["27"] = L["15"]
    L["28"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(ny.get("us_obligation_fund_dividends"))
    L["29"], pex = pension_exclusion(facts, ny, gov, c, Y, open_items)
    lim = c["ny_529_deduction"]["value"]
    L["30"] = min(dollars(ny.get("ny_529_contributions")), lim["limit_mfj"] if status == "mfj" else lim["limit"])
    L["31"] = 0
    L["32"] = sum(L[k] for k in ("25", "26", "27", "28", "29", "30", "31"))
    L["33"] = L["24"] - L["32"]
    nyagi = L["33"]

    # ---- deduction and taxable income (34-38)
    std_tab = c["standard_deduction"]["value"]
    std = std_tab["single_dependent"] if (dependent and status == "single") else std_tab[sk(status)]
    item = it196(facts, fed, ny, c, status, fagi, nyagi, Y, open_items, oos) if (fed.get("forms") or {}).get("schedule_a") or facts.get("itemized_facts") else None
    if status == "mfs" and ny.get("spouse_itemizes") is None and item is not None:
        open_items.append({"gap_id": "ny_mfs_spouse_itemizes", "question": "Married filing separately: is your spouse itemizing on their New York return? If either of you itemizes, both must."})
    must = status == "mfs" and bool(ny.get("spouse_itemizes"))
    itemized = item is not None and (must or item["lines"]["49"] > std)
    if must and item is None:
        oos.append({"item": "ny_mfs_must_itemize", "why": "Your spouse itemizes on their New York return, so you must too, and there are no itemized deductions in the facts."})
    L["34"] = item["lines"]["49"] if itemized else std
    L["34_box"] = "itemized" if itemized else "standard"
    L["35"] = max(0, L["33"] - L["34"])
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent")]
    L["36"] = len(deps) * c["dependent_exemption"]["value"]
    L["37"] = max(0, L["35"] - L["36"]); L["38"] = L["37"]

    # ---- NYS tax and credits (39-46)
    L["39"], method, wsheet = nys_tax(L["38"], nyagi, status, c, Y)
    hh = c["nys_household_credit"]["value"]
    people = len(deps) + 1 + (1 if status == "mfj" else 0)
    if dependent:
        L["40"] = 0
    elif status == "single":
        L["40"] = household(fagi, 1, hh["table1_single"], single=True)
    elif status == "mfs":
        if ny.get("spouse_federal_agi") is None:
            L["40"] = 0
            if fagi <= 32000:
                open_items.append({"gap_id": "ny_mfs_household", "question": "Married filing separately: what is your spouse's federal AGI, and how many dependents are on their return? The household credit uses both."})
        else:
            L["40"] = household(fagi + dollars(ny.get("spouse_federal_agi")), people + 1 + int(ny.get("spouse_dependents") or 0), hh["table3_mfs"])
    else:
        L["40"] = household(fagi, people, hh["table2"])
    L["41"] = 0; L["42"] = 0
    L["43"] = L["40"] + L["41"] + L["42"]
    L["44"] = max(0, L["39"] - L["43"])
    L["45"] = 0
    L["46"] = L["44"] + L["45"]

    # ---- refundable credits that Yonkers and NYC lines depend on
    e213 = escc(facts, c, status, fagi, Y)
    L["63"] = e213["lines"]["9"] if e213 else 0
    e216 = child_care(facts, fed, ny, c, status, fagi, nyagi, nyc, Y, oos, open_items)
    L["64"] = e216["lines"]["25"] if e216 else 0
    L["64_nyc"] = e216["lines"]["24"] if e216 else 0
    e215 = eic(fed, V, F, c, L, nyagi, nyc)
    L["65"] = e215["lines"]["16"] if e215 else 0
    if ny.get("noncustodial_parent_child_support"):
        oos.append({"item": "ny_noncustodial_eic", "why": "The noncustodial parent EIC (Form IT-209). Not built."})
    L["66"] = 0
    if fagi <= c["real_property_credit_screen"]["value"]["household_gross_income_limit"] and ny.get("real_property_tax_credit"):
        oos.append({"item": "ny_real_property_tax_credit", "why": "The real property tax credit for low-income homeowners and renters (Form IT-214). Not built."})
    L["67"] = 0
    e272 = tuition(ny, c, dependent, itemized, notes)
    L["68"] = e272["lines"]["credit"] if e272 else 0

    # ---- New York City (47-54) and school tax credits
    income_school = fagi - L["9"]
    if nyc:
        L["47"] = L["38"]
        L["47a"] = nyc_tax(L["47"], status, c, Y)
        hc = c["nyc_household_credit"]["value"]
        if dependent:
            L["48"] = 0
        elif status == "single":
            L["48"] = household(fagi, 1, hc["table4_single"], single=True)
        elif status == "mfs":
            L["48"] = household(fagi + dollars(ny.get("spouse_federal_agi")), people + 1 + int(ny.get("spouse_dependents") or 0), hc["table6_mfs"]) if ny.get("spouse_federal_agi") is not None else 0
        else:
            L["48"] = household(fagi, people, hc["table5"])
        L["49"] = max(0, L["47a"] - L["48"]); L["50"] = 0; L["51"] = 0
        L["52"] = L["49"] + L["50"] + L["51"]; L["53"] = 0; L["54"] = max(0, L["52"] - L["53"])
        f = c["nyc_school_tax_credit_fixed"]["value"]
        L["69"] = 0 if (dependent or income_school > f["income_limit"]) else (f["mfj_qss"] if status in ("mfj", "qss", "qw") else f["single_mfs_hoh"])
        rr = c["nyc_school_tax_credit_rate"]["value"]
        if dependent or income_school > rr["income_limit"]:
            L["69a"] = 0
        else:
            brk, base = rr["break"][SCHED[status]], rr["base"][SCHED[status]]
            L["69a"] = dollars(D(L["47"]) * D(rr["rate_low"])) if L["47"] <= brk else dollars(base + (D(L["47"]) - brk) * D(rr["rate_high"]))
        L["70"] = e215["nyc"] if e215 else 0
        e270 = elimination(V, F, c, status, fagi, len(deps), L, ny)
        L["70a"] = e270["lines"]["11"] if e270 else 0
    else:
        e270 = None
        for k in ("47", "47a", "48", "49", "50", "51", "52", "53", "54", "69", "69a", "70", "70a"):
            L[k] = 0
    # MCTMT screen (self-employment earnings over $50,000 in the MCTD)
    if str(ny.get("county") or "").strip().title() in [x.title() for x in c["mctd_counties"]["value"]] or nyc:
        if g("3") > c["mctmt_threshold"]["value"]:
            oos.append({"item": "ny_mctmt", "why": "Self-employment earnings over $50,000 in the Metropolitan Commuter Transportation District: the MCTMT (lines 54a-54e) isn't built."})
    for k in ("54a", "54b", "54c", "54d", "54e"):
        L[k] = 0
    # Yonkers resident surcharge
    if yonkers and L["46"] > 0:
        j = L["63"] + L["67"] + (e216["lines"]["14"] if e216 else 0) + L["65"] + L["66"] + L["68"] + L["69"] + L["69a"]
        L["55"] = dollars(max(0, D(L["46"]) - j) * D(c["yonkers_surcharge_rate"]["value"]))
    else:
        L["55"] = 0
    if ny.get("yonkers_nonresident_wages"):
        oos.append({"item": "ny_yonkers_nonresident", "why": "Wages earned in Yonkers by a nonresident (Form Y-203). Not built."})
    L["56"] = 0; L["57"] = 0
    L["58"] = L["54"] + L["54e"] + L["55"] + L["56"] + L["57"]

    # ---- sales or use tax, contributions (59-61)
    ut = ny.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "ny_use_tax", "question": "Did you buy anything online or out of state without paying New York sales tax? Give the use tax owed, say 'chart' to use the DTF's estimate for purchases under $1,000 each, or 0 if none. Line 59 can't be blank."})
        L["59"] = 0
    elif str(ut).lower() == "chart":
        ch = c["sales_use_tax_chart"]["value"]
        L["59"] = next((amt for top, amt in ch["rows"] if fagi <= top), None)
        if L["59"] is None:
            L["59"] = min(dollars(D(fagi) * D(ch["over_rate"])), ch["over_cap"])
    else:
        L["59"] = dollars(ut)
    if ny.get("contributions"):
        oos.append({"item": "ny_contributions", "why": "Voluntary contributions (Form IT-227). Not built."})
    L["60"] = 0
    L["61"] = L["46"] + L["58"] + L["59"] + L["60"]
    L["62"] = L["61"]

    # ---- payments (71-76)
    L["71"] = 0
    ny_wages, ny_wh, missing = SC.w2_state(facts, "NY")
    if facts.get("w2s") and missing and ny.get("withholding") is None:
        open_items.append({"gap_id": "ny_w2_state_boxes", "question": "What are boxes 15-20 on each W-2 (state, state wages, state tax, local wages, local tax, locality name)?"})
    L["72"] = dollars(ny["withholding"]) if ny.get("withholding") is not None else ny_wh + dollars(ny.get("withholding_1099"))
    nyc_wh = SC.w2_local(facts, ("NYC", "NEW YORK CITY", "NY CITY", "CITY OF NEW YORK", "NYC RES"))
    L["73"] = dollars(ny["nyc_withholding"]) if ny.get("nyc_withholding") is not None else nyc_wh + dollars(ny.get("nyc_withholding_1099"))
    yk_wh = SC.w2_local(facts, ("YONK",))
    L["74"] = dollars(ny["yonkers_withholding"]) if ny.get("yonkers_withholding") is not None else yk_wh
    if nyc and facts.get("w2s") and not nyc_wh and ny.get("nyc_withholding") is None:
        open_items.append({"gap_id": "ny_nyc_withholding", "question": "Your W-2s show no New York City tax withheld (box 19, locality NYC). Was any city tax withheld? How much?"})
    L["75"] = dollars(ny.get("estimated_payments"))
    L["76"] = sum(L[k] for k in ("63", "64", "65", "66", "67", "68", "69", "69a", "70", "70a", "71", "72", "73", "74", "75"))
    # ---- refund or amount owed (77-80)
    if L["76"] > L["62"]:
        L["77"] = L["76"] - L["62"]; L["79"] = min(dollars(ny.get("apply_to_next_year")), L["77"]); L["78"] = L["77"] - L["79"]; L["80"] = 0
    else:
        L["77"] = L["78"] = L["79"] = 0; L["80"] = L["62"] - L["76"]
    L["78a"] = 0; L["78b"] = L["78"]
    if facts.get("dependents") and any(not d.get("date_of_birth") for d in facts["dependents"]):
        open_items.append({"gap_id": "ny_dependent_dob", "question": "What is each dependent's date of birth? The Empire State child credit and item H need it."})
    if not ny.get("school_district"):
        open_items.append({"gap_id": "ny_school_district", "question": "Which public school district did you live in on December 31, 2025 (name and the DTF's code number)? IT-201 page 1 requires it."})
    if not ny.get("county"):
        open_items.append({"gap_id": "ny_county", "question": "Which New York county did you live in on December 31, 2025?"})

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "tax_method": method, "tax_worksheet": wsheet,
            "nyc_resident": nyc, "yonkers_resident": yonkers, "itemized": itemized, "standard_deduction": std,
            "it196": item if itemized else None, "it213": e213, "it215": e215, "it216": e216, "it270": e270, "it272": e272,
            "pension_exclusion": pex, "dependents": deps, "federal_itemized": bool((fed.get("forms") or {}).get("schedule_a")),
            "federal_eic_children": _eic_children(facts, fed) if e215 else [],
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"new_york_agi": L["33"], "taxable_income": L["38"], "nys_tax": L["46"], "nyc_yonkers_tax": L["58"],
                        "total_tax": L["62"], "payments": L["76"], "refund": L["78"], "amount_owed": L["80"]}}


# ---------------------------------------------------------------- pension and annuity exclusion (line 29)
def pension_exclusion(facts, ny, gov, c, Y, open_items):
    rd = SC.load_module("retirement-distributions", "retirement_distributions")
    rc = rd.load_rules(Y)
    by = {"taxpayer": 0, "spouse": 0}
    for i, f in enumerate(facts.get("forms_1099r") or []):
        r = rd.one(f, rc, Y, i)[0]
        if r.get("taxable") and not f.get("rolled_to_roth"):
            by[r.get("owner") or "taxpayer"] = by.get(r.get("owner") or "taxpayer", 0) + dollars(r["taxable"])
    lim = c["pension_exclusion"]["value"]["limit_per_person"]
    out, total = {}, 0
    for p, amt in by.items():
        if not amt:
            continue
        amt -= dollars(gov.get(p)) if isinstance(gov, dict) else 0
        dob = facts.get(f"{p}_date_of_birth")
        if not dob or amt <= 0:
            if amt > 0:
                open_items.append({"gap_id": f"ny_{p}_dob", "question": f"What is the {p}'s date of birth? The New York pension exclusion (up to $20,000) starts at 59½."})
            continue
        y, m, d = (int(x) for x in dob.split("-"))
        half = (y + 59 + (1 if m + 6 > 12 else 0), (m + 6 - 1) % 12 + 1, d)           # the date of turning 59½
        if half < (Y, 1, 1):
            ex = min(amt, lim)
        elif half <= (Y, 12, 31):
            after = (ny.get("pension_received_after_59_half") or {}).get(p)
            if after is None:
                open_items.append({"gap_id": f"ny_{p}_after_59_half", "question": f"The {p} turned 59½ in {Y}: how much of the {p}'s pension, annuity and IRA income was received after that date? Only that part can be excluded."})
                after = 0
            ex = min(dollars(after), amt, lim)
        else:
            ex = 0
        out[p] = {"qualifying": amt, "exclusion": ex}
        total += ex
    return total, out


# ---------------------------------------------------------------- IT-213 Empire State child credit
def escc(facts, c, status, fagi, Y):
    r = c["empire_state_child_credit"]["value"]
    kids = _kids(facts, Y, 17)
    if not kids:
        return None
    L = {"1": sum(1 for k in kids if k["age"] < 4)}
    L["2"] = L["1"] * r["under_4"]; L["3"] = len(kids) - L["1"]; L["4"] = L["3"] * r["age_4_to_16"]; L["5"] = L["2"] + L["4"]
    L["6"] = max(0, (fagi // 1000) * 1000)
    L["7"] = max(0, L["6"] - r["threshold"][sk(status)])
    L["8"] = dollars(D(L["7"]) * D("0.0165"))
    L["9"] = max(0, L["5"] - L["8"])
    return {"lines": L, "children": [{"name": k.get("name") or " ".join(x for x in (k.get("first_name"), k.get("last_name")) if x),
                                      "first_name": k.get("first_name"), "last_name": k.get("last_name"), "ssn": k.get("ssn"),
                                      "date_of_birth": k.get("date_of_birth"), "age": k["age"]} for k in kids]} if L["9"] else None


# ---------------------------------------------------------------- IT-215 earned income credit (NYS and NYC)
def eic(fed, V, F, c, L, nyagi, nyc):
    fe = dollars(V.get("earned_income_credit"))
    if not fe:
        return None
    r = c["eic"]["value"]
    if _investment_income(F) > r["investment_income_limit"]:
        return None
    E = {"6": L["1"], "7": 0, "8": L["6"] + L["13"], "10": fe, "11": r["rate"], "12": dollars(D(fe) * D(r["rate"]))}
    E["13"] = max(0, L["39"] - L["41"]); E["14"] = L["40"]; E["15"] = min(E["13"], E["14"]); E["16"] = max(0, E["12"] - E["15"])
    out = {"lines": E, "nyc": 0}
    if nyc:
        nr = c["nyc_eic_rate"]["value"]
        for lo, hi, l2, rate in nr["rows"]:
            if nyagi >= lo and (hi is None or nyagi < hi):
                dec = D(rate) - (round4((D(nyagi) - l2) * D(nr["step"])) if l2 is not None else 0)
                break
        out["nyc_rate"] = dec
        out["nyc"] = dollars(D(fe) * dec)
        E["27"] = out["nyc"]
    return out


# ---------------------------------------------------------------- IT-216 child and dependent care credit (NYS part)
def child_care(facts, fed, ny, c, status, fagi, nyagi, nyc, Y, oos, open_items):
    cc = facts.get("child_care") or {}
    f2441 = (fed.get("forms") or {}).get("form_2441")
    if not cc or not f2441:
        return None
    if dollars(cc.get("dependent_care_benefits")):
        oos.append({"item": "ny_it216_benefits", "why": "Dependent care benefits from an employer: New York's Form IT-216 Worksheet 1 isn't built."})
        return None
    r = c["child_care"]["value"]
    kids13 = _kids(facts, Y, 13)
    n = int(cc.get("qualifying_persons") or len(kids13))
    if not n:
        return None
    L = {"3": n, "3a": dollars(cc.get("expenses_paid"))}
    persons = sorted(kids13, key=lambda k: k["date_of_birth"], reverse=True)[:5]
    L["5"] = min(L["3a"], r["limits"][min(n, 5) - 1])
    L["6"] = dollars(f2441.get("4")); L["7"] = dollars(f2441.get("5"))
    L["8"] = max(0, min(L["5"], L["6"], L["7"]))
    L["9"] = fagi
    L["10"] = _lookup(r["line10"], fagi)
    L["11"] = L["12"] = dollars(D(L["8"]) * D(L["10"]))
    rows = load_rules(Y, r["limitation_file"])["rows"]
    L["13"] = next(d for lo, hi, d in rows if hi is None or nyagi <= hi)
    L["14"] = dollars(D(L["12"]) * D(L["13"]))
    L["24"] = 0
    young = _kids(facts, Y, 4)
    if nyc and fagi <= r["nyc_fagi_limit"] and young and L["14"]:
        under4 = ny.get("child_care_expenses_under_4")
        if under4 is None and len(young) >= n:
            under4 = L["3a"]                                  # every qualifying child is under 4
        if under4 is None:
            open_items.append({"gap_id": "ny_child_care_under_4", "question": "Of your child care expenses, how much was for children under 4? The New York City child care credit (IT-216 line 23) counts only that part."})
        else:
            w = {"1": L["14"], "2": dollars(under4), "3": L["3a"]}
            w["4"] = min(Decimal(1), round4(D(w["2"]) / w["3"])) if w["3"] else Decimal(0)
            w["5"] = dollars(D(w["1"]) * w["4"])
            w["6"] = _lookup(r["nyc_limitation"], fagi)
            w["7"] = dollars(D(w["5"]) * D(w["6"]))
            L["23"] = w["2"]; L["24"] = w["7"]; L["worksheet_2"] = w
    L["25"] = L["14"] + L["24"]
    by = ny.get("child_care_expenses_by_child") or {}
    if L["25"] and len(persons) > 1 and not by:
        open_items.append({"gap_id": "ny_child_care_by_child", "question": "Form IT-216 lists the care expenses for each child: how much of your child care cost was for each child (by first name)?"})
    elif len(persons) == 1 and not by:
        by = {persons[0].get("first_name") or persons[0].get("name"): L["3a"]}
    return {"lines": L, "persons": [{**p, "expenses": by.get(p.get("first_name") or p.get("name"))} for p in persons]} if L["25"] else None


# ---------------------------------------------------------------- IT-270 NYC income tax elimination credit
def elimination(V, F, c, status, fagi, ndeps, L, ny):
    r = c["nyc_elimination_credit"]["value"]
    if not ndeps or not L["54"] or _investment_income(F) > r["investment_income_limit"] or ny.get("ptet_credit"):
        return None
    tab = r["mfj"] if status in ("mfj", "qss", "qw") else r["other"]
    thr = tab[str(min(ndeps, max(int(k) for k in tab)))]
    E = {"1": fagi, "2": thr, "3": max(0, fagi - thr)}
    if E["3"] > r["window"]:
        return None
    E["4"] = r["window"] - E["3"]; E["5"] = round4(D(E["4"]) / r["window"]); E["6"] = L["54"]; E["7"] = L.get("64_nyc", 0); E["8"] = L["70"]
    E["9"] = E["7"] + E["8"]; E["10"] = E["6"] - E["9"]
    if E["10"] <= 0:
        return None
    E["11"] = dollars(D(E["10"]) * E["5"])
    return {"lines": E}


# ---------------------------------------------------------------- IT-272 college tuition credit
def tuition(ny, c, dependent, itemized, notes):
    rows = ny.get("college_tuition") or []
    if not rows or dependent:
        return None
    r = c["college_tuition"]["value"]
    students = [{**s, "counted": min(dollars(s.get("amount")), r["per_student_cap"])} for s in rows if s.get("undergraduate", True)]
    total = sum(s["counted"] for s in students)
    if not total:
        return None
    credit = min(total, r["small_credit_cap"]) if total < r["small_total"] else dollars(D(total) * D(r["rate"]))
    if itemized:
        notes.append("New York: you itemize, so the college tuition itemized deduction (IT-272 Part 4) might save more than the credit. Taxman takes the credit.")
    return {"lines": {"3": total, "credit": credit}, "students": students}


# ---------------------------------------------------------------- review
def review_checklist(ny, facts):
    owe = ny["lines"]["80"]
    att = ["IT-196" if ny.get("it196") else None, "IT-213" if ny.get("it213") else None, "IT-215" if ny.get("it215") else None,
           "IT-216" if ny.get("it216") else None, "IT-270" if ny.get("it270") else None, "IT-272" if ny.get("it272") else None]
    att = [a for a in att if a]
    addr = ("STATE PROCESSING CENTER, PO BOX 15555, ALBANY NY 12212-5555 with Form IT-201-V and your payment of $" + f"{owe:,}") if owe else \
        "STATE PROCESSING CENTER, PO BOX 61000, ALBANY NY 12261-0001"
    return ["Compare Form IT-201 with your federal return: line 19 is federal AGI and lines 1-18 follow your Form 1040 and Schedule 1.",
            "Fill in the school district name and code number and your county on page 1 if they're blank.",
            "Write in the SSNs and dates of birth, sign and date page 4" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + ".",
            "Don't mail your W-2s: Form IT-2 in the packet lists them (fill in each employer's EIN and address from the W-2); complete IT-1099-R if tax was withheld from a pension; include them" +
            (", with " + ", ".join(att) if att else "") + ".",
            "Mail to " + addr + ".",
            "New York returns were due April 15, 2026 (extension to October 15, 2026 with Form IT-370; tax owed was still due April 15)."]
