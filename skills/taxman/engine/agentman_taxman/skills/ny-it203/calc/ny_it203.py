"""New York Form IT-203 (nonresident and part-year resident), tax year 2025.

run(facts, fed, tax_year) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Lines 1-31 have two columns: L["n"] is the Federal amount column and L["n_ny"] the New York State amount column.
The base tax (lines 32-44) is figured as if the person were a full-year resident, with Form IT-201's tables and credits
(skills/ny-it201); line 45 is the New York share of income, and line 46 the base tax times that share.
New York State amount column, by line (IT-203-I, lines 1-31):
  - wages: IT-203-B Schedule A for each job worked partly in New York (days worked in New York over days worked);
  - interest, dividends, gains, pensions, IRA distributions, Social Security: not New York income for a nonresident
    unless from a business or New York property; the person gives those amounts in new_york.ny_source_income;
  - part-year residents add everything received while a resident (new_york.resident_period_income).
Nothing is a typed amount: thresholds and tables come from rules/2025 here and in skills/ny-it201.
"""
import importlib.util, os
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars, round4 = SC.D, SC.dollars, SC.round4
NY = SC.load_module("ny-it201", "ny_it201")
SKILL = "ny-it203"
INCOME = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "13", "14", "15", "16")
LINE_NAMES = {"1": "wages", "2": "taxable interest", "3": "ordinary dividends", "4": "state and local income tax refunds",
              "5": "alimony received", "6": "business income", "7": "capital gain", "8": "other gains", "9": "IRA distributions",
              "10": "pensions and annuities", "11": "rents, royalties, partnerships, S corporations, trusts", "13": "farm income",
              "14": "unemployment compensation", "15": "Social Security", "16": "other income", "18": "adjustments to income",
              "20": "other states' bond interest", "27": "U.S. government interest"}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="New York (IT-203)")


def _num(d, k):
    v = (d or {}).get(k)
    return dollars(v) if v is not None else None


# ---------------------------------------------------------------- IT-203-B Schedule A
def schedule_a(job, cr):
    """One job's Schedule A: days worked in New York over days worked. Days worked at home for an employer based in New
    York count as New York days (line 1j added back), as the form does."""
    nw = job.get("nonworking_days") or {}
    L = {"a": int(job.get("total_days") or 365)}
    for k, src in (("b", "weekends"), ("c", "holidays"), ("d", "sick"), ("e", "vacation"), ("f", "other")):
        L[k] = int(nw.get(src) or 0)
    L["g"] = L["b"] + L["c"] + L["d"] + L["e"] + L["f"]
    L["h"] = L["a"] - L["g"]
    L["i"] = int(job.get("days_worked_outside_ny") or 0)
    L["j"] = int(job.get("days_worked_at_home") or 0)
    L["k"] = L["i"] - L["j"]
    L["l"] = L["h"] - L["k"]
    L["m"] = L["h"]
    L["n"] = round(D(L["l"]) / D(L["m"]), cr["wage_allocation_places"]["value"]) if L["m"] > 0 else Decimal(0)
    L["o"] = dollars(job.get("wages"))
    L["p"] = dollars(D(L["o"]) * L["n"])
    return L


def _ny_w2s(facts):
    return [w for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "NY"]


def ny_wages(facts, ny, cr, open_items, oos):
    """Line 1, New York State amount column (nonresident period): the Schedule A allocations, or the full wages of each
    New York W-2 when the person says all their work for that job was done in New York."""
    jobs = ny.get("wage_allocation")
    if jobs:
        sched = []
        for j in jobs:
            if j.get("home_office_is_bona_fide_employer_office"):
                oos.append({"item": "ny_bona_fide_home_office", "why": "Days worked at home counted as outside New York because the home is a bona fide employer office (TSB-M-06(5)I). Not built: Schedule A counts home days as New York days."})
            if j.get("all_days_in_ny"):
                s = {"o": dollars(j.get("wages")), "n": Decimal(1)}
                s["p"] = s["o"]
            else:
                s = schedule_a(j, cr)
            sched.append({"job": j.get("employer"), "person": j.get("person", "taxpayer"), "lines": s, "all_days_in_ny": bool(j.get("all_days_in_ny"))})
        return sum(s["lines"]["p"] for s in sched), sched
    w2 = _ny_w2s(facts)
    if ny.get("residency") == "part_year" and (ny.get("resident_period_income") or {}).get("1") is not None and ny.get("all_work_in_ny") is None:
        return 0, []                     # a part-year resident's New York wages are in the resident period unless they say otherwise
    if w2 and ny.get("all_work_in_ny") is None:
        open_items.append({"gap_id": "ny_wage_allocation", "question": "Did you do all your work for your New York employer in New York State? If not, for each job: the wages, the days you didn't work (weekends, holidays, sick days, vacation, other), the days you worked outside New York, and how many of those were at home. Form IT-203-B Schedule A allocates the wages by days."})
        return 0, []
    if ny.get("all_work_in_ny"):
        return sum(dollars(w.get("box1")) for w in w2), [{"job": w.get("employer"), "person": w.get("person", "taxpayer"), "all_days_in_ny": True,
                                                          "lines": {"o": dollars(w.get("box1")), "n": Decimal(1), "p": dollars(w.get("box1"))}} for w in w2]
    return 0, []


# ---------------------------------------------------------------- the return
def run(facts, fed, tax_year=2025):
    Y = tax_year
    c = NY.load_rules(Y); cr = load_rules(Y)
    ny = facts.get("new_york") or {}
    status = facts.get("filing_status", "single")
    open_items, oos, notes = [], [], []
    F = fed["lines"]; s1 = (fed.get("forms") or {}).get("schedule_1") or {}; V = fed.get("values") or {}
    g = lambda k: dollars(s1.get(k))
    dependent = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))
    residency = ny.get("residency", "nonresident")
    part_year = residency == "part_year"
    src = ny.get("ny_source_income") or {}
    res = ny.get("resident_period_income") or {}

    # ---- residency screens
    if ny.get("living_quarters_in_ny") and ny.get("days_in_ny") is not None and int(ny["days_in_ny"]) >= cr["statutory_resident_days"]["value"] and not part_year:
        oos.append({"item": "ny_statutory_resident", "why": f"Living quarters in New York and {ny['days_in_ny']} days there: you're likely a New York resident for tax (IT-203-I, Definitions) and file Form IT-201, with Form IT-112-R for tax paid to your home state. Not built for that case."})
    if ny.get("living_quarters_in_ny") and ny.get("days_in_ny") is None and not part_year:
        open_items.append({"gap_id": "ny_days_in_ny", "question": "You had living quarters in New York: how many days (any part of a day counts) were you in New York State in 2025? 184 or more can make you a resident for tax."})
    if ny.get("living_quarters_in_ny") is None:
        open_items.append({"gap_id": "ny_living_quarters", "question": "Did you or your spouse keep living quarters (a house, apartment, or room) in New York State at any time in 2025?"})
    if ny.get("filing_status") and ny["filing_status"] != status:
        oos.append({"item": "ny_filing_status", "why": "A New York filing status different from federal (one spouse a resident, the other not: IT-203-I, Filing status). Not built."})
    if part_year:
        if not ny.get("move_date"):
            open_items.append({"gap_id": "ny_move_date", "question": "What date did you move into or out of New York State in 2025?"})
        if ny.get("nyc_months") or ny.get("yonkers_months"):
            oos.append({"item": "ny_part_year_city", "why": "Part-year New York City or Yonkers residents add the city tax (Form IT-360.1) or the Yonkers surcharge (lines 51-54, 60). Not built."})
        if not res:
            open_items.append({"gap_id": "ny_resident_period_income", "question": "For the part of 2025 you lived in New York: how much of each kind of income did you receive (wages, interest, dividends, capital gains, pensions, IRA distributions, Social Security, unemployment, other), and your adjustments to income for that period? Give the amounts by line (IT-203-I, Part-year resident income allocation worksheet, Column D)."})
    if ny.get("yonkers_work") or ny.get("yonkers_nonresident_wages"):
        oos.append({"item": "ny_yonkers_nonresident", "why": "Wages earned in Yonkers by a nonresident: the Yonkers nonresident earnings tax (Form Y-203, line 53). Not built."})
    if dollars(src.get("6")) and g("3") > c["mctmt_threshold"]["value"]:
        oos.append({"item": "ny_mctmt", "why": "Self-employment earnings in New York over $50,000: the MCTMT (lines 52b-52f) may apply if the business is in the Metropolitan Commuter Transportation District. Not built."})
    if any(k in src for k in ("6", "11", "13")) and ny.get("business_allocation"):
        oos.append({"item": "ny_it203a", "why": "A business carried on both in and out of New York State (Form IT-203-A business allocation). Not built: give the New York share in ny_source_income."})
    if ny.get("multi_year_income"):
        oos.append({"item": "ny_it203f", "why": "Termination pay, covenants not to compete, stock options or restricted stock earned partly in New York (Form IT-203-F). Not built."})
    if ny.get("other_additions") or ny.get("other_subtractions") or dollars(ny.get("ny_529_contributions")):
        oos.append({"item": "ny_it225", "why": "Other New York additions or subtractions, including the 529 deduction (Form IT-225, lines 22 and 29). Not built."})
    if ny.get("other_credits") or ny.get("other_taxes"):
        oos.append({"item": "ny_it203att", "why": "Other New York credits or taxes (Form IT-203-ATT, lines 47 and 49). Not built."})

    L = {}
    # ---- Federal amount column (lines 1-19): the federal return, as on IT-201
    L["1"] = dollars(F.get("1z")); L["2"] = dollars(F.get("2b")); L["3"] = dollars(F.get("3b")); L["4"] = g("1"); L["5"] = g("2a")
    L["6"] = g("3"); L["7"] = dollars(F.get("7a", F.get("7"))); L["8"] = g("4"); L["9"] = dollars(F.get("4b")); L["10"] = dollars(F.get("5b"))
    L["11"] = g("5"); L["12"] = dollars(ny.get("rental_real_estate_in_line_11", 0)); L["13"] = g("6"); L["14"] = g("7"); L["15"] = dollars(F.get("6b"))
    total = dollars(F.get("9"))
    L["16"] = total - sum(L[k] for k in INCOME if k != "16")
    L["17"] = total
    L["18"] = dollars(F.get("10"))
    L["19"] = dollars(F.get("11b", F.get("11a")))
    fagi = L["19"]

    # ---- New York State amount column (lines 1-19)
    wages_ny, sched = ny_wages(facts, ny, cr, open_items, oos)
    if src.get("1") is not None:
        wages_ny = dollars(src["1"]); sched = sched or []
    for k in INCOME:
        L[k + "_ny"] = (wages_ny if k == "1" else dollars(src.get(k))) + dollars(res.get(k))
    if L["1_ny"] > L["1"]:
        notes.append("Line 1: New York wages are more than federal wages; check the allocation (IT-203-I says the New York amount can't exceed the federal amount).")
        L["1_ny"] = L["1"]
    L["17_ny"] = sum(L[k + "_ny"] for k in INCOME)
    L["18_ny"], adj = adjustments_ny(L, s1, src, res, part_year, open_items, notes)
    L["19_ny"] = L["17_ny"] - L["18_ny"]

    # ---- additions (20-23)
    exempt = dollars(F.get("2a"))
    if exempt and ny.get("tax_exempt_interest_from_new_york") is None:
        open_items.append({"gap_id": "ny_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from New York State or New York municipal bonds (or New York municipal funds)? The rest is a New York addition (line 20)."})
    L["20"] = max(0, exempt - dollars(ny.get("tax_exempt_interest_from_new_york", exempt)))
    L["20_ny"] = dollars(src.get("20")) + dollars(res.get("20"))
    if part_year and L["20"] and res.get("20") is None:
        open_items.append({"gap_id": "ny_resident_period_exempt_interest", "question": "How much of your out-of-state bond interest (line 20) did you receive while a New York resident?"})
    L["21"] = L["21_ny"] = dollars(ny.get("public_employee_414h"))
    L["22"] = L["22_ny"] = 0
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "ny_depreciation", "why": "Assets placed in service in 2025: New York doesn't follow federal bonus depreciation (Form IT-398, IT-225). Not built."})
    for col in ("", "_ny"):
        L["23" + col] = L["19" + col] + L["20" + col] + L["21" + col] + L["22" + col]

    # ---- subtractions (24-30). New York column: only what's in the New York column (IT-203-I, lines 24-29).
    L["24"] = L["4"]; L["24_ny"] = L["4_ny"]
    gov = ny.get("government_pension") or {}
    L["25"] = sum(dollars(v) for v in gov.values()) if isinstance(gov, dict) else dollars(gov)
    L["25_ny"] = min(L["25"], L["9_ny"] + L["10_ny"])
    L["26"] = L["15"]; L["26_ny"] = L["15_ny"]
    L["27"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(ny.get("us_obligation_fund_dividends"))
    if res.get("27") is not None or src.get("27") is not None:
        L["27_ny"] = dollars(res.get("27")) + dollars(src.get("27"))
    else:
        L["27_ny"] = min(L["27"], dollars(D(L["27"]) * D(L["2_ny"] + L["3_ny"]) / D(L["2"] + L["3"]))) if (L["2"] + L["3"]) > 0 else 0
        if L["27_ny"]:
            notes.append("Line 27, New York column: U.S. government interest in the New York column taken in proportion to your New York interest and dividends; give the amount if you know it.")
    L["28"], pex = NY.pension_exclusion(facts, ny, gov, c, Y, open_items)
    L["28_ny"] = min(L["28"], max(0, L["9_ny"] + L["10_ny"] - L["25_ny"]))
    L["29"] = L["29_ny"] = 0
    for col in ("", "_ny"):
        L["30" + col] = sum(L[k + col] for k in ("24", "25", "26", "27", "28", "29"))
        L["31" + col] = L["23" + col] - L["30" + col]
    nyagi = L["31"]

    # ---- base tax as a full-year resident (32-44), with IT-201's tables
    L["32"] = nyagi
    std_tab = c["standard_deduction"]["value"]
    std = std_tab["single_dependent"] if (dependent and status == "single") else std_tab[NY.sk(status)]
    item = NY.it196(facts, fed, ny, c, status, fagi, nyagi, Y, open_items, oos) if (fed.get("forms") or {}).get("schedule_a") or facts.get("itemized_facts") else None
    must = status == "mfs" and bool(ny.get("spouse_itemizes"))
    itemized = item is not None and (must or item["lines"]["49"] > std)
    L["33"] = item["lines"]["49"] if itemized else std
    L["33_box"] = "itemized" if itemized else "standard"
    L["34"] = max(0, L["32"] - L["33"])
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent")]
    L["35"] = len(deps) * c["dependent_exemption"]["value"]
    L["36"] = max(0, L["34"] - L["35"]); L["37"] = L["36"]
    skip = L["31"] <= 0 or L["31_ny"] <= 0                       # IT-203-I line 31: skip 32-44 and enter 0 on line 45
    L["38"], method, wsheet = (0, "none", None) if skip else NY.nys_tax(L["37"], nyagi, status, c, Y)
    hh = c["nys_household_credit"]["value"]
    people = len(deps) + 1 + (1 if status == "mfj" else 0)
    if dependent or skip:
        L["39"] = 0
    elif status == "single":
        L["39"] = NY.household(fagi, 1, hh["table1_single"], single=True)
    elif status == "mfs":
        if ny.get("spouse_federal_agi") is None:
            L["39"] = 0
            if fagi <= 32000:
                open_items.append({"gap_id": "ny_mfs_household", "question": "Married filing separately: what is your spouse's federal AGI, and how many dependents are on their return? The household credit uses both."})
        else:
            L["39"] = NY.household(fagi + dollars(ny.get("spouse_federal_agi")), people + 1 + int(ny.get("spouse_dependents") or 0), hh["table3_mfs"])
    else:
        L["39"] = NY.household(fagi, people, hh["table2"])
    L["40"] = max(0, L["38"] - L["39"])
    e216 = None if skip else NY.child_care(facts, fed, ny, c, status, fagi, nyagi, False, Y, oos, open_items)
    L["41"] = e216["lines"]["14"] if e216 else 0
    L["42"] = max(0, L["40"] - L["41"])
    e215 = None
    if not skip:
        shim = {"1": L["1"], "6": L["6"], "13": L["13"], "39": L["38"], "40": L["39"], "41": 0}
        e215 = NY.eic(fed, V, F, c, shim, nyagi, False)
    L["43"] = e215["lines"]["16"] if e215 else 0
    L["44"] = max(0, L["42"] - L["43"])

    # ---- allocation (45-50)
    L["45_ny"], L["45_fed"] = L["31_ny"], L["31"]
    L["45"] = Decimal(0) if skip else round(D(L["31_ny"]) / D(L["31"]), cr["income_percentage_places"]["value"])
    L["46"] = dollars(D(L["44"]) * L["45"])
    L["47"] = 0; L["48"] = max(0, L["46"] - L["47"]); L["49"] = 0; L["50"] = L["48"] + L["49"]
    for k in ("51", "52", "52a", "52b", "52c", "52d", "52e", "52f", "53", "54"):
        L[k] = 0
    L["55"] = 0

    # ---- sales or use tax (56) and contributions (57)
    ut = ny.get("use_tax")
    if ut is None and part_year:
        open_items.append({"gap_id": "ny_use_tax", "question": "While you lived in New York, did you buy anything online or out of state without paying New York sales tax? Give the use tax owed, 'chart' for the DTF's estimate, or 0. Line 56 can't be blank."})
        L["56"] = 0
    elif ut is None:
        L["56"] = 0
        notes.append("Line 56 (sales or use tax) is 0: a nonresident owes New York use tax only on taxable purchases delivered into New York without tax. Tell me if you had any.")
    elif str(ut).lower() == "chart":
        ch = c["sales_use_tax_chart"]["value"]
        L["56"] = next((amt for top, amt in ch["rows"] if fagi <= top), None)
        if L["56"] is None:
            L["56"] = min(dollars(D(fagi) * D(ch["over_rate"])), ch["over_cap"])
    else:
        L["56"] = dollars(ut)
    if ny.get("contributions"):
        oos.append({"item": "ny_contributions", "why": "Voluntary contributions (Form IT-227). Not built."})
    L["57"] = 0
    L["58"] = L["50"] + L["55"] + L["56"] + L["57"]
    L["59"] = L["58"]

    # ---- payments and refundable credits (60-66)
    L["60"] = L["60a"] = L["60b"] = 0
    rp = None
    if part_year and not skip and (e215 or e216):
        rp = part_year_refundable(L, res, e215, e216, cr, open_items)
    L["61"] = (rp or {}).get("total", 0)
    ny_wh = sum(dollars(w.get("box17_state_tax")) for w in _ny_w2s(facts))
    if facts.get("w2s") and any(not w.get("box15_state") for w in facts["w2s"]) and ny.get("withholding") is None:
        open_items.append({"gap_id": "ny_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["62"] = dollars(ny["withholding"]) if ny.get("withholding") is not None else ny_wh + dollars(ny.get("withholding_1099"))
    L["63"] = dollars(ny.get("nyc_withholding")); L["64"] = dollars(ny.get("yonkers_withholding"))
    if L["63"]:
        notes.append("New York City tax was withheld, but a nonresident of the city owes none: line 63 claims it back.")
    L["65"] = dollars(ny.get("estimated_payments"))
    L["66"] = sum(L[k] for k in ("60", "60a", "60b", "61", "62", "63", "64", "65"))
    if L["66"] > L["59"]:
        L["67"] = L["66"] - L["59"]; L["69"] = min(dollars(ny.get("apply_to_next_year")), L["67"]); L["68"] = L["67"] - L["69"]; L["70"] = 0
    else:
        L["67"] = L["68"] = L["69"] = 0; L["70"] = L["59"] - L["66"]
    L["68a"] = 0; L["68b"] = L["68"]
    if facts.get("dependents") and any(not d.get("date_of_birth") for d in facts["dependents"]):
        open_items.append({"gap_id": "ny_dependent_dob", "question": "What is each dependent's date of birth? Item I needs it."})

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "residency": residency, "lines": L, "tax_method": method, "tax_worksheet": wsheet,
            "itemized": itemized, "standard_deduction": std, "federal_itemized": bool((fed.get("forms") or {}).get("schedule_a")),
            "it196": item if itemized else None, "it215": e215, "it216": e216, "part_year_refundable": rp, "schedule_a": sched,
            "adjustments_ny": adj, "pension_exclusion": pex, "dependents": deps,
            "federal_eic_children": NY._eic_children(facts, fed) if e215 else [],
            "ny_tax_for_other_states": {"income": max(0, L["17_ny"] - L["14_ny"] - L["15_ny"]), "tax": L["50"] + L["53"]},
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"federal_agi": L["19"], "new_york_source_income": L["31_ny"], "income_percentage": str(L["45"]),
                        "base_tax": L["44"], "nys_tax": L["50"], "total_tax": L["59"], "payments": L["66"], "refund": L["68"], "amount_owed": L["70"]}}


def adjustments_ny(L, s1, src, res, part_year, open_items, notes):
    """Line 18, New York State amount column. Given amounts win; otherwise the federal adjustments tied to income in the
    New York column are allocated as IT-203-I line 18 directs: wage-related ones (IRA, HSA, educator expenses) by the
    wage share, self-employment ones by the business share, the early withdrawal penalty by the interest share, alimony
    by the line 17 share. Student loan interest isn't tied to New York income: none for the nonresident period."""
    given = None
    if src.get("18") is not None or res.get("18") is not None:
        given = dollars(src.get("18")) + dollars(res.get("18"))
    if given is not None:
        return given, {"given": given}
    share = lambda num, den: (D(num) / D(den)) if den > 0 else D(0)
    w, b, i, t = share(L["1_ny"] - dollars(res.get("1")), L["1"]), share(L["6_ny"] - dollars(res.get("6")), L["6"]), \
        share(L["2_ny"] - dollars(res.get("2")), L["2"]), share(L["17_ny"], L["17"])
    s = lambda k: dollars(s1.get(k))
    parts = {"ira": dollars(D(s("20")) * w), "hsa": dollars(D(s("13")) * w), "educator": dollars(D(s("11")) * w),
             "self_employment": dollars(D(s("15") + s("16") + s("17")) * b), "early_withdrawal": dollars(D(s("18")) * i),
             "alimony": dollars(D(s("19a")) * max(t, D(0)))}
    other = max(0, L["18"] - sum(s(k) for k in ("20", "13", "11", "15", "16", "17", "18", "19a")))
    if s("21"):
        notes.append("Student loan interest isn't connected with New York income, so it isn't in the New York column for the nonresident period (IT-203-I, line 18).")
    if other:
        notes.append(f"${other:,} of other federal adjustments left out of the New York column; give new_york.ny_source_income['18'] if any belong there.")
    if part_year and L["18"] and res.get("18") is None:
        open_items.append({"gap_id": "ny_resident_period_adjustments", "question": "Which of your federal adjustments to income (IRA, HSA, student loan interest, self-employment items) were paid or deductible while you were a New York resident, and how much?"})
    return min(L["18"], sum(parts.values())), parts


def part_year_refundable(L, res, e215, e216, cr, open_items):
    """Part-year residents: the part of the New York EIC (IT-215 lines 18-26) and child care credit (IT-216 lines 15-22)
    above the tax, in proportion to resident-period federal AGI. Goes to IT-203-ATT lines 9 and 10, then line 61."""
    if not res:
        return None
    col_d = sum(dollars(res.get(k)) for k in INCOME) - dollars(res.get("18"))
    fagi = L["19"]
    ratio = Decimal(1) if (fagi <= 0 < col_d) else (min(D(cr["part_year_ratio_cap"]["value"]), round4(D(col_d) / D(fagi))) if fagi > 0 else Decimal(0))
    out = {"resident_period_agi": col_d, "ratio": ratio, "total": 0}
    if e216:
        E = e216["lines"]
        E["15"] = L["40"]; E["16"] = max(0, E["14"] - E["15"]); E["17"] = 0; E["18"] = E["16"] - E["17"]
        E["19"] = col_d; E["20"] = fagi; E["21"] = ratio; E["22"] = dollars(D(E["18"]) * ratio)
        out["child_care"] = E["22"]; out["total"] += E["22"]
    if e215:
        E = e215["lines"]
        E["18"] = E["16"]; E["19"] = L["42"]; E["20"] = max(0, E["18"] - E["19"]); E["21"] = 0; E["22"] = E["20"] - E["21"]
        E["23"] = col_d; E["24"] = fagi; E["25"] = ratio; E["26"] = dollars(D(E["22"]) * ratio)
        out["eic"] = E["26"]; out["total"] += E["26"]
    return out


def review_checklist(r, facts):
    L = r["lines"]; cr = load_rules(r["tax_year"])["mailing"]["value"]
    owe = L["70"]
    forms = ["Form IT-203-B"] + [x for x, k in (("Form IT-196", "it196"), ("Form IT-215", "it215"), ("Form IT-216", "it216")) if r.get(k)]
    return ["Sign and date page 4 (both spouses on a joint return).",
            "Enclose the W-2s (or Form IT-2) and " + ", ".join(forms) + ".",
            f"Income percentage {L['45']}: New York taxes that share of the tax figured on all your income.",
            "Mail to " + (f"{cr['payment']} with Form IT-201-V and your payment of ${owe:,}" if owe else cr["no_payment"]) + "."]
