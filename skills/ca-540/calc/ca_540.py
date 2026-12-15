"""California resident return (Form 540) for a full-year resident, built on the federal result.

run(facts, fed, tax_year) -> {"lines": Form 540 by line, "schedule_ca": {...}, "schedule_p": {...} or None,
"ftb_3514": {...} or None, "open_items": [...], "out_of_scope": [...], "notes": [...]}

facts is the person's facts file as given (W-2s still listed, so box 15-17 can be read); the California answers are
in facts["california"]. fed is what the federal pipeline returns (Form 1040 "lines", "forms", "values", "dependents").
Every amount is whole dollars. Rules per year in rules/{year}/; the CalEITC table in rules/{year}/eitc_table.json.
"""
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
import importlib.util, json, math, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_SKILLS = os.path.join(_HERE, "..", "..")
STATUS_SCHEDULE = {"single": "single", "mfs": "single", "mfj": "mfj", "qss": "mfj", "qw": "mfj", "hoh": "hoh"}


def _load(skill, mod):
    spec = importlib.util.spec_from_file_location(mod, os.path.join(_SKILLS, skill, "calc", mod + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_rules(tax_year, name="constants.json"):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), name)
    if not os.path.exists(p):
        raise ValueError(f"No California rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def status_key(st):
    return "qss" if st in ("qss", "qw") else st


# ---------------------------------------------------------------- tax
def schedule_tax(ti, status, c):
    """Tax from the 2025 California Tax Rate Schedules, not rounded."""
    ti = D(ti)
    if ti <= 0:
        return Decimal(0)
    for b in c["rate_schedules"]["value"][STATUS_SCHEDULE[status]]:
        if b["not_over"] is None or ti <= b["not_over"]:
            return D(b["base"]) + (ti - b["over"]) * D(b["rate"])


def tax(ti, status, c):
    """Form 540 line 31: the tax table up to $100,000 (tax at the row midpoint), the rate schedule above."""
    ti = dollars(ti)
    if ti <= 0:
        return 0, "none"
    t = c["tax_table"]["value"]
    if ti <= t["up_to"]:
        lo = 1 if ti <= 50 else ((ti - 51) // 100) * 100 + 51
        hi = 50 if ti <= 50 else min(lo + 99, t["up_to"])
        return dollars(schedule_tax((lo + hi) // 2, status, c)), "tax_table"
    return dollars(schedule_tax(ti, status, c)), "tax_rate_schedule"


# ---------------------------------------------------------------- helpers
def _age_at(dob, on):
    d, o = date.fromisoformat(dob), date.fromisoformat(on)
    return o.year - d.year - ((o.month, o.day) < (d.month, d.day))


def _w2_state(facts):
    """(California wages from W-2 box 16, California tax from box 17, any W-2 without state boxes) from facts['w2s']."""
    rows = facts.get("w2s") or []
    ca = [r for r in rows if str(r.get("box15_state") or "").upper() == "CA"]
    missing = [r for r in rows if r.get("box15_state") is None and r.get("box16_state_wages") is None]
    return sum(dollars(r.get("box16_state_wages")) for r in ca), sum(dollars(r.get("box17_state_tax")) for r in ca), missing


def _walk(v, key):
    if isinstance(v, dict):
        for k, x in v.items():
            if k == key and x:
                yield x
            yield from _walk(x, key)
    elif isinstance(v, list):
        for x in v:
            yield from _walk(x, key)


def _lookup_eitc(amount, kids, table):
    if amount <= 0:
        return 0
    for lo, hi, *cr in table["rows"]:
        if lo <= amount <= hi:
            return cr[min(kids, 3)]
    return 0


def _trunc2(x):
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_DOWN)


# ---------------------------------------------------------------- Schedule CA, Part I
def schedule_ca_part_i(facts, fed, ca, c, open_items, oos, notes):
    """Lines keyed as on the form: Section A "1a"-"7a", Section B "b1"-"b10" (b8a-b8z, b9a), Section C "11"-"27"."""
    L, s1 = fed["lines"], (fed.get("forms") or {}).get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    agi = dollars(L.get("11b", L.get("11a")))
    A, B, C = {}, {}, {}
    # Section A (federal Form 1040)
    for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1z"):
        A[k] = dollars(L.get(k))
    hsa_er = sum(dollars(p.get("employer_contributions")) for p in (facts.get("hsa") or {}).values() if isinstance(p, dict))
    if not hsa_er:
        hsa_er = sum(dollars(x.get("amount")) for r in facts.get("w2s") or [] for x in r.get("box12") or [] if str(x.get("code", "")).upper() == "W")
    C["1h"] = hsa_er                                        # employer HSA contributions (W-2 box 12 code W)
    C["1z"] = C["1h"]
    A["2"] = dollars(L.get("2b"))
    B["2"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(ca.get("us_obligation_fund_dividends"))
    exempt = dollars(L.get("2a"))
    if exempt and ca.get("tax_exempt_interest_from_california") is None:
        open_items.append({"gap_id": "ca_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest (1099-INT box 8, 1099-DIV box 12), how much came from California bonds or California municipal funds? California taxes the rest.",
                           "fact": "california.tax_exempt_interest_from_california"})
    C["2"] = max(0, exempt - dollars(ca.get("tax_exempt_interest_from_california", exempt))) + dollars(ca.get("hsa_earnings"))
    A["3"] = dollars(L.get("3b"))
    A["4"], A["5"] = dollars(L.get("4b")), dollars(L.get("5b"))
    A["6"] = dollars(L.get("6b")); B["6"] = A["6"]           # California doesn't tax Social Security
    A["7a"] = dollars(L.get("7a"))
    # Section B (federal Schedule 1)
    A["b1"] = g("1"); B["b1"] = A["b1"]                      # state income tax refund
    A["b2a"] = g("2a")
    A["b3"], A["b4"], A["b5"], A["b6"] = g("3"), g("4"), g("5"), g("6")
    A["b7"] = g("7"); B["b7"] = A["b7"]                      # unemployment and Paid Family Leave
    for k in ("8a", "8b", "8c", "8d", "8e", "8f", "8g", "8h", "8i", "8j", "8k", "8l", "8m", "8n", "8o", "8p", "8q", "8r", "8s", "8t", "8u", "8v", "8z"):
        if g(k):
            A["b" + k] = g(k)
    A["b9a"] = g("9")
    B["b8b"] = min(dollars(ca.get("california_lottery_winnings")), g("8b"))   # California lottery winnings
    B["b8f"] = g("8f")                                       # HSA distributions not used for medical expenses
    C["b8d"] = abs(g("8d"))                                  # foreign earned income and housing exclusion, as a positive number
    B["b9a"] = B["b8b"] + B["b8f"]
    C["b9a"] = C["b8d"]
    if g("8a"):
        oos.append({"item": "ca_nol", "why": "A federal net operating loss deduction: California figures its own NOL on FTB 3805V. Not built."})
    for k, why in (("ira_basis_differs", "Your IRA or pension basis differs for California (FTB Pub. 1005). Not built."),
                   ("capital_basis_differs", "Some asset has a different California basis (California Schedule D (540)). Not built."),
                   ("moved_for_work", "Moving expenses (FTB 3913). Not built.")):
        if ca.get(k):
            oos.append({"item": f"ca_{k}", "why": why})
    if any(_walk(facts, "assets_2025")):
        oos.append({"item": "ca_depreciation", "why": "Assets placed in service in 2025: California allows no bonus depreciation and limits Section 179 to $25,000, so depreciation differs (FTB 3885A). Not built."})
    elif any(_walk(facts, "prior_assets")):
        notes.append("California: depreciation on business or rental assets is taken to match federal. If you took bonus depreciation or Section 179 over $25,000 on them in an earlier year, California's depreciation differs (FTB 3885A); tell Taxman.")
    sec_a = ("1z", "2", "3", "4", "5", "6", "7a")
    sec_b = ("b1", "b2a", "b3", "b4", "b5", "b6", "b7", "b9a")
    for col in (A, B, C):
        col["b10"] = sum(col.get(k, 0) for k in sec_a + sec_b)
    # Section C (federal Schedule 1 adjustments)
    for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "23", "24j", "25"):
        if g(k):
            A[k] = g(k)
    B["11"] = g("11")                                        # educator expenses: no California deduction
    B["13"] = g("13")                                        # HSA deduction: no California deduction
    B["24j"] = g("24j"); B["25"] = B["24j"]                  # foreign housing deduction
    if g("21"):
        sl = c["student_loan_interest"]["value"]
        st = status_key(facts.get("filing_status", "single"))
        paid = min(dollars(facts.get("student_loan_interest")) or g("21"), sl["max"])
        l3 = g("21") + agi
        start, rng = sl["phaseout_start"].get(st), sl["phaseout_range"].get(st)
        frac = min(Decimal(1), (D(l3 - start) / rng).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)) if start and l3 > start else Decimal(0)
        allowed = paid - dollars(D(paid) * frac)
        if g("21") < allowed:
            C["21"] = allowed - g("21")
    A["26"] = g("26") if "26" in s1 else sum(A.get(k, 0) for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "23", "25"))
    for col in (B, C):
        col["26"] = sum(col.get(k, 0) for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "23", "25"))
    for col in (A, B, C):
        col["27"] = col["b10"] - col["26"]
    if A["27"] != agi:
        notes.append(f"Schedule CA, Part I, line 27, column A is ${A['27']:,}, not your federal AGI of ${agi:,}; some federal income line isn't mapped to Schedule CA yet.")
    sub = max(0, B["27"]) + max(0, -C["27"])
    add = max(0, C["27"]) + max(0, -B["27"])
    return {"A": A, "B": {k: v for k, v in B.items() if v}, "C": {k: v for k, v in C.items() if v}, "subtractions": sub, "additions": add, "federal_agi": agi}


# ---------------------------------------------------------------- Schedule CA, Part II
def federal_schedule_a(facts, fed, tax_year, oos):
    """Federal Schedule A lines (column A): from the federal return when it itemized, else figured the same way."""
    sa = (fed.get("forms") or {}).get("schedule_a")
    if sa:
        return dict(sa)
    it = facts.get("itemized_facts")
    if not it:
        return None
    if facts.get("noncash_gifts") or any(_walk(facts, "home_office")):
        oos.append({"item": "ca_itemize_without_federal", "why": "Itemizing for California only, with noncash gifts or a home office: the federal Schedule A for California isn't built for that."})
        return None
    sam = _load("schedule-a", "schedule_a")
    L = fed["lines"]
    r = sam.run({"filing_status": facts.get("filing_status"), "adjusted_gross_income": dollars(L.get("11b", L.get("11a"))), **it}, tax_year)
    return dict(r["lines"])


def schedule_ca_part_ii(facts, fed, ca, c, status, agi, fsa, open_items, oos):
    """Adjustments to federal itemized deductions and the itemized deductions limitation. Returns the Part II lines."""
    a = lambda k: dollars(fsa.get(k))
    A, B, C = {}, {}, {}
    A["4"] = a("4")
    A["5a"], A["5b"], A["5c"], A["5d"], A["5e"] = a("5a"), a("5b"), a("5c"), a("5d"), a("5e")
    B["5a"] = A["5a"]; B["5e"] = B["5a"]; C["5e"] = A["5d"] - A["5e"]     # no deduction for state income tax or SDI; no SALT cap
    A["6"] = a("6"); B["6"] = dollars(ca.get("foreign_income_tax_in_line_6")); C["6"] = dollars(ca.get("foreign_real_property_taxes"))
    A["7"] = A["5e"] + A["6"]; B["7"] = B["5e"] + B["6"]; C["7"] = C["5e"] + C["6"]
    for k in ("8a", "8b", "8c", "8e", "9", "11", "12", "13"):
        A[k] = a(k)
    C["8a"] = C["8e"] = dollars(ca.get("mortgage_interest_over_federal_limit"))
    A["10"] = a("10"); C["10"] = C["8e"]
    t1 = facts.get("itemized_facts") or {}
    if t1.get("mortgage_average_balance") and D(t1.get("mortgage_average_balance")) > 750000 and ca.get("mortgage_interest_over_federal_limit") is None:
        open_items.append({"gap_id": "ca_mortgage_limit", "question": "California allows home mortgage interest on up to $1,000,000 of debt (plus $100,000 of home equity debt), not $750,000. How much more interest would be deductible under California's limit?",
                           "fact": "california.mortgage_interest_over_federal_limit"})
    if a("9"):
        oos.append({"item": "ca_investment_interest", "why": "Investment interest: California figures its own limit on FTB 3526. Not built."})
    A["14"] = a("14")
    if a("11") + a("12") > dollars(D(agi) * D(c["charity_cash_limit"]["value"])):
        oos.append({"item": "ca_charity_limit", "why": "Gifts to charity over 50% of AGI: California's limit (50%) differs from the federal 60%. Not built."})
    A["15"] = a("15")
    if dollars(ca.get("casualty_loss")):
        oos.append({"item": "ca_casualty", "why": "California allows personal casualty and theft losses outside federally declared disasters (Form 4684 with California amounts). Not built."})
    A["16"] = a("16"); B["16"] = dollars(ca.get("california_lottery_losses"))
    for k in ("17",):
        A[k] = A["4"] + A["7"] + A["10"] + A["14"] + A["15"] + A["16"]
        B[k] = B["7"] + B["16"]
        C[k] = C["7"] + C["10"]
    L = {"18": A["17"] - B["17"] + C["17"]}
    m = ca.get("misc_deductions") or {}
    L["19"], L["20"], L["21"] = dollars(m.get("unreimbursed_employee_expenses")), dollars(m.get("tax_preparation_fees")), dollars(m.get("other_expenses"))
    L["22"] = L["19"] + L["20"] + L["21"]
    L["24"] = max(0, dollars(D(agi) * D(c["misc_deduction_floor"]["value"])))
    L["25"] = max(0, L["22"] - L["24"])
    L["26"] = L["18"] + L["25"]
    L["27"] = dollars(ca.get("other_itemized_adjustments"))
    L["28"] = L["26"] + L["27"]
    thr = c["agi_limitation"]["value"]["threshold"][status_key(status)]
    ws = None
    if agi > thr:
        il = c["itemized_limitation"]["value"]
        l2 = a("4") + a("9") + a("15") + dollars((facts.get("itemized_facts") or {}).get("gambling_losses"))
        l3 = L["28"] - l2
        if l3 > 0:
            l4, l7 = dollars(D(l3) * D(il["max_share_of_deductions"])), agi - thr
            l8 = dollars(D(l7) * D(il["rate_of_excess_agi"]))
            ws = {"1": L["28"], "2": l2, "3": l3, "4": l4, "5": agi, "6": thr, "7": l7, "8": l8, "9": min(l4, l8)}
            ws["10"] = L["28"] - ws["9"]
    L["29"] = ws["10"] if ws else L["28"]
    return {"A": A, "B": B, "C": C, "lines": L, "limitation_worksheet": ws}


# ---------------------------------------------------------------- Schedule P (AMT)
def schedule_p(facts, ca, c, status, agi, ti, line17, line18, itemized, p2, line31, oos):
    sp = c["schedule_p"]["value"]
    sk = status_key(status)
    P = {}
    if not itemized:
        P["1"] = line18
    else:
        fa = p2["A"]
        P["2"] = min(fa["4"], dollars(D(agi) * D(sp["medical_floor"])))
        P["3"] = fa["5b"] + fa["5c"] + (fa["6"] - p2["B"]["6"])
        P["4"] = dollars(ca.get("home_equity_interest_not_for_home"))
        P["5"] = p2["lines"]["25"]
    P["6"] = -dollars(ca.get("property_tax_refund"))
    P["10"] = dollars(ca.get("iso_amt_adjustment"))
    P["14"] = sum(P.get(k, 0) for k in ("1", "2", "3", "4", "5", "6", "10"))
    P["15"] = ti if ti > 0 else line17 - line18
    P["18"] = p2["limitation_worksheet"]["9"] if itemized and p2["limitation_worksheet"] else 0
    P["19"] = P["14"] + P["15"] + P["18"]
    P["21"] = P["19"]
    if sk == "mfs" and P["21"] > sp["mfs_amti_add_start"]:
        P["21"] += min(dollars(D(P["21"] - sp["mfs_amti_add_start"]) * D(sp["phaseout_rate"])), sp["mfs_amti_add_max"])
    ex = sp["exemption"][sk] - dollars(D(max(0, P["21"] - sp["phaseout_start"][sk])) * D(sp["phaseout_rate"]))
    P["22"] = max(0, ex)
    if facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"):
        P["22"] = min(P["22"], sp["child_minimum"] + dollars(fed_earned(facts)))
    P["23"] = max(0, P["21"] - P["22"])
    P["24"] = dollars(D(P["23"]) * D(sp["rate"]))
    P["25"] = line31
    P["26"] = max(0, P["24"] - P["25"])
    return P


def fed_earned(facts):
    return dollars(facts.get("wages_w2")) + sum(dollars(r.get("box1")) for r in facts.get("w2s") or [] if not facts.get("wages_w2"))


# ---------------------------------------------------------------- FTB 3514
def ftb_3514(facts, fed, ca, c, tax_year, status, agi, ca_wages, wages_from_box16, notes, oos):
    e, tbl = c["caleitc"]["value"], load_rules(tax_year, "eitc_table.json")
    L, s1 = fed["lines"], (fed.get("forms") or {}).get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    ye = f"{tax_year}-12-31"
    why = None
    if status == "mfs":
        why = "married filing separately (the separated-spouse exception isn't built)"
    elif g("8d"):
        why = "you're filing Form 2555"
    elif agi >= e["agi_limit"]:
        why = f"your federal AGI is ${e['agi_limit']:,} or more"
    ii = dollars(L.get("2a")) + dollars(L.get("2b")) + dollars(L.get("3b")) + max(0, dollars(L.get("7a"))) + max(0, g("5"))
    if not why and ii > e["investment_income_limit"]:
        why = f"investment income (${ii:,}) is over ${e['investment_income_limit']:,}"
    dpm = _load("dependents", "dependents")
    dep = dpm.run(facts, tax_year) if facts.get("dependents") else {"people": []}
    kids_rows = [(p, r) for p, r in zip(facts.get("dependents") or [], dep["people"])
                 if r["eic_qualifying_child"] and p.get("id_type", "ssn_valid_for_work") in ("ssn_valid_for_work", "ssn_not_valid_for_work", "itin")]
    kids = min(len(kids_rows), e["max_children"])
    if not why and not kids:
        dobs = [facts.get("taxpayer_date_of_birth")] + ([facts.get("spouse_date_of_birth")] if status == "mfj" else [])
        if not any(d and _age_at(d, ye) >= e["min_age_no_child"] for d in dobs):
            why = f"no qualifying child and no one on the return is {e['min_age_no_child']} or older"
        elif facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"):
            why = "you can be claimed as a dependent"
    W3 = {"1": g("3"), "2": g("6"), "3": sum(dollars(p.get("se_earnings")) for p in facts.get("partnerships") or []), "4": g("15")}
    W3["5"] = W3["1"] + W3["2"] + W3["3"] - W3["4"]
    F = {"2": agi, "3": dollars(L.get("27a", L.get("27"))), "4": ii, "13": ca_wages, "16": ca_wages, "18": W3["5"]}
    F["19"] = F["16"] + F["18"]
    if why:
        return {"eligible": False, "why": why, "lines": F, "credit": 0, "yctc": 0, "qualifying_children": kids}
    earned = F["19"]
    credit = _lookup_eitc(earned, kids, tbl) if earned > 0 else 0
    if credit and earned != agi and agi >= e["agi_lookup_threshold"][str(kids)]:
        credit = min(credit, _lookup_eitc(agi, kids, tbl))
    F["20"] = credit
    if not wages_from_box16 and credit:
        notes.append("California EITC: wages were taken from W-2 box 1 because the W-2s don't show box 16 (California wages). Give box 15-17 from each W-2 to be sure.")
    # YCTC: a qualifying child under 6 at the end of the year, and the California EITC allowed
    y = c["yctc"]["value"]
    young = [p for p, r in kids_rows if _age_at(p["date_of_birth"], ye) < y["under_age"]]
    yctc = 0
    if young and credit:
        F["23"] = earned
        if earned <= y["phaseout_start"]:
            yctc = y["max"]
        else:
            F["25"] = earned - y["phaseout_start"]
            F["26"] = _trunc2(D(F["25"]) / 100)
            F["27"] = _trunc2(F["26"] * D(y["reduction_per_100"]))
            v = D(y["max"]) - F["27"]
            yctc = 1 if Decimal(0) < v < 1 else max(0, dollars(v))
        F["24"] = y["max"]
        F["28"] = yctc
    elif young and earned <= 0:
        oos.append({"item": "ca_yctc_zero_earnings", "why": "Young Child Tax Credit with no earned income has extra tests (net losses, wages). Not built."})
    if ca.get("foster_youth"):
        oos.append({"item": "ca_fytc", "why": "Foster Youth Tax Credit (FTB 3514 Part IX). Not built."})
    return {"eligible": bool(credit), "why": None if credit else "the credit table gives $0 for your earned income", "lines": F, "credit": credit, "yctc": yctc,
            "qualifying_children": kids, "children": [{"name": p.get("name"), "date_of_birth": p.get("date_of_birth"), "relationship": p.get("relationship"),
                                                       "months_lived_with_you": p.get("months_lived_with_you")} for p, r in kids_rows[:3]],
            "worksheet_3": W3}


# ---------------------------------------------------------------- Form 540
def run(facts, fed, tax_year=2025):
    c = load_rules(tax_year)
    ca = facts.get("california") or {}
    open_items, oos, notes = [], [], []
    status = facts.get("filing_status", "single")
    sk = status_key(status)
    if ca.get("residency", "full_year") != "full_year":
        oos.append({"item": "ca_540nr", "why": "Part-year residents and nonresidents file Form 540NR. Not built."})
    if ca.get("filing_status") and ca["filing_status"] != status:
        oos.append({"item": "ca_filing_status", "why": "A California filing status different from federal (registered domestic partners, a military spouse, a nonresident spouse). Not built."})
    if ca.get("other_state_income"):
        oos.append({"item": "ca_schedule_s", "why": "Income also taxed by another state: the other-state tax credit (Schedule S). Not built."})
    for form, key in (("form_8615", "FTB 3800 (tax for certain children with unearned income)"), ("form_8814", "FTB 3803 (parents' election to report a child's interest and dividends)")):
        if fed.get(form):
            oos.append({"item": f"ca_{form}", "why": f"{key}. Not built."})
    L540 = {}
    dependent = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))
    spouse_dep = bool(facts.get("spouse_claimed_as_dependent"))
    # Exemptions (lines 6-11)
    ex = c["exemption_credit"]["value"]
    if dependent:
        n7 = 1 if (status == "mfj" and not spouse_dep) else 0
    else:
        n7 = 2 if sk in ("mfj", "qss") else 1
    people = [("taxpayer", facts.get("taxpayer_date_of_birth"))] + ([("spouse", facts.get("spouse_date_of_birth"))] if status == "mfj" else [])
    n8 = 0 if dependent else sum(bool(facts.get(f"{p}_blind")) for p, _ in people)
    n9 = 0 if dependent else sum(bool(d) and d <= c["senior_born_on_or_before"]["value"] for _, d in people)
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent")]
    n10 = len(deps)
    L540.update({"6": dependent, "7_count": n7, "7": n7 * ex["personal"], "8_count": n8, "8": n8 * ex["blind"], "9_count": n9, "9": n9 * ex["senior"],
                 "10_count": n10, "10": n10 * ex["dependent"]})
    L540["11"] = L540["7"] + L540["8"] + L540["9"] + L540["10"]
    # Income (lines 12-17)
    ca_wages, ca_wh_w2, missing = _w2_state(facts)
    wages_from_box16 = bool(facts.get("w2s")) and not missing
    if not wages_from_box16:
        ca_wages = ca_wages + (dollars(fed["lines"].get("1a")) if not facts.get("w2s") else sum(dollars(r.get("box1")) for r in missing))
    L540["12"] = ca_wages
    p1 = schedule_ca_part_i(facts, fed, ca, c, open_items, oos, notes)
    agi = p1["federal_agi"]
    L540["13"] = agi
    L540["14"] = p1["subtractions"]
    L540["15"] = agi - L540["14"]
    L540["16"] = p1["additions"]
    L540["17"] = L540["15"] + L540["16"]
    # Deduction (line 18)
    std = c["standard_deduction"]["value"][sk]
    if dependent:
        dsd = c["dependent_standard_deduction"]["value"]
        earned = ca_wages + max(0, dollars(((fed.get("forms") or {}).get("schedule_1") or {}).get("3")))
        std = min(max(earned + dsd["earned_income_plus"], dsd["minimum"]), std)
    fsa = federal_schedule_a(facts, fed, tax_year, oos)
    p2 = schedule_ca_part_ii(facts, fed, ca, c, status, agi, fsa, open_items, oos) if fsa else None
    item = p2["lines"]["29"] if p2 else None
    if status == "mfs" and ca.get("spouse_itemizes") is None and item is not None:
        open_items.append({"gap_id": "ca_mfs_spouse_itemizes", "question": "Does your spouse itemize deductions on their California return? Married filing separately, you both itemize or both take the standard deduction.",
                           "fact": "california.spouse_itemizes"})
    must_itemize = status == "mfs" and bool(ca.get("spouse_itemizes"))
    itemized = item is not None and (must_itemize or item > std)
    L540["18"] = item if itemized else std
    if p2:
        p2["lines"]["30"] = L540["18"]
    L540["19"] = max(0, L540["17"] - L540["18"])
    # Tax (lines 31-35)
    L540["31"], method = tax(L540["19"], status, c)
    lim = c["agi_limitation"]["value"]
    thr = lim["threshold"][sk]
    if agi > thr:
        e = math.ceil((agi - thr) / lim["step"]["mfs" if sk == "mfs" else "other"]) * lim["reduction_per_step"]
        i = max(0, (L540["7"] + L540["8"] + L540["9"]) - e * (n7 + n8 + n9))
        m = max(0, L540["10"] - e * n10)
        L540["32"] = i + m
        aws = {"c": agi - thr, "e": e, "f": n7 + n8 + n9, "h": L540["7"] + L540["8"] + L540["9"], "i": i, "j": n10, "l": L540["10"], "m": m, "n": i + m}
    else:
        L540["32"], aws = L540["11"], None
    L540["33"] = max(0, L540["31"] - L540["32"])
    L540["34"] = 0
    L540["35"] = L540["33"] + L540["34"]
    # Credits (lines 40-48)
    if facts.get("child_care") and agi <= 100000 and L540["35"] > 0:
        oos.append({"item": "ca_ftb_3506", "why": "California child and dependent care expenses credit (FTB 3506, line 40): not built yet, so it's missing from this return."})
    L540["40"] = 0
    rent = ca.get("renter") or {}
    rc = c["renters_credit"]["value"]
    L540["46"] = 0
    if L540["17"] <= rc["agi_limit"][sk]:
        if not rent:
            open_items.append({"gap_id": "ca_renter", "question": "Did you rent your main home in California for at least half of the year? (It qualifies you for California's renter's credit unless the place was exempt from property tax, like a dorm, or you or your spouse took the homeowner's property tax exemption.)",
                               "fact": "california.renter"})
        elif rent.get("paid_rent_half_year") and not rent.get("property_tax_exempt") and not (dependent and rent.get("lived_with_person_claiming_you")):
            own, sp_own = bool(rent.get("homeowner_exemption")), bool(rent.get("spouse_homeowner_exemption"))
            if status == "mfj" and (own or sp_own) and not (own and sp_own) and rent.get("lived_apart_all_year"):
                L540["46"] = rc["amount"]["mfj_one_spouse_homeowner"]
            elif not own and not (status == "mfj" and sp_own and not rent.get("lived_apart_all_year")):
                L540["46"] = rc["amount"]["mfs_full"] if status == "mfs" and rent.get("claim_full_amount") else rc["amount"][sk]
    L540["47"] = L540["40"] + L540["46"]
    L540["48"] = max(0, L540["35"] - L540["47"])
    # Other taxes (lines 61-64)
    P = schedule_p(facts, ca, c, status, agi, L540["19"], L540["17"], L540["18"], itemized, p2, L540["31"], oos)
    s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    business = any(dollars(s1.get(k)) for k in ("3", "4", "5", "6")) or bool(facts.get("partnerships"))
    if business and P["26"]:
        oos.append({"item": "ca_schedule_p_business", "why": "California AMT with business or rental income: Schedule P's business exclusion (gross receipts under $1,000,000) and depreciation adjustments aren't built."})
    L540["61"] = P["26"]
    bh = c["behavioral_health_services_tax"]["value"]
    L540["62"] = dollars(D(max(0, L540["19"] - bh["threshold"])) * D(bh["rate"]))
    L540["63"] = 0
    if dollars(fed.get("schedule_2_line_8")):
        oos.append({"item": "ca_ftb_3805p", "why": "Additional tax on early retirement distributions: California charges 2.5% (FTB 3805P, line 63). Not built."})
    L540["64"] = L540["48"] + L540["61"] + L540["62"] + L540["63"]
    # Payments (lines 71-78)
    L540["71"] = dollars(ca["withholding"]) if ca.get("withholding") is not None else ca_wh_w2 + dollars(ca.get("withholding_1099"))
    if facts.get("w2s") and missing and ca.get("withholding") is None:
        open_items.append({"gap_id": "ca_w2_state_boxes", "question": "From each W-2, what are boxes 15-17 (state, state wages, state income tax withheld)?",
                           "fact": "w2s[].box15_state, w2s[].box16_state_wages, w2s[].box17_state_tax"})
    elif not facts.get("w2s") and ca.get("withholding") is None:
        open_items.append({"gap_id": "ca_withholding", "question": "How much California income tax was withheld (W-2 box 17, 1099-R box 14, and any other 1099 state withholding)? Answer 0 if none.", "fact": "california.withholding"})
    if facts.get("w2s") and ca.get("withholding") is None and ca.get("withholding_1099") is None and (facts.get("forms_1099r") or facts.get("unemployment")):
        open_items.append({"gap_id": "ca_withholding_1099", "question": "Was any California tax withheld from your 1099-R or 1099-G (box 14 / state boxes)? How much?", "fact": "california.withholding_1099"})
    L540["72"] = dollars(ca.get("estimated_payments"))
    L540["73"] = dollars(ca.get("withholding_592b_593"))
    e3514 = ftb_3514(facts, fed, ca, c, tax_year, status, agi, ca_wages, wages_from_box16, notes, oos)
    L540["75"], L540["76"], L540["77"] = e3514["credit"], e3514["yctc"], 0
    L540["78"] = sum(L540[k] for k in ("71", "72", "73", "75", "76", "77"))
    # Use tax, ISR penalty, refund or amount due (lines 91-115)
    if ca.get("use_tax") is not None:
        L540["91"] = dollars(ca["use_tax"])
    else:
        L540["91"] = 0
        ut = c["use_tax_lookup"]
        est = next((v for top, v in ut["value"] if L540["17"] < top), dollars(D(L540["17"]) * D(ut["over_rate"])))
        open_items.append({"gap_id": "ca_use_tax", "question": f"Did you buy things from out-of-state or online sellers that didn't charge California sales tax? If so, you owe use tax. For items under $1,000 each, the FTB's estimate for your income is ${est}. Line 91 can't be left blank; answer 0 if you owe none.",
                           "fact": "california.use_tax"})
    L540["91_none"] = L540["91"] == 0 and ca.get("use_tax") is not None
    cov = ca.get("full_year_health_coverage")
    L540["92_box"] = bool(cov)
    L540["92"] = 0
    if cov is None:
        open_items.append({"gap_id": "ca_health_coverage", "question": "Did you and everyone on your return have health coverage all year (employer plan, Covered California, Medi-Cal, Medicare Part A or C)? California charges a penalty otherwise.",
                           "fact": "california.full_year_health_coverage"})
    elif cov is False:
        oos.append({"item": "ca_ftb_3853", "why": "Not everyone had health coverage all year: California's individual shared responsibility penalty (FTB 3853). Not built."})
    L540["93"] = max(0, L540["78"] - L540["91"])
    L540["94"] = max(0, L540["91"] - L540["78"])
    L540["95"] = max(0, L540["93"] - L540["92"])
    L540["96"] = max(0, L540["92"] - L540["93"])
    L540["97"] = max(0, L540["95"] - L540["64"])
    L540["98"] = min(dollars(ca.get("apply_to_next_year")), L540["97"])
    L540["99"] = L540["97"] - L540["98"]
    L540["100"] = max(0, L540["64"] - L540["95"])
    L540["110"] = sum(dollars(v) for v in (ca.get("contributions") or {}).values())
    L540["112"] = L540["113"] = 0
    if L540["99"]:
        r = L540["99"] - L540["110"] - L540["112"] - L540["113"]
        L540["115"], L540["111"] = max(0, r), max(0, -r)
    else:
        L540["111"] = L540["94"] + L540["96"] + L540["100"] + L540["110"]
        L540["115"] = 0
    L540["114"] = L540["111"] + L540["112"] + L540["113"] if L540["111"] else 0
    pen = c["estimated_penalty_screen"]["value"]
    if L540["100"] >= (pen["tax_due_mfs"] if status == "mfs" else pen["tax_due"]) and D(L540["71"]) < D(L540["64"]) * D(pen["withholding_share"]):
        notes.append("California may charge an underpayment of estimated tax penalty (FTB 5805, line 113). It isn't figured; the FTB will bill you if it applies.")
    schp_required = bool(P["26"]) or (P["21"] > P["22"] and bool(P.get("4") or P.get("10")))
    return {"skill": "ca-540", "tax_year": tax_year, "rules_status": c["status"], "lines": L540, "tax_method": method,
            "agi_limitation_worksheet": aws,
            "schedule_ca": {"part_i": {"A": p1["A"], "B": p1["B"], "C": p1["C"]}, "part_ii": p2, "required": bool(p1["subtractions"] or p1["additions"] or itemized)},
            "itemized": itemized, "federal_itemized": bool((fed.get("forms") or {}).get("schedule_a")), "standard_deduction": std,
            "schedule_p": {"lines": P, "required": schp_required},
            "ftb_3514": e3514 if (e3514["eligible"] or e3514.get("qualifying_children")) else None,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"california_agi": L540["17"], "taxable_income": L540["19"], "total_tax": L540["64"], "payments": L540["78"],
                        "refund": L540["115"], "amount_owed": L540["111"]}}
