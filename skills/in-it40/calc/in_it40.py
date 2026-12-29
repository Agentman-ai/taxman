"""Indiana Form IT-40 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines", "schedule_1" ... "schedule_7", "ct40", "in_dep", "in_w", "in_eic", "in_529", "cc_40", "summary", "open_items", "out_of_scope", "notes"}

Indiana starts from federal AGI. Schedule 1 adds back state income taxes a business deducted, other states' bond interest
and bonus depreciation; Schedule 2 takes off rent or property tax on the home, Social Security, military pay and
retirement, U.S. interest, part of unemployment and a few more; Schedule 3 is exemptions. The state tax is 3% and the
county tax (Schedule CT-40) goes by the county of residence on January 1. Then use tax, credits and withholding.
Amounts and sources: rules/2025/constants.json and counties.json.
"""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "in-it40"
TYPES = ("civil_service", "military", "railroad", "other")


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Indiana")


def counties(tax_year):
    return SC.load_rules(SKILL, tax_year, "counties.json", label="Indiana")


def county(v, T):
    """(two-digit code, name, rate) from a county's code or name, or a code for another state (no rate)."""
    s = str(v or "").strip()
    if not s:
        return None
    if s.isdigit():
        s = s.zfill(2)
        r = T["counties"].get(s)
        return (s, r["name"], r["rate"]) if r else (s, "", None) if s in T["other_states"].values() else None
    key = lambda x: x.lower().replace(" county", "").replace("saint", "st").replace(".", "").replace(" ", "")
    for code, r in T["counties"].items():
        if key(r["name"]) == key(s):
            return code, r["name"], r["rate"]
    if s.upper() in T["other_states"]:
        return T["other_states"][s.upper()], s.upper(), None
    return None


def pensions(facts, fed, ind, open_items):
    given = {str(k).strip().lower(): v for k, v in (ind.get("pension_types") or {}).items()}
    left = dollars(fed["lines"].get("5b"))
    out, ask = [], []
    for r in facts.get("forms_1099r") or []:
        amt = min(dollars(r.get("box2a_taxable", r.get("box1_gross"))), left)
        if amt <= 0 or r.get("ira") or r.get("box7_ira_sep_simple"):
            continue
        left -= amt
        kind = given.get(str(r.get("payer") or "").strip().lower())
        if kind not in TYPES:
            ask.append(r.get("payer") or "a payer")
            kind = "other"
        out.append({"payer": r.get("payer") or "", "who": "spouse" if (r.get("owner") or r.get("person")) == "spouse" else "taxpayer", "type": kind, "amount": amt})
    if ask:
        open_items.append({"gap_id": "in_pension_types", "question": "For " + ", ".join(ask) + ": is it a federal civil service annuity (civil_service), military retirement or survivor's benefits (military), railroad retirement (railroad), or anything else (other)? Indiana doesn't tax military and railroad retirement and leaves out part of civil service annuities."})
    return out


def dependents(facts, fed, ind, tax_year, open_items):
    """Schedule IN-DEP. Box E is the $1,500 child exemption (your own, step or foster child or ward, under 19, or a full-time
    student under 24); box F doubles it the first year it is allowed for that child."""
    raw = facts.get("dependents") or []
    first = {str(x).strip().lower() for x in ind.get("first_year_children") or []}
    wards = {str(x).strip().lower() for x in ind.get("wards_and_foster_children") or []}
    out, ask = [], []
    for i, d in enumerate(fed.get("dependents") or []):
        if d.get("dependent") is False:
            continue
        r = raw[i] if i < len(raw) else {}
        dob, rel = str(r.get("date_of_birth") or ""), str(r.get("relationship") or "").strip().lower().replace("_", " ")
        fn = str(r.get("first_name") or "")
        own = rel in ("son", "daughter", "child", "stepson", "stepdaughter", "stepchild", "step-son", "step-daughter", "adopted child", "adopted son", "adopted daughter", "foster child", "foster son", "foster daughter") or fn.lower() in wards
        age = SC.age_at(dob, f"{tax_year}-12-31") if dob else None
        student = bool(r.get("full_time_student") or r.get("student") or d.get("full_time_student"))
        e = own and age is not None and (age < 19 or (age < 24 and student))
        born = dob.startswith(str(tax_year))
        f = e and (born or fn.lower() in first)
        if e and not born and "first_year_children" not in ind and (rel not in ("son", "daughter", "child") or age <= 1):
            ask.append(fn)
        out.append({"first": fn, "last": r.get("last_name") or "", "ssn": r.get("ssn") or "", "dob": dob, "E": e, "F": f})
    if ask:
        open_items.append({"gap_id": "in_first_year_child", "question": "Is 2025 the first year " + ", ".join(ask) + " could be claimed for Indiana's $1,500 child exemption (a newly adopted, step or foster child, or a family that just moved to Indiana)? The exemption is $3,000 that first year. List their first names in first_year_children, or give an empty list."})
    return out


def run(facts, fed, tax_year=2025, others=None):
    c = load_rules(tax_year); T = counties(tax_year)
    v = lambda k: c[k]["value"]
    ind = facts.get("indiana") or {}
    status = facts.get("filing_status", "single")
    joint, mfs = status == "mfj", status == "mfs"
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    if ind.get("residency", "full_year") != "full_year":
        oos.append({"item": "in_form_it40pnr", "why": "Part-year residents and nonresidents (Form IT-40PNR or IT-40RNR). Not built."})
    for k, why in (("net_operating_loss", "Indiana net operating losses (Schedule IT-40NOL)."), ("certified_credits", "Credits on Schedules IN-OCC, IN-EDGE and other business credits."),
                   ("partnerships", "Schedule K-1 income: Indiana modifications and the pass-through entity tax credit (Schedule IN K-1).")):
        if ind.get(k) or (k == "partnerships" and any(facts.get(x) for x in ("partnerships", "s_corporations", "k1s"))):
            oos.append({"item": f"in_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")) and ind.get("bonus_depreciation_addback") is None:
        oos.append({"item": "in_depreciation", "why": "Assets placed in service in 2025: Indiana doesn't allow bonus depreciation, and limits Section 179 to $25,000 (Schedule 1 lines 4 and 5). Taxman doesn't refigure it; if you know the amount, give it as bonus_depreciation_addback and section_179_addback."})

    L = {"1": dollars(F.get("11b", F.get("11a")))}
    # Schedule 1
    S1 = {}
    S1["1"] = dollars(ind.get("state_income_tax_deducted_by_business"))
    exempt = dollars(F.get("2a"))
    if exempt and ind.get("tax_exempt_interest_from_indiana") is None:
        open_items.append({"gap_id": "in_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Indiana bonds, and how much from other states' bonds you bought before 2012? Indiana taxes the rest."})
    S1["3"] = max(0, exempt - dollars(ind.get("tax_exempt_interest_from_indiana")) - dollars(ind.get("other_state_bonds_before_2012")))
    S1["4"], S1["5"] = dollars(ind.get("bonus_depreciation_addback")), dollars(ind.get("section_179_addback"))
    other = ([{"name": "EMPLOYER STUDENT LOAN PAYMENT", "code": "148", "amount": dollars(ind["employer_student_loan_payments"])}] if dollars(ind.get("employer_student_loan_payments")) else []) + \
            [{"name": str(r.get("name") or "").upper(), "code": str(r.get("code") or ""), "amount": dollars(r.get("amount"))} for r in ind.get("other_addbacks") or []]
    S1["other"] = other
    S1["7"] = sum(S1[k] for k in ("1", "3", "4", "5")) + sum(r["amount"] for r in other)
    L["2"], L["3"] = S1["7"], L["1"] + S1["7"]

    # Schedule 2
    S2 = {}
    rent = ind.get("rentals") or []
    S2["rent_paid"] = sum(dollars(r.get("rent_paid")) for r in rent)
    S2["1"] = min(v("renters_deduction")["mfs" if mfs else "limit"], S2["rent_paid"])
    home = ind.get("homeowner") or {}
    S2["tax_paid"] = dollars(home.get("property_taxes"))
    S2["2"] = min(v("homeowners_deduction")["mfs" if mfs else "limit"], S2["tax_paid"])
    if ind.get("rentals") is None and ind.get("homeowner") is None:
        open_items.append({"gap_id": "in_home", "question": "Did you rent or own your main home in Indiana in 2025? Renters: the address, the landlord's name and address, the months and the rent paid (Indiana takes off up to $3,000). Owners: the Indiana property tax you paid on it in 2025 (up to $2,500). A home that isn't subject to Indiana property tax doesn't count."})
    S2["3"] = g("1")
    S2["4"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(ind.get("us_obligation_fund_dividends"))
    pens = pensions(facts, fed, ind, open_items)
    by = lambda t, p=None: sum(r["amount"] for r in pens if r["type"] == t and p in (None, r["who"]))
    tier1 = min(dollars(ind.get("railroad_tier_1_taxable")), dollars(F.get("6b")))
    S2["5"], S2["6"] = dollars(F.get("6b")) - tier1, tier1 + by("railroad")
    S2["7"] = dollars(ind.get("active_duty_pay"))
    S2["8"] = v("private_school") * int(ind.get("private_or_homeschooled_children") or 0)
    unemployment = g("7")
    if unemployment:
        base = 0 if mfs and not ind.get("lived_apart_all_year") else v("unemployment_base")["joint" if joint else "single"]
        S2["unemployment"] = {"1": unemployment, "2": L["1"], "3": base, "4": max(0, L["1"] - base)}
        S2["unemployment"]["5"] = dollars(D(S2["unemployment"]["4"]) / 2)
        S2["unemployment"]["6"] = min(unemployment, S2["unemployment"]["5"])
        S2["10"] = unemployment - S2["unemployment"]["6"]
    more = []
    ssb = facts.get("social_security_benefits")
    ssb = ssb if isinstance(ssb, list) else [ssb or 0, 0]
    cs = 0
    for i, p in enumerate(people):
        a = by("civil_service", p)
        if not a:
            continue
        dob = facts.get(f"{p}_date_of_birth")
        if ((dob and SC.age_at(dob, f"{tax_year}-12-31") >= v("civil_service")["age"]) or (ind.get("civil_service_survivor") or {}).get(p)):
            cs += max(0, min(a, v("civil_service")["limit"]) - dollars(ssb[i] if i < len(ssb) else 0) - by("railroad", p))
    for name, code, amt in (("CIVIL SERVICE ANNUITY", "601", cs), ("MILITARY RETIREMENT", "632", by("military")), ("GUARD AND RESERVE PAY", "621", dollars(ind.get("guard_and_reserve_pay"))),
                            ("DISABILITY RETIREMENT", "602", sum(min(v("disability_retirement"), dollars(x)) for x in (ind.get("disability_retirement") or {}).values())),
                            ("INDIANA PARTNERSHIP LTC PREMIUMS", "608", dollars(ind.get("partnership_long_term_care_premiums")))):
        if amt:
            more.append({"name": name, "code": code, "amount": amt})
    more += [{"name": str(r.get("name") or "").upper(), "code": str(r.get("code") or ""), "amount": dollars(r.get("amount"))} for r in ind.get("other_deductions") or []]
    if len(more) > 3:
        oos.append({"item": "in_schedule_2_line_11", "why": "More than three other deductions: Schedule 2 has three lines for them, so list the rest on a page behind it. The total on line 12 includes them all."})
    S2["other"] = more
    S2["12"] = sum(S2.get(k, 0) for k in ("1", "2", "3", "4", "5", "6", "7", "8", "10")) + sum(r["amount"] for r in more)
    L["4"], L["5"] = S2["12"], L["3"] - S2["12"]

    # Schedule 3
    E = v("exemptions")
    end = f"{tax_year}-12-31"
    old = [p for p in people if facts.get(f"{p}_date_of_birth") and SC.age_at(facts[f"{p}_date_of_birth"], end) >= 65]
    blind = [p for p in people if facts.get(f"{p}_blind")]
    claimed = bool(facts.get("taxpayer_claimed_as_dependent", facts.get("claimed_as_dependent")))
    deps = [] if claimed else dependents(facts, fed, ind, tax_year, open_items)
    adopted = {str(x).strip().lower() for x in ind.get("adopted_children") or []}
    adopt = [d for d in deps if d["E"] and d["first"].lower() in adopted]
    low = L["1"] < E["senior_agi_limit_mfs" if mfs else "senior_agi_limit"]
    S3 = {"box5": len(deps), "box6": sum(d["E"] + d["F"] for d in deps), "x4": len(old) + len(blind), "x5": len(old) if low else 0, "box6a": len(adopt), "old": old, "blind": blind}
    S3.update({"1": E["each"] * len(people), "2": S3["box5"] * E["dependent"], "3": S3["box6"] * E["child"], "4": S3["x4"] * E["senior_or_blind"], "5": S3["x5"] * E["senior_low_income"], "6": S3["box6a"] * E["adopted"]})
    S3["7"] = sum(S3[k] for k in "123456")
    L["6"], L["7"] = S3["7"], L["5"] - S3["7"]
    L["8"] = max(0, dollars(D(L["7"]) * D(v("rate"))))

    # Schedule CT-40
    mine = county(ind.get("county"), T)
    if not mine or not mine[2]:
        open_items.append({"gap_id": "in_county", "question": "Which Indiana county did you live in on January 1, 2025" + (" (and your spouse, if different)" if joint else "") + "? Your county tax goes by where you lived that day, even if you moved later."})
        mine = None
    theirs = county(ind.get("spouse_county"), T) if joint and ind.get("spouse_county") else mine if joint else None
    split = bool(mine and theirs and mine[0] != theirs[0] and theirs[2])
    CT = {"county": mine, "spouse_county": theirs, "split": split}
    if split:
        wages = {p: sum(dollars(w.get("box1")) for w in facts.get("w2s") or [] if (w.get("person") == "spouse") == (p == "spouse")) for p in people}
        pay = {p: wages[p] + sum(r["amount"] for r in pens if r["who"] == p and r["type"] == "other") for p in people}
        if ind.get("spouse_share_of_income") is not None:
            b = dollars(ind["spouse_share_of_income"])
        else:
            b = pay["spouse"] + dollars(D(L["5"] - pay["taxpayer"] - pay["spouse"]) / 2)
        a = L["5"] - b
        own = {p: E["each"] + E["senior_or_blind"] * ((p in old) + (p in blind)) + (E["senior_low_income"] if p in old and low else 0) for p in people}
        rest = S3["7"] - own["taxpayer"] - own["spouse"]
        higher = "spouse" if D(theirs[2]) > D(mine[2]) else "taxpayer"
        a -= own["taxpayer"] + (rest if higher == "taxpayer" else 0)
        b -= own["spouse"] + (rest if higher == "spouse" else 0)
        if a < 0 < b: a, b = 0, max(0, a + b)
        elif b < 0 < a: a, b = max(0, a + b), 0
        CT.update({"1A": max(0, a), "1B": max(0, b), "2A": mine[2], "2B": theirs[2]})
        notes.append(f"You and your spouse lived in different counties on January 1, 2025, so the county tax is split: ${CT['1A']:,} at {mine[1]} County's rate and ${CT['1B']:,} at {theirs[1]} County's." + ("" if ind.get("spouse_share_of_income") is not None else " Taxman gave each of you your own wages and pensions and split everything else in half; give spouse_share_of_income if that isn't right."))
    elif mine:
        CT.update({"1A": max(0, L["7"]), "2A": mine[2]})
    CT["3A"] = dollars(D(CT.get("1A", 0)) * D(CT.get("2A", 0))); CT["3B"] = dollars(D(CT.get("1B", 0)) * D(CT.get("2B", 0)))
    CT["4"] = CT["3A"] + CT["3B"]
    CT["5"], CT["6"] = 0, 0
    if any(x and x[1] == "Perry" for x in (mine, theirs)) and dollars(ind.get("perry_kentucky_income")):
        CT["5"] = dollars(ind["perry_kentucky_income"])
        CT["6"] = dollars(D(CT["5"]) * D(T["counties"]["62"]["rate"]))
    CT["7"] = max(0, CT["4"] - CT["6"])
    L["9"] = CT["7"]
    S4 = {"1": dollars(D(dollars(ind.get("untaxed_purchases"))) * D(v("use_tax_rate"))), "2": 0}
    if facts.get("household_employees") or ind.get("household_employees"):
        oos.append({"item": "in_schedule_h", "why": "Indiana income tax withheld from a household employee (Schedule IN-H, Schedule 4 line 2). Not built."})
    if ind.get("untaxed_purchases") is None:
        open_items.append({"gap_id": "in_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying sales tax? Give the total price, or 0. Indiana's use tax is 7%."})
    S4["4"] = S4["1"] + S4["2"]
    L["10"] = S4["4"]
    L["11"] = L["8"] + L["9"] + L["10"]

    # Withholding (Schedule IN-W)
    W = []
    home_code = {"taxpayer": mine[0] if mine else "", "spouse": theirs[0] if theirs else ""}
    for w in facts.get("w2s") or []:
        who = "spouse" if w.get("person") == "spouse" else "taxpayer"
        if str(w.get("box15_state") or "").upper() != "IN" or not (dollars(w.get("box17_state_tax")) or dollars(w.get("box19_local_tax"))):
            continue
        lt = dollars(w.get("box19_local_tax"))
        at = county(w.get("box20_locality"), T)
        W.append({"who": who, "form": "W", "ein": w.get("ein") or "", "name": w.get("employer") or "", "state_income": dollars(w.get("box16_state_wages")), "state_tax": dollars(w.get("box17_state_tax")),
                  "local_income": dollars(w.get("box18_local_wages")) if lt else 0, "local_tax": lt, "county": (at[0] if at else home_code[who]) if lt else ""})
    if any(not w.get("box15_state") for w in facts.get("w2s") or []):
        open_items.append({"gap_id": "in_w2_state_boxes", "question": "What are boxes 15-20 on each W-2 (state, state and county wages, state and county tax withheld, county name)?"})
    for r in ind.get("withholding_1099") or []:
        lt = dollars(r.get("county_tax")); who = "spouse" if r.get("owner") == "spouse" else "taxpayer"
        at = county(r.get("county"), T)
        W.append({"who": who, "form": {"1099-R": "R", "1099-G": "U", "W-2G": "G", "1099-MISC": "M", "1099-NEC": "N"}.get(str(r.get("form") or "1099-R").upper(), ""), "ein": r.get("ein") or "", "name": r.get("payer") or "",
                  "state_income": dollars(r.get("income")), "state_tax": dollars(r.get("state_tax")), "local_income": dollars(r.get("county_income")) if lt else 0, "local_tax": lt, "county": (at[0] if at else home_code[who]) if lt else ""})

    # Schedule 5
    S5 = {"1": sum(w["state_tax"] for w in W), "2": sum(w["local_tax"] for w in W), "4": dollars(ind.get("estimated_payments")) + dollars(ind.get("extension_payment")) + dollars(ind.get("prior_year_overpayment_applied"))}
    ec = v("elderly_credit")
    if old and L["1"] < ec["agi_limit"] and not (mfs and not ind.get("lived_apart_all_year")):
        S5["5"] = next(amt for top, amt in ec["both_65" if len(old) == 2 else "one_65"] if L["1"] < top)
        notes.append("Your income is low enough that Form SC-40, a one-page form, may give the same elderly credit without Form IT-40. File only one of them.")
    fe = dollars(F.get("27a"))
    EIC = None
    if fe and L["1"] < v("earned_income_credit")["agi_limit"]:
        S5["6"] = dollars(D(fe) * D(v("earned_income_credit")["rate"]))
        kids = []
        letter = lambda s: "A" if s in ("son", "daughter", "child", "adopted child", "adopted son", "adopted daughter") else "B" if s.startswith("grand") else "C" if s.startswith("step") and "brother" not in s and "sister" not in s else "D" if s.startswith("foster") else "E"
        raw = {f"{d.get('first_name', '')} {d.get('last_name', '')}".strip(): d for d in facts.get("dependents") or []}
        for k in (fed.get("schedule_eic") or [])[:3]:
            d = raw.get(k.get("name")) or {}
            age = k.get("age")
            kids.append({"first": d.get("first_name") or str(k.get("name") or ""), "last": d.get("last_name") or "", "ssn": d.get("ssn") or "", "B1": letter(str(k.get("relationship") or "").lower().replace("_", " ")),
                         "B2": "D" if k.get("disabled") and (age or 0) >= 19 else "A" if (age or 0) < 18 else "B" if age == 18 else "C", "B3": "B" if (k.get("months") or 12) < 12 and str(d.get("date_of_birth") or "").startswith(str(tax_year)) else "A"})
        earned = dollars((fed.get("values") or {}).get("wages_total")) + (g("3") + g("6") - g("15") if FM.get("schedule_se") else 0)
        EIC = {"A1": fe, "A2": max(0, earned), "A3": S5["6"], "children": kids}
    lc = v("lake_county_credit")
    if mine and mine[1] == "Lake" and home.get("lake_county_credit") is not False and S2["tax_paid"]:
        half = 2 if mfs else 1
        modified = L["7"] + S2["2"]
        if modified * half < lc["agi_limit"]:
            m = lc["maximum"] if modified * half < lc["phase_out_start"] else dollars(D(lc["agi_limit"] // half - modified) * D(lc["phase_out_rate"]))
            credit = min(m // half if modified * half < lc["phase_out_start"] else m, S2["tax_paid"])
            worth = dollars(D(S2["2"]) * (D(v("rate")) + D(mine[2]))) if L["7"] > 0 else 0
            if credit > worth:                  # the credit replaces the homeowner's deduction: start again without it
                h = {**home, "property_taxes": 0, "lake_county_credit": False}
                again = run({**facts, "indiana": {**ind, "homeowner": h, "_lake_credit": credit}}, fed, tax_year, others)
                again["notes"].append(f"Lake County homeowners choose between the property tax deduction and the Lake County credit. The credit (${credit:,}) is worth more to you, so Schedule 2 line 2 is blank.")
                return again
    S5["7"] = dollars(ind.get("_lake_credit"))
    ac = v("adoption_credit")
    S5["11"] = sum(min(ac["per_child"], dollars(D(dollars(x)) * D(ac["rate"]))) for x in ind.get("federal_adoption_credit_by_child") or [])
    if (fed.get("form_8839") or {}) and ind.get("federal_adoption_credit_by_child") is None:
        open_items.append({"gap_id": "in_adoption", "question": "How much federal adoption credit did you claim for each child this year? Indiana adds 20% of it, up to $2,500 per child."})
    S5["13"] = sum(x for k, x in S5.items())
    L["12"] = S5["13"]

    # Schedule 6: county credits up to line 9, state credits up to line 8
    S6 = {}
    loc = ind.get("local_tax_outside_indiana") or {}
    if dollars(loc.get("tax")) and mine:
        S6["1"] = min(dollars(loc["tax"]), dollars(D(dollars(loc.get("income"))) * D(mine[2])), L["9"])
    CC = None
    gifts = ind.get("college_gifts") or []
    if gifts:
        cc = v("college_credit"); tot = sum(dollars(x.get("amount")) for x in gifts)
        CC = {"rows": gifts, "1": tot, "2": dollars(D(tot) * D(cc["rate"])), "3": cc["joint" if joint else "single"], "5": L["8"]}
        CC["4"] = min(CC["2"], CC["3"]); CC["6"] = min(CC["4"], CC["5"])
        S6["4"] = CC["6"]
    left = L["8"] - S6.get("4", 0)
    states = list(ind.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"]})
        notes.append(f"Schedule 6 line 5 uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    rows, os_ = [], v("other_states")
    for s in states:
        code = str(s.get("state") or "").upper()
        if code in os_["reciprocal"] and not s.get("not_wages"):
            notes.append(f"{code}: Indiana has an agreement with this state, so it shouldn't tax your wages. Ask {code} for a refund instead of taking an Indiana credit.")
            continue
        if code in os_["reverse"]:
            notes.append(f"{code}: take the credit on that state's nonresident return, not on Indiana's.")
            continue
        if code in os_["no_tax"]:
            continue
        r = {"state": code, "A": dollars(s.get("tax")), "B": dollars(D(dollars(s.get("income"))) * D(v("rate"))), "C": L["8"]}
        r["credit"] = min(r["A"], r["B"], r["C"], left)
        left -= r["credit"]; rows.append(r)
    S6["5"] = sum(r["credit"] for r in rows)
    P9 = None
    c529 = ind.get("indiana529_contributions") or []
    if c529:
        e5 = v("education_529")
        P9 = {"rows": c529, "10": sum(dollars(x.get("higher_education")) for x in c529), "11": sum(dollars(x.get("k12")) for x in c529)}
        P9["12"] = P9["10"] + P9["11"]; P9["13"] = dollars(D(P9["12"]) * D(e5["rate"])); P9["14"] = min(P9["13"], e5["mfs" if mfs else "limit"]); P9["15"] = L["8"]
        P9["16"] = min(P9["14"], P9["15"])
        S6["6"] = min(P9["16"], left); left -= S6["6"]
        S6["other"] = [{"name": "INDIANA529 EDUCATION SAVINGS", "code": e5["code"], "amount": S6["6"]}]
    S6["8"] = sum(S6.get(k, 0) for k in ("1", "4", "5", "6"))
    L["13"] = S6["8"]
    L["14"], L["15"] = L["12"] + L["13"], L["11"]
    L["16"] = max(0, L["14"] - L["15"])
    L["18"] = L["16"]
    L["19c"] = min(L["18"], dollars(ind.get("credit_to_next_year"))); L["19d"] = L["19c"]
    L["21"] = L["18"] - L["19d"]
    L["23"] = max(0, L["15"] - L["14"]); L["26"] = L["23"]
    if L["26"] > v("estimated_tax_threshold"):
        notes.append("You owe more than $1,000: Indiana may add a penalty for not paying during the year (Schedule IT-2210). Taxman doesn't compute it; the department will bill it.")
    if "county_worked" not in ind and facts.get("w2s"):
        open_items.append({"gap_id": "in_county_worked", "question": "Which county was your main job in on January 1, 2025" + (", and your spouse's" if joint else "") + "? (Another state is fine.) The form asks for it; it doesn't change the tax."})
    out_wages = {}
    for w in facts.get("w2s") or []:
        st = str(w.get("box15_state") or "").upper()
        if st in ("IL", "KY", "MI", "OH", "PA", "WI"):
            k = "spouse" if w.get("person") == "spouse" else "taxpayer"
            cur = out_wages.setdefault(k, {"state": T["other_states"][st], "income": 0})
            cur["income"] += dollars(w.get("box16_state_wages") or w.get("box1"))
    work = {"taxpayer": (county(ind.get("county_worked"), T) or ("",))[0], "spouse": (county(ind.get("spouse_county_worked"), T) or ("",))[0]}
    return {"skill": SKILL, "tax_year": tax_year, "rules_status": c["status"], "lines": L, "schedule_1": S1 if S1["7"] or other else None, "schedule_2": S2 if S2["12"] else None, "schedule_3": S3,
            "schedule_4": S4 if S4["4"] else None, "schedule_5": S5 if S5["13"] else None, "schedule_6": S6 if S6["8"] else None, "other_state_credits": rows, "out_of_state_wages": out_wages, "counties_worked": work,
            "ct40": CT, "in_dep": deps, "in_dep_a": adopt, "in_w": W, "in_eic": EIC, "in_529": P9, "cc_40": CC, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"federal_agi": L["1"], "addbacks": L["2"], "deductions": L["4"], "exemptions": L["6"], "indiana_agi": L["7"], "state_tax": L["8"], "county_tax": L["9"], "use_tax": L["10"],
                        "credits": L["13"] + S5.get("5", 0) + S5.get("6", 0) + S5["7"] + S5["11"], "payments": S5["1"] + S5["2"] + S5["4"], "refund": L["21"], "amount_owed": L["26"]}}


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, k in (("Schedule 1", "schedule_1"), ("Schedule 2", "schedule_2"), ("Schedule 3", "schedule_3"), ("Schedule IN-DEP", "in_dep"), ("Schedule IN-DEP-A", "in_dep_a"), ("Schedule 4", "schedule_4"),
                          ("Schedule 5", "schedule_5"), ("Schedule 6", "schedule_6")) if r.get(k)] + ["Schedule 7", "Schedule CT-40"]
    att += [n for n, k in (("Schedule IN-EIC", "in_eic"), ("Schedule IN-529", "in_529"), ("Schedule CC-40", "cc_40"), ("Schedule IN-W", "in_w"), ("a copy of the other state's return", "other_state_credits")) if r.get(k)]
    return ["Read the authorization on Schedule 7, then sign page 2 of the IT-40" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + ". Write in the Social Security numbers, a daytime phone and direct deposit details.",
            "Include both pages of the IT-40, " + ", ".join(att) + ", and your W-2s and 1099s showing Indiana tax withheld.",
            "Mail to " + (m["payment"] + f" with a check for ${L['26']:,} payable to Indiana Department of Revenue, or pay at intime.dor.in.gov" if L["26"] else m["refund"]) + "."]
