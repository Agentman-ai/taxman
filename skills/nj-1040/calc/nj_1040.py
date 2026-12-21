"""New Jersey resident return (Form NJ-1040) for a full-year New Jersey resident, built from the federal return's pieces.

run(facts, fed, tax_year) -> {"lines": NJ-1040 by line, "exemptions": {...}, "coj": {...} or None, "property_tax": {...},
"open_items": [...], "out_of_scope": [...], "notes": [...], "summary": {...}}

New Jersey doesn't start from federal AGI: its gross income is built category by category (wages from W-2 box 16,
interest, dividends, business, gains, pensions, rents...), a net loss in one category can't offset another, and
Social Security and unemployment aren't taxed. facts is the person's facts file as given (W-2s still listed);
the New Jersey answers are in facts["new_jersey"]. Every amount is whole dollars. Rules per year in rules/{year}/.
"""
from decimal import Decimal, ROUND_HALF_UP
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "nj-1040"
DOP_ROWS = 6                      # transaction rows printed on Schedule NJ-DOP line 1
CHILD = {"son", "daughter", "child", "stepchild", "stepson", "stepdaughter", "foster child", "adopted child", "brother", "sister",
         "half brother", "half sister", "stepbrother", "stepsister", "sibling", "grandchild", "grandson", "granddaughter", "niece", "nephew"}
TABLE = {"single": "single", "mfs": "single", "mfj": "mfj", "hoh": "mfj", "qss": "mfj", "qw": "mfj"}


def load_rules(tax_year, name="constants.json"):
    return SC.load_rules(SKILL, tax_year, name, label="New Jersey")


def sk(status):
    return "qss" if status in ("qss", "qw") else status


# ---------------------------------------------------------------- tax
def bracket_tax(x, brackets):
    """The brackets applied in turn (not rounded)."""
    x, t = D(x), Decimal(0)
    for i, (lo, rate) in enumerate(brackets):
        hi = brackets[i + 1][0] if i + 1 < len(brackets) else None
        if x > lo:
            t += D(rate) * ((min(x, D(hi)) if hi is not None else x) - lo)
    return t


def tax(ti, status, c):
    """Line 43: the tax table under $100,000 (tax at the $50 row's midpoint), the rate schedules from $100,000."""
    if ti <= 0:
        return 0, "none"
    b = c["brackets"]["value"][TABLE[status]]
    t = c["tax_table"]["value"]
    if ti < t["under"]:
        lo = (ti // t["width"]) * t["width"]
        return dollars(bracket_tax(Decimal(lo) + Decimal(t["width"]) / 2, b)), "tax_table"
    return dollars(bracket_tax(ti, b)), "tax_rate_schedule"


def _lookup(rows, x, default=None):
    for top, val in rows:
        if top is None or x <= top:
            return val
    return default


# ---------------------------------------------------------------- income (lines 15-29)
def schedule_dop(fed, oos, notes):
    """Schedule NJ-DOP: this year's dispositions only. New Jersey allows no carryback or carryover of losses, so federal
    Schedule D lines 6 and 14 are left out, and the category nets before the federal $3,000 loss limit. Line 1 lists the
    transactions, line 2 the capital gain distributions, line 3 the other gains (Schedule D lines 4, 5, 11 and 12, and the
    ordinary gain or loss on Schedule 1 line 4). None when there is nothing to report."""
    FM = fed.get("forms") or {}
    other = dollars((FM.get("schedule_1") or {}).get("4"))
    d = FM.get("schedule_d") or {}
    v = d.get("values") or {}
    rows = []
    if d.get("required"):
        for r in list(d.get("totals_only_sales") or []) + list(d.get("form_8949") or []):
            rows.append({"description": r["description"], "date_acquired": r.get("date_acquired"), "date_sold": r.get("date_sold"),
                         "proceeds": dollars(r["proceeds"]), "basis": dollars(r["proceeds"]) - dollars(r["gain"]), "gain": dollars(r["gain"])})
        dist = dollars(v.get("l13"))
        k1 = dollars(v.get("l5")) + dollars(v.get("l12"))
        other += dollars(v.get("l4")) + dollars(v.get("l11")) + k1
        if k1:
            oos.append({"item": "nj_k1_gains", "why": "Capital gains from a Schedule K-1: New Jersey reports a partnership's or S corporation's gains on Schedule NJ-BUS-1 and an estate's or trust's on line 26. They are left on line 19 here. Not built."})
        if v.get("l6") or v.get("l14"):
            notes.append(f"New Jersey: your federal capital loss carryover (${-(dollars(v.get('l6')) + dollars(v.get('l14'))):,}) isn't allowed, so line 19 is this year's net gain without it.")
        net = sum(dollars(v.get(k)) for k in ("l1a", "l1b", "l2", "l3", "l8a", "l8b", "l9", "l10")) + dist + other
        if net < 0:
            notes.append("New Jersey: this year's net capital loss can't be used against other income or carried to 2026.")
    else:
        dist = dollars(v.get("capital_gain_distributions")) if d else dollars(fed["lines"].get("7a", fed["lines"].get("7")))
        net = dist + other
    if not (rows or dist or other):
        return None
    return {"rows": rows, "2": dist, "3": other, "4": max(0, net)}


def current_year_rents(fed, schedule_e_total, notes):
    """Line 23: this year's net rents. New Jersey has no passive loss limit and no carryforward, so the prior-year
    unallowed losses in the federal figure come out and each property counts at Schedule E line 21."""
    e = (fed.get("forms") or {}).get("schedule_e") or {}
    props = [p for p in e.get("part_i") or [] if "21" in p and not p.get("excluded")]
    if not props:
        return schedule_e_total
    prior = sum(dollars((p.get("activity") or {}).get("prior_unallowed")) for p in props)
    if prior:
        notes.append(f"New Jersey: prior years' passive rental losses (${prior:,} carried into 2025 on the federal return) aren't allowed, so line 23 is this year's net rent without them.")
    return schedule_e_total - dollars((e.get("lines") or {}).get("26")) + sum(dollars(p["21"]) for p in props)


def income(facts, fed, nj, c, Y, open_items, oos, notes):
    L = {}
    F = fed["lines"]; s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    # line 15: W-2 box 16 for NJ; a W-2 without a New Jersey row is taken at box 1 unless the person gives the NJ wages
    wages, notnj = 0, []
    for w in facts.get("w2s") or []:
        if str(w.get("box15_state") or "").upper() == "NJ" and w.get("box16_state_wages") is not None:
            wages += dollars(w["box16_state_wages"])
        else:
            wages += dollars(w.get("box1")); notnj.append(w.get("employer") or "a W-2")
    if not facts.get("w2s"):
        wages = dollars(F.get("1z"))
    if notnj and nj.get("wages") is None:
        notes.append("New Jersey: W-2s from " + ", ".join(notnj) + " have no New Jersey wages in box 16, so box 1 is used. New Jersey taxes 403(b), 457 and some other deferrals that box 1 leaves out; if your New Jersey wages differ, give them.")
    L["15"] = dollars(nj["wages"]) if nj.get("wages") is not None else wages
    # line 16a/16b: interest; Treasury and other federal obligations exempt, other states' bonds taxable
    exempt = dollars(F.get("2a"))
    if exempt and nj.get("tax_exempt_interest_from_new_jersey") is None:
        open_items.append({"gap_id": "nj_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from New Jersey bonds or New Jersey municipal funds? New Jersey taxes the rest."})
    nj_exempt = min(exempt, dollars(nj.get("tax_exempt_interest_from_new_jersey", exempt)))
    treasury = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or [])
    L["16a"] = max(0, dollars(F.get("2b")) - treasury + (exempt - nj_exempt))
    L["16b"] = nj_exempt + treasury
    L["17"] = max(0, dollars(F.get("3b")) - dollars(nj.get("us_obligation_fund_dividends")))
    # line 18: business (Schedule C); line 19: gains; a net loss in a category makes no entry
    if g("3") and (any(SC.walk(facts, "assets_2025")) or nj.get("business_differs")):
        oos.append({"item": "nj_business", "why": "Business income with assets placed in service in 2025: New Jersey doesn't follow federal bonus depreciation and limits Section 179 (Schedule NJ-BUS-1, GIT-DEPR). Not built."})
    L["18"] = max(0, g("3") + g("6"))
    dop = schedule_dop(fed, oos, notes)
    L["19"] = dop["4"] if dop else 0
    L["_dop"] = dop
    # line 20a/20b: pensions and IRAs
    L["20a"], L["20b"] = pensions(facts, fed, nj, Y, open_items, oos)
    # lines 21-26
    if g("5"):
        if nj.get("rental_only") is False or any(SC.walk(facts, "k1s")) or any(SC.walk(facts, "partnerships")) or any(SC.walk(facts, "s_corporations")):
            oos.append({"item": "nj_pass_through", "why": "Partnership or S corporation income: New Jersey reports it on Schedule NJ-BUS-1 from Schedule NJK-1 / NJ-K-1. Not built."})
    L["21"] = 0; L["22"] = 0
    L["23"] = max(0, current_year_rents(fed, g("5"), notes))
    gamble = g("8b")
    L["24"] = max(0, gamble - dollars(nj.get("gambling_losses")))
    L["25"] = g("2a")
    other = g("8z") + g("8h") + g("8i")
    L["26"] = max(0, other)
    if g("8d"):
        oos.append({"item": "nj_foreign_earned_income", "why": "The foreign earned income exclusion doesn't apply in New Jersey: that income is taxed. Not built."})
    L["27"] = sum(L[k] for k in ("15", "16a", "17", "18", "19", "20a", "21", "22", "23", "24", "25", "26"))
    return L


def pensions(facts, fed, nj, Y, open_items, oos):
    rows = facts.get("forms_1099r") or []
    if not rows:
        return 0, 0
    F = fed["lines"]
    taxable = dollars(F.get("4b")) + dollars(F.get("5b"))
    gross = dollars(F.get("4a")) + dollars(F.get("5a"))
    contrib = nj.get("contributions_taxed_by_new_jersey")
    if contrib is None:
        open_items.append({"gap_id": "nj_pension_contributions", "question": "Did you put money into the pension, annuity or IRA you're drawing from that New Jersey already taxed (for example traditional IRA contributions, or contributions to a government pension)? New Jersey then taxes less of the payout than the IRS does."})
    elif contrib:
        oos.append({"item": "nj_pension_basis", "why": "Pension or IRA contributions New Jersey already taxed: the taxable part is figured on Worksheets A-C (three-year rule, general rule, IRA withdrawals). Not built."})
    return taxable, max(0, gross - taxable)


# ---------------------------------------------------------------- the return
def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    nj = facts.get("new_jersey") or {}
    status = facts.get("filing_status", "single")
    open_items, oos, notes = [], [], []
    V = fed.get("values") or {}

    if nj.get("residency", "full_year") != "full_year":
        oos.append({"item": "nj_part_year", "why": "Part-year residents prorate exemptions, deductions and credits by months of residence (and may also file NJ-1040NR). Not built."})
    if nj.get("filing_status") and nj["filing_status"] != status:
        oos.append({"item": "nj_filing_status", "why": "A New Jersey filing status different from federal (civil union partners, a nonresident spouse). Not built."})

    L = income(facts, fed, nj, c, Y, open_items, oos, notes)
    dop = L.pop("_dop")
    # ---- exemptions (lines 6-13)
    ex = c["exemptions"]["value"]
    dependent = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))
    people = [("taxpayer", "self")] + ([("spouse", "spouse")] if status == "mfj" else [])
    E = {}
    E["6"] = len(people) * ex["regular"]
    E["6_who"] = [w for _, w in people]
    E["7_who"] = [w for p, w in people if facts.get(f"{p}_date_of_birth") and facts[f"{p}_date_of_birth"] <= ex["senior_born_on_or_before"]]
    E["8_who"] = [w for p, w in people if facts.get(f"{p}_blind") or (nj.get("disabled") or {}).get(p)]
    E["9_who"] = [w for p, w in people if (nj.get("veteran") or {}).get(p)]
    E["7"] = len(E["7_who"]) * ex["senior"]; E["8"] = len(E["8_who"]) * ex["blind_disabled"]; E["9"] = len(E["9_who"]) * ex["veteran"]
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent")]
    fdeps = facts.get("dependents") or []
    kids = [d for d in fdeps if str(d.get("relationship") or "").lower().replace("_", " ") in CHILD and d.get("date_of_birth")
            and (SC.age_at(d["date_of_birth"], f"{Y}-12-31") < 19 or (d.get("full_time_student") and SC.age_at(d["date_of_birth"], f"{Y}-12-31") < 24)
                 or d.get("permanently_disabled"))]
    E["10_count"] = min(len(kids), len(deps))
    E["11_count"] = len(deps) - E["10_count"]
    E["10"] = E["10_count"] * ex["dependent"]; E["11"] = E["11_count"] * ex["dependent"]
    college = nj.get("dependents_in_college") or []
    E["12_count"] = len(college); E["12"] = E["12_count"] * ex["college_student"]
    E["13"] = E["6"] + E["7"] + E["8"] + E["9"] + E["10"] + E["11"] + E["12"]
    if E["9_who"]:
        notes.append("New Jersey: the first time you claim the veteran exemption, the Division needs your discharge papers (DD-214).")

    # ---- exclusions and gross income (28a-29)
    L["28a"], L["28b"] = retirement_exclusion(facts, nj, c, status, L)
    L["28c"] = L["28a"] + L["28b"]
    L["29"] = max(0, L["27"] - L["28c"])
    L["30"] = E["13"]
    # ---- deductions (31-38)
    fsa = SC.federal_schedule_a(facts, fed, Y, oos, "nj", "New Jersey") if ((fed.get("forms") or {}).get("schedule_a") or facts.get("itemized_facts")) else None
    med = dollars((fsa or {}).get("1"))
    s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    sehi = dollars(s1.get("17"))
    L["31"] = max(0, med - dollars(D(L["29"]) * D(c["medical_floor"]["value"]))) + sehi
    L["32"] = dollars(s1.get("19a"))
    for k in ("33", "34", "35", "36", "37a", "37b", "37c"):
        L[k] = 0
    if nj.get("college_deductions"):
        oos.append({"item": "nj_college_deductions", "why": "The NJBEST, NJCLASS and New Jersey higher education tuition deductions (line 37). Not built."})
    L["38"] = sum(L[k] for k in ("30", "31", "32", "33", "34", "35", "36", "37a", "37b", "37c"))
    L["39"] = max(0, L["29"] - L["38"])

    # ---- property tax deduction or credit, tax, credit for other jurisdictions (40-45)
    thr = c["filing_threshold"]["value"][sk(status)]
    senior_or_blind = bool(E["7_who"] or E["8_who"]) or any(facts.get(f"{p}_date_of_birth") and SC.age_at(facts[f"{p}_date_of_birth"], f"{Y}-12-31") >= 65
                                                           for p, _ in people)
    pt = property_tax(nj, c, status, L["29"], thr, open_items, senior_or_blind)
    coj_in = nj.get("other_jurisdictions") or []
    ny203 = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if not coj_in and ny203 and ny203["tax"]:
        coj_in = [{"jurisdiction": "NY", **ny203}]
        notes.append(f"Schedule NJ-COJ uses your New York nonresident return (Form IT-203): ${ny203['income']:,} of income New York taxed and ${ny203['tax']:,} of New York tax (line 50). Check the income against New Jersey's categories; Social Security and unemployment are left out.")
    for st in SC.other_state_w2s(facts, "NJ"):
        if st != "PA" and not coj_in:
            open_items.append({"gap_id": "nj_coj", "question": f"Your W-2 shows {st} wages. What income did {st} tax, and what was your {st} tax after its credits (from your {st} return)? New Jersey credits it (Schedule NJ-COJ)."})
            break
    coj = None
    base = {"A": pt["deduction"] if pt else 0, "B": 0}
    cols = {}
    for col in ("A", "B"):
        ti = max(0, L["39"] - base[col])
        cols[col] = {"6": ti, "7": tax(ti, status, c)[0]}
    if coj_in:
        coj = other_jurisdictions(coj_in, L["29"], cols, c, oos)
    if pt and pt["eligible"]:
        if coj:
            bal = {col: cols[col]["7"] - coj["9" + col] for col in ("A", "B")}
            better = bal["B"] - bal["A"] >= pt["better_by"]
        else:
            better = cols["B"]["7"] - cols["A"]["7"] >= pt["better_by"]
        col = "A" if better else "B"
        L["41"] = pt["deduction"] if better else 0
        L["56"] = 0 if better else pt["credit"]
        pt["chose"] = "deduction" if better else "credit"
    else:
        col = "B"; L["41"] = 0
        L["56"] = pt["credit"] if (pt and pt["credit_only"]) else 0     # 65+ or blind/disabled under the filing threshold: the credit only
        if pt:
            pt["chose"] = "credit" if pt["credit_only"] else None
    L["40a"] = pt["paid"] if pt and (pt["eligible"] or pt["credit_only"]) else 0
    L["40b"] = pt["kind"] if L["40a"] else None
    L["42"] = max(0, L["39"] - L["41"])
    L["43"], method = tax(L["42"], status, c)
    if L["29"] <= thr:
        L["43"], method = 0, "under_filing_threshold"
        notes.append(f"New Jersey: gross income is at or below ${thr:,}, so there is no New Jersey income tax; the return is filed to get withholding or credits back.")
    L["44"] = min(coj["9" + col], L["43"]) if coj else 0
    L["44_code"] = coj["code"] if coj else None
    L["45"] = L["43"] - L["44"]
    for k in ("46", "47", "48"):
        L[k] = 0
    L["49"] = 0
    L["50"] = max(0, L["45"] - L["49"])
    # ---- use tax, interest, shared responsibility (51-54)
    ut = nj.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "nj_use_tax", "question": "Did you buy anything online or out of state without paying New Jersey sales tax? Give the use tax owed, 'chart' to use the Division's estimate for purchases under $1,000 each, or 0 if none. Line 51 can't be blank."})
        L["51"] = 0
    elif str(ut).lower() == "chart":
        ch = c["use_tax_chart"]["value"]
        L["51"] = _lookup(ch["rows"], L["29"])
        if L["51"] is None:
            L["51"] = min(dollars(D(L["29"]) * D(ch["over_rate"])), ch["over_cap"])
    else:
        L["51"] = dollars(ut)
    L["52"] = 0
    cov = nj.get("full_year_health_coverage")
    L["53c"] = 0
    if L["29"] > thr:
        if cov is None:
            open_items.append({"gap_id": "nj_health_coverage", "question": "Did you and everyone on your return have health coverage every month of 2025? (Schedule NJ-HCC is required.)"})
        elif cov is False:
            oos.append({"item": "nj_shared_responsibility", "why": "Months without health coverage: the shared responsibility payment (Schedule NJ-HCC Part II, Worksheet L). Not built."})
    L["53c_oval"] = L["29"] > thr and (cov is True or dependent)
    L["54"] = L["50"] + L["51"] + L["52"] + L["53c"]

    # ---- payments and credits (55-66)
    nj_w2 = SC.w2_state(facts, "NJ")
    L["55"] = dollars(nj["withholding"]) if nj.get("withholding") is not None else nj_w2[1] + dollars(nj.get("withholding_1099"))
    if facts.get("w2s") and nj_w2[2] and nj.get("withholding") is None:
        open_items.append({"gap_id": "nj_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["57"] = dollars(nj.get("estimated_payments"))
    fe = dollars(V.get("earned_income_credit"))
    L["58"] = dollars(D(fe) * D(c["eitc"]["value"]["rate"])) if fe else 0
    if not fe and not kids and nj.get("eitc_age_18_24"):
        oos.append({"item": "nj_eitc_young", "why": "The New Jersey EITC for workers 18-24 without children who don't qualify federally only by age ($260). Not built."})
    if len(facts.get("w2s") or []) > 1:
        notes.append("New Jersey: with more than one employer, check W-2 box 14 for UI/WF/SWF, DI and FLI withheld over $184.02, $380.42 and $545.82; the excess comes back on Form NJ-2450 (lines 59-61), which Taxman doesn't fill.")
    for k in ("59", "60", "61", "62", "63"):
        L[k] = 0
    cc = dollars(fed.get("child_care_credit"))
    pct = _lookup(c["child_care"]["value"]["rows"], L["42"]) if cc else None
    L["64"] = dollars(D(cc) * D(pct)) if (cc and pct) else 0
    ctc = c["child_tax_credit"]["value"]
    young = [d for d in facts.get("dependents") or [] if d.get("date_of_birth") and d["date_of_birth"] >= ctc["born_on_or_after"]]
    per = _lookup(ctc["rows"], L["42"]) if status != "mfs" else None
    L["65_count"] = len(young) if per else 0
    L["65"] = (per or 0) * L["65_count"]
    L["66"] = sum(L[k] for k in ("55", "56", "57", "58", "59", "60", "61", "62", "63", "64", "65"))
    if L["66"] < L["54"]:
        L["67"] = L["54"] - L["66"]; L["68"] = 0
    else:
        L["67"] = 0; L["68"] = L["66"] - L["54"]
    L["69"] = min(dollars(nj.get("apply_to_next_year")), L["68"])
    for k in ("70", "71", "72", "73", "74", "75", "76", "77"):
        L[k] = 0
    if nj.get("contributions"):
        oos.append({"item": "nj_contributions", "why": "Charitable fund contributions on lines 70-77. Not built."})
    L["78"] = L["69"]
    L["79"] = L["67"] + L["78"] if L["67"] else 0
    L["80"] = L["68"] - L["78"] if L["68"] else 0
    if not nj.get("county_municipality_code"):
        open_items.append({"gap_id": "nj_county_code", "question": "What is your four-digit New Jersey county/municipality code (the table in the NJ-1040 instructions, page 52, or nj.gov/treasury/taxation)?"})

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "exemptions": E, "tax_method": method,
            "property_tax": pt, "coj": coj, "dop": dop, "dependents": deps, "children_5_or_younger": young,
            "dependents_listed": [{"name": ", ".join(x for x in (d.get("last_name"), d.get("first_name")) if x) or d.get("name"),
                                   "ssn": d.get("ssn"), "date_of_birth": d.get("date_of_birth")} for d in (facts.get("dependents") or [])[:4]],
            "nj_hcc_required": L["29"] > thr,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"new_jersey_gross_income": L["29"], "taxable_income": L["42"], "total_tax": L["54"], "payments": L["66"],
                        "refund": L["80"], "amount_owed": L["79"]}}


# ---------------------------------------------------------------- 28a / 28b
def retirement_exclusion(facts, nj, c, status, L):
    r = c["pension_exclusion"]["value"]
    total = L["27"]
    if total > r["income_limit"]:
        return 0, 0
    st = sk(status)
    who = [p for p in (["taxpayer", "spouse"] if status == "mfj" else ["taxpayer"])
           if (facts.get(f"{p}_date_of_birth") and SC.age_at(facts[f"{p}_date_of_birth"], "2025-12-31") >= r["age"])
           or facts.get(f"{p}_blind") or (nj.get("disabled") or {}).get(p)]
    if not who:
        return 0, 0
    line_a = L["20a"]
    if status == "mfj" and len(who) == 1 and L["20a"]:
        share = (nj.get("pension_by_person") or {}).get(who[0])
        line_a = dollars(share) if share is not None else L["20a"]
    if total <= 100000:
        cap, maxex = r["full"][st], r["full"][st]
    else:
        pct = next(p for top, p in r["tiers"] if top is not None and total <= top and p)
        cap = dollars(D(line_a) * D(pct[st])); maxex = dollars(D(total) * D(pct[st]))
    a = min(line_a, cap)
    # Worksheet D: the unclaimed exclusion, age 62+ only, if wages and business income are $3,000 or less
    b = 0
    if any(facts.get(f"{p}_date_of_birth") and SC.age_at(facts[f"{p}_date_of_birth"], "2025-12-31") >= r["age"] for p in who):
        earned = L["15"] + L["18"] + L["21"] + L["22"]
        if earned <= r["other_retirement_earned_income_limit"]:
            b = max(0, maxex - a)
            b = min(b, max(0, total - a))
    return a, b


# ---------------------------------------------------------------- property tax (40a, 41, 56)
def property_tax(nj, c, status, gross, thr, open_items, senior_or_blind=False):
    r = c["property_tax"]["value"]
    p = nj.get("property") or {}
    if not p:
        open_items.append({"gap_id": "nj_property", "question": "Did you own or rent your main home in New Jersey in 2025? Owners: the property tax paid on it. Renters: the rent you paid (18% of it counts as property tax). Was the place subject to property tax?"})
        return None
    paid = dollars(p.get("property_taxes_paid")) + dollars(D(dollars(p.get("rent_paid"))) * D(r["rent_share"]))
    kind = "both" if p.get("property_taxes_paid") and p.get("rent_paid") else ("homeowner" if p.get("property_taxes_paid") else "tenant")
    same = status == "mfs" and p.get("spouse_same_home")
    if same:
        paid = dollars(D(paid) / 2)
    eligible = bool(paid) and gross > thr and p.get("subject_to_property_tax", True)
    credit_only = bool(paid) and gross <= thr and senior_or_blind and p.get("subject_to_property_tax", True)
    return {"paid": paid, "kind": kind, "eligible": eligible, "credit_only": credit_only,
            "deduction": min(paid, r["deduction_max_mfs_same_home"] if same else r["deduction_max"]),
            "credit": r["credit_mfs_same_home"] if same else r["credit"],
            "better_by": r["deduction_better_by_mfs"] if same else r["deduction_better_by"]}


# ---------------------------------------------------------------- Schedule NJ-COJ
def other_jurisdictions(rows, gross, cols, c, oos):
    if len(rows) > 1:
        oos.append({"item": "nj_coj_multiple", "why": "More than one other jurisdiction: one Schedule NJ-COJ each (and Worksheet I across them). Only one is built."})
    j = rows[0]
    codes = c["jurisdiction_codes"]["value"]
    inc = min(dollars(j.get("income")), gross)
    pct = (D(inc) / D(gross)).quantize(Decimal("0.0000001"), rounding=ROUND_HALF_UP) if gross else Decimal(0)
    out = {"jurisdiction": j.get("jurisdiction"), "code": codes.get(str(j.get("jurisdiction") or "").upper(), codes["OTHER"]),
           "1": inc, "2": gross, "3": pct, "9a": dollars(j.get("tax"))}
    for col in ("A", "B"):
        out["6" + col] = cols[col]["6"]; out["7" + col] = cols[col]["7"]
        out["8" + col] = dollars(D(cols[col]["7"]) * pct)
        out["9" + col] = min(out["8" + col], out["9a"])
    return out


# ---------------------------------------------------------------- review
def review_checklist(nj, facts):
    owe = nj["lines"]["79"]
    return ["Compare Form NJ-1040 with your W-2s: line 15 is the New Jersey wages in box 16 (not federal box 1).",
            "Fill in the four-digit county/municipality code on page 1 if it's blank; write in the SSNs; sign and date page 4" +
            (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + ".",
            "Enclose your W-2s and any 1099s showing New Jersey tax withheld, Schedule NJ-HCC" + (", Schedule NJ-COJ and a copy of the other state's return" if nj.get("coj") else "") +
            (", Schedule NJ-DOP" + (" with a list of your sales (federal Form 8949 and Schedule D)" if len(nj["dop"]["rows"]) > DOP_ROWS else "") if nj.get("dop") else "") +
            (", and federal Form 2441" if nj["lines"].get("64") else "") + ".",
            ("Mail to State of New Jersey, Division of Taxation, Revenue Processing Center - Payments, PO Box 111, Trenton, NJ 08645-0111, with Form NJ-1040-V and your payment of $" + f"{owe:,}" + " (check payable to State of New Jersey - TGI).") if owe else
            "Mail to State of New Jersey, Division of Taxation, Revenue Processing Center - Refunds, PO Box 555, Trenton, NJ 08647-0555.",
            "New Jersey returns were due April 15, 2026 (extension to October 15, 2026 if 80% of the tax was paid by April 15)."]
