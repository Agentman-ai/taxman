"""Maryland Form 502 (full-year resident), tax year 2025, with the county tax.

run(facts, fed, tax_year, others) -> {"lines", "dependents", "form_502su", "form_502r", "form_502cg", "form_502cr", "part_a", "summary", "open_items", "out_of_scope", "notes"}

Maryland starts from federal AGI (line 1), so the federal deductions for tips, overtime, car loans and seniors don't
count. It adds other states' bond interest and the state pension pickup; it takes off state tax refunds, child care
costs, the pension exclusion, Social Security, the items on Form 502SU and the two-income subtraction; then the standard
deduction or the federal itemized ones less state income tax, exemptions, the state tax, the 2% capital gain tax, the
county tax, and credits (earned income, poverty level, and Form 502CR).
Amounts and sources: rules/2025/constants.json; counties and towns: rules/2025/local.json.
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
SKILL = "md-502"
# Each pension's kind, and the Form 502R line it goes on
KINDS = {"qualified": "1", "military": "1", "public_safety": "1", "ira": "2", "rollover_ira": "3", "sep": "4", "roth": "5", "nonqualified": "6", "other": "7", "railroad": None}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Maryland")


def load_local(tax_year):
    return SC.load_rules(SKILL, tax_year, "local.json", label="Maryland")


def column(status):
    return "joint" if status in ("mfj", "hoh", "qss") else "single"


def _key(s):
    s = " ".join(str(s or "").lower().replace("’", "'").replace(".", "").split())
    for w in ("town of ", "city of ", "village of ", " county"):
        s = s.replace(w, "") if not (w == "city of " and s == "city of baltimore") else s
    return s.strip()


def find_county(name, local):
    """A county record by name. Baltimore City and Baltimore County are different places, so "Baltimore" alone finds neither."""
    raw = " ".join(str(name or "").lower().replace("’", "'").split())
    if "baltimore" in raw:
        return next((c for c in local["counties"] if ("city" in raw and c["code"] == "0400") or ("county" in raw and c["code"] == "0300")), None)
    return next((c for c in local["counties"] if _key(c["name"]) == _key(raw)), None) if raw else None


def find_town(county, name):
    return next(((code, t) for code, t in county["towns"].items() if _key(t) == _key(name) or code == str(name)), None)


def state_tax(x, status, c):
    """Line 21, not rounded further: the Tax Table's whole-dollar amount under $100,000, else the computation worksheet."""
    x = dollars(x)
    if x <= 0:
        return 0
    t = c["tax_table"]["value"]
    if x < t["below"]:
        for top, amt in t["rows_under_100"]:
            if x < top:
                return amt
        x = D(x // t["step"] * t["step"]) + D(t["step"]) / 2
    return dollars(SC.bracket_tax(x, c["rate_schedules"]["value"][column(status)]))


def local_rate(x, status, county):
    """The county's rate on this much taxable net income (Anne Arundel's first bracket, which its credits use)."""
    if "whole_amount_rates" in county:
        return next(r for top, r in county["whole_amount_rates"][column(status)] if top is None or x <= top)
    return county["rate"]


def local_tax(x, status, county, c):
    x = dollars(x)
    if x <= 0:
        return 0
    if "brackets" in county:
        t = c["tax_table"]["value"]
        y = D(x // t["step"] * t["step"]) + D(t["step"]) / 2 if x < t["below"] else D(x)
        for over, upto, base, rate in county["brackets"][column(status)]:
            if upto is None or y <= upto:
                return dollars(D(base) + (y - D(over)) * D(rate))
    return dollars(D(x) * D(local_rate(x, status, county)))


def exemption_each(agi, status, c):
    return next(v for top, v in c["exemption"]["value"][column(status)] if top is None or agi <= top)


def who(r):
    return "spouse" if (r.get("owner") or r.get("person")) == "spouse" else "taxpayer"


def per_person(v, people):
    """{taxpayer, spouse} or one amount for the taxpayer."""
    v = v if isinstance(v, dict) else {"taxpayer": v}
    return {p: dollars(v.get(p)) for p in people}


def retirement(facts, fed, md, people, ages, open_items):
    """Taxable pensions and IRAs by person and kind, tied to federal lines 4b and 5b."""
    given = {str(k).strip().lower(): str(v).strip().lower() for k, v in (md.get("pension_types") or {}).items()}
    left = {"ira": dollars(fed["lines"].get("4b")), "pension": dollars(fed["lines"].get("5b"))}
    out, ask = [], []
    for r in facts.get("forms_1099r") or []:
        ira = SC.is_ira(r)
        pot = "ira" if ira else "pension"
        amt = min(dollars(r.get("box2a_taxable", r.get("box1_gross"))), left[pot])
        if amt <= 0:
            continue
        left[pot] -= amt
        kind = given.get(str(r.get("payer") or "").strip().lower())
        if ira:
            kind = kind if kind in ("ira", "rollover_ira", "sep", "roth") else "roth" if set(str(r.get("box7_codes") or "").upper()) & set("QTJ") else "ira"
        elif kind not in KINDS or kind in ("ira", "rollover_ira", "sep", "roth"):
            ask.append(r.get("payer") or "a payer")
            kind = "other"
        out.append({"payer": r.get("payer") or "", "who": who(r) if who(r) in people else "taxpayer", "kind": kind, "amount": amt})
    for pot, kind in (("ira", "ira"), ("pension", "other")):
        if left[pot]:
            out.append({"payer": "", "who": "taxpayer", "kind": kind, "amount": left[pot]})
    if ask:
        open_items.append({"gap_id": "md_pension_types", "question": "For " + ", ".join(ask) + ": is it an employer pension, 401(k), 403(b) or governmental 457(b) plan (qualified), military retirement (military), a pension from work as a police, fire, rescue, corrections or emergency services employee of the U.S., Maryland or a Maryland local government (public_safety), railroad retirement (railroad), a 457(f) plan (nonqualified), or something else, such as an annuity you bought or a foreign pension (other)? At 65, or if you or your spouse is totally disabled, up to $41,200 a person of a qualified plan isn't taxed; Taxman counted it as other, which is taxed."})
    return out


def other_state_part_a(s, L, status, county, c):
    """Form 502CR Part A for one state."""
    A = {"state": s["state"], "A1": L["20"], "A2": min(dollars(s.get("income")), L["20"])}
    A["A3"] = max(0, A["A1"] - A["A2"])
    A["A4"] = state_tax(A["A3"], status, c)
    A["A5"] = L["20a"]
    A["A6"] = min(dollars(s.get("capital_gain")), A["A5"])
    A["A7"] = A["A5"] - A["A6"]
    A["A8"] = dollars(D(A["A7"]) * D(c["capital_gain_tax"]["value"]["rate"]))
    A["A9"] = L["21"] + L["21b"]
    A["A10"] = max(0, A["A9"] - A["A4"] - A["A8"])
    A["A11"], A["A12"] = L["28"], local_tax(A["A3"], status, county, c)
    A["rate"] = None if "brackets" in county else local_rate(A["A3"], status, county)
    A["A13"] = max(0, A["A11"] - A["A12"])
    A["A14"] = A["A10"] + A["A13"]
    A["A15"] = dollars(s.get("tax"))
    A["A16"] = min(A["A14"], A["A15"])
    A["A17"] = min(A["A10"], A["A16"])
    A["A18"] = A["A16"] - A["A17"]
    return A


def run(facts, fed, tax_year=2025, others=None):
    c, local = load_rules(tax_year), load_local(tax_year)
    md = facts.get("maryland") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; V = fed.get("values") or {}
    s1 = FM.get("schedule_1") or {}
    joint = status == "mfj"
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    open_items, oos, notes = [], [], []
    ask = lambda gap, q: open_items.append({"gap_id": gap, "question": q})
    refer = lambda item, why: oos.append({"item": item, "why": why})
    dependent = bool(facts.get("taxpayer_claimed_as_dependent", facts.get("claimed_as_dependent"))) and status == "single"
    if dependent:
        status = "dependent"
    col = column(status)
    yend = f"{tax_year}-12-31"
    ages = {p: SC.age_at(facts[f"{p}_date_of_birth"], yend) if facts.get(f"{p}_date_of_birth") else None for p in people}

    if md.get("residency", "full_year") != "full_year":
        refer("md_part_year_or_nonresident", "Part-year residents (Form 502 with the Maryland income factor, Instruction 26) and nonresidents (Form 505). Not built.")
    if status == "mfs":
        notes.append("Each spouse claims only their own income, deductions, exemption and withholding on a separate Maryland return. Both of you must use the same deduction method.")
    for k, why in (("business_credits", "Form 500CR credits must be claimed on an electronically filed return."),
                   ("other_credits_502cr", "Form 502CR Parts D and F to L (oyster floats, easements, venison, community investment, Endow Maryland, preceptors, independent living, HBCU endowments) and the historic, Section 1341 and catalytic credits."),
                   ("ranger_pension", "The retired ranger pension exclusion (line 10b, Worksheet 13E)."),
                   ("recaptured_credit", "Recapture of a student loan credit (Form 502CR Part DD)."),
                   ("nonresident_sale_withholding", "Tax withheld on a real estate sale (Form MW506NRS, line 42)."),
                   ("net_operating_loss", "Net operating loss adjustments (Form 500DM and Administrative Release 18)."),
                   ("tax_preference_items", "Tax preference items over $10,000 ($20,000 joint) (Form 502TP)."),
                   ("partnerships", "Partnership, S corporation and trust adjustments and credits from a Maryland Schedule K-1 (Forms 510/511, 504).")):
        if md.get(k) or (k == "partnerships" and any(facts.get(x) for x in ("partnerships", "s_corporations", "k1s"))):
            refer(f"md_{k}", why + " Not built.")
    if any(SC.walk(facts, "assets_2025")) and md.get("depreciation_addition") is None:
        refer("md_decoupling", "Assets placed in service in 2025: Maryland doesn't follow bonus depreciation or the higher Section 179 limit, and Form 500DM refigures them. Taxman doesn't; if you have the amount, give it as depreciation_addition (code l) or depreciation_subtraction (code bb).")

    # Where you lived
    county = find_county(md.get("county"), local)
    if not county:
        ask("md_county", "Which Maryland county (or Baltimore City) did you live in on December 31, 2025? The county tax depends on it." + (" Baltimore City and Baltimore County are different places: say which." if "baltimore" in str(md.get("county") or "").lower() else ""))
    town = None
    if county and county["towns"]:
        t = md.get("town")
        if t is None:
            ask("md_town", f"Did you live inside the limits of a city or town in {county['name']} ({', '.join(county['towns'].values())})? The return needs its 4-digit code; if none, answer \"none\".")
        elif _key(t) not in ("", "none", "no"):
            town = find_town(county, t)
            if not town:
                ask("md_town", f"\"{t}\" isn't on the Comptroller's list for {county['name']}. Choose one of: {', '.join(county['towns'].values())}, or \"none\".")
    place = {"county": county["name"] if county else "", "code": (town[0] if town else county["code"]) if county else "", "subdivision": (town[1] if town else county["name"]) if county else ""}
    sc = find_county(md.get("spouse_county"), local)
    if sc and county and sc is not county:
        refer("md_two_counties", f"You lived in {county['name']} and your spouse in {sc['name']}. The Comptroller says to file separate Maryland returns, or to split the county tax by income on a schedule (Instruction 19). Taxman used {county['name']} for both.")

    L = {}
    L["1"] = dollars(F.get("11a", F.get("11b")))
    L["1a"] = dollars(F.get("1z"))
    L["1c"] = dollars(F.get("7a", F.get("7")))
    L["1d"] = dollars(F.get("4b")) + dollars(F.get("5b"))
    invest = dollars(F.get("2a")) + dollars(F.get("2b")) + dollars(F.get("3b")) + max(0, L["1c"])
    L["1e"] = invest > c["investment_income_limit"]["value"]

    # Additions
    exempt = dollars(F.get("2a"))
    if exempt and md.get("tax_exempt_interest_from_maryland") is None:
        ask("md_exempt_interest", f"Of your ${exempt:,} of tax-exempt interest, how much came from Maryland state or local bonds? Maryland taxes the rest.")
    L["2"] = max(0, exempt - dollars(md.get("tax_exempt_interest_from_maryland")))
    pickup = per_person(md.get("state_retirement_pickup"), people)
    L["3"], L["4"] = sum(pickup.values()), dollars(md.get("lump_sum_addition"))
    adds = [{"code": str(a.get("code") or "").lower(), "amount": dollars(a.get("amount"))} for a in md.get("other_additions") or [] if dollars(a.get("amount"))]
    if dollars(md.get("depreciation_addition")):
        adds.append({"code": "l", "amount": dollars(md["depreciation_addition"])})
    L["5"] = sum(a["amount"] for a in adds)
    L["6"] = L["2"] + L["3"] + L["4"] + L["5"]
    L["7"] = L["1"] + L["6"]

    # Subtractions
    L["8"] = dollars(s1.get("1"))
    care = FM.get("form_2441") or {}
    L["9"] = dollars(care.get("6"))
    R = retirement(facts, fed, md, people, ages, open_items)
    tot = lambda p, *ks: sum(r["amount"] for r in R if r["who"] == p and r["kind"] in ks)
    ssb = facts.get("social_security_benefits") or []
    ss = {p: dollars(ssb[i]) if i < len(ssb) else 0 for i, p in enumerate(people)}
    if not any(ss.values()) and dollars(F.get("6a")):
        ss["taxpayer"] = dollars(F["6a"])
        if joint:
            ask("md_social_security_split", f"Of the ${dollars(F['6a']):,} of Social Security, how much was yours and how much your spouse's (box 5 of each SSA-1099)? Each person's benefits reduce their own pension exclusion.")
    benefits = {p: ss[p] + tot(p, "railroad") + per_person(md.get("railroad_benefits_untaxed"), people)[p] for p in people}
    disabled = {p: bool((md.get("totally_disabled") or {}).get(p)) for p in ("taxpayer", "spouse")}
    mr, ps, px = c["military_retirement"]["value"], c["public_safety_retirement"]["value"], c["pension_exclusion"]["value"]
    P = {}
    for p in people:
        age = ages[p] if ages[p] is not None else 0
        u = min(tot(p, "military"), mr["from_55"] if age >= mr["age"] else mr["under_55"])
        v = min(tot(p, "public_safety"), ps["maximum"]) if age >= ps["age"] else 0
        q = tot(p, "qualified", "military", "public_safety") - u - v
        ok = age >= px["age"] or disabled[p] or disabled["spouse" if p == "taxpayer" else "taxpayer"]
        P[p] = {"u": u, "v": v, "qualifying": q, "exclusion": min(q, max(0, px["maximum"] - benefits[p])) if ok else 0}
        if ages[p] is None and R:
            ask(f"md_{p}_birth_date", f"What is {'your' if p == 'taxpayer' else 'your spouse' + chr(39) + 's'} date of birth? The pension subtractions depend on age.")
    L["10a"], L["10b"] = sum(x["exclusion"] for x in P.values()), 0
    rail = sum(tot(p, "railroad") for p in people)
    L["11"] = dollars(F.get("6b")) + rail
    L["12"] = 0
    su, su_by = {}, {p: 0 for p in people}          # Form 502SU, and the part that belongs to one spouse

    def sub(code, amount, person=None):
        amount = dollars(amount)
        if amount > 0:
            su[code] = su.get(code, 0) + amount
            if person in su_by:
                su_by[person] += amount
    for p in people:
        sub("u", P[p]["u"], p); sub("v", P[p]["v"], p)
    sub("ab", sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(md.get("us_obligation_fund_dividends")))
    cap = c["college_savings"]["value"]
    for code, key in (("xa", "prepaid_college_trust"), ("xb", "college_investment_plan"), ("xd", "able_contributions")):
        g = {}
        for i, r in enumerate(md.get(key) or []):
            k = (r.get("contract") or i,) if code == "xa" else (str(r.get("contributor") or "taxpayer").lower(), str(r.get("beneficiary") or "").lower())
            g[k] = g.get(k, 0) + dollars(r.get("amount"))
        sub(code, sum(min(cap, x) for x in g.values()))
        if any(x > cap for x in g.values()):
            notes.append(f"Form 502SU line {code}: only ${cap:,} {'per contract' if code == 'xa' else 'per contributor for each beneficiary'} counts this year; the rest may carry over to later years.")
    sub("yc", md.get("union_dues"))
    sub("bb", md.get("depreciation_subtraction"))
    lim, lim_all = c["subtraction_limits_per_person"]["value"], c["subtraction_limits_per_return"]["value"]
    seen = {}
    for r in md.get("other_subtractions") or []:
        code, p = str(r.get("code") or "").lower(), "spouse" if r.get("person") == "spouse" and joint else "taxpayer"
        if code in ("u", "v", "hh"):
            ask("md_subtraction_code", f"Form 502SU line {code} is figured by Taxman. Enter the pension under forms_1099r with its kind in pension_types instead.")
            continue
        k = (code, p) if code in lim else (code,)
        room = (lim.get(code) or lim_all.get(code) or 10 ** 12) - seen.get(k, 0)
        amt = max(0, min(dollars(r.get("amount")), room))
        seen[k] = seen.get(k, 0) + amt
        sub(code, amt, p if r.get("person") else None)

    # Exemptions, by federal AGI; U.S. interest can win back what the AGI took away (Worksheet 13C, line hh)
    deps, nreg, n65 = [], 0, 0
    raw = facts.get("dependents") or []
    for i, d in enumerate(fed.get("dependents") or []):
        if d.get("dependent") is False:
            continue
        r = raw[i] if i < len(raw) else {}
        dob = r.get("date_of_birth")
        age = SC.age_at(dob, yend) if dob else None
        deps.append({"first": r.get("first_name") or "", "last": r.get("last_name") or "", "ssn": r.get("ssn") or "", "relationship": r.get("relationship") or "", "dob": dob or "", "age": age, "over_65": (age or 0) >= 65})
        nreg += 1; n65 += (age or 0) >= 65
        if not dob:
            ask("md_dependent_birth_date", f"What is {r.get('first_name') or 'each dependent'}'s date of birth? Form 502B needs it.")
    L["nA"] = 0 if dependent else len(people)
    X = {"you_65": (ages["taxpayer"] or 0) >= 65, "sp_65": joint and (ages.get("spouse") or 0) >= 65, "you_blind": bool(facts.get("taxpayer_blind")), "sp_blind": joint and bool(facts.get("spouse_blind"))}
    L["nB"], L["nC"] = sum(X.values()), nreg + n65
    L["nD"] = L["nA"] + L["nB"] + L["nC"]
    each = exemption_each(L["1"], status, c)
    L["A"], L["B"], L["C"] = L["nA"] * each, L["nB"] * c["exemption"]["value"]["age_or_blind"], L["nC"] * each
    L["D"] = L["A"] + L["B"] + L["C"]
    if su.get("ab"):
        sub("hh", (L["nA"] + L["nC"]) * (exemption_each(L["1"] - su["ab"], status, c) - each))
    L["13"] = sum(su.values())

    # Two-income subtraction: each spouse's own wages, self-employment and pensions, the rest in half
    L["14"] = 0
    if joint:
        own = {p: 0 for p in people}
        for w in facts.get("w2s") or []:
            own[who(w)] += dollars(w.get("box1"))
        for ln, key in (("3", "businesses"), ("6", "farms")):        # one owner's business or farm profit is theirs; otherwise it's split
            owners = {who(x) for x in facts.get(key) or []}
            if len(owners) == 1:
                own[owners.pop()] += dollars(s1.get(ln))
        for r in R:
            own[r["who"]] += r["amount"]
        sst = sum(ss.values())
        half = D(L["1"] - dollars(F.get("6b")) - sum(own.values())) / 2
        inc = {}
        for p in people:
            s_tax = D(dollars(F.get("6b"))) * ss[p] / sst if sst else D(0)
            a = D(own[p]) + half + s_tax + pickup[p] + D(L["6"] - L["3"]) / 2
            b = D(L["8"] + L["9"]) / 2 + P[p]["exclusion"] + s_tax + tot(p, "railroad") + su_by[p] + D(L["13"] - sum(su_by.values())) / 2
            inc[p] = dollars(a - b)
        lesser = dollars(md["lower_spouse_maryland_income"]) if md.get("lower_spouse_maryland_income") is not None else min(inc.values())
        L["14"] = max(0, min(c["two_income"]["value"], lesser))
    L["15"] = sum(L[k] for k in ("8", "9", "10a", "10b", "11", "12", "13", "14"))
    L["16"] = L["7"] - L["15"]

    # Deduction
    std = c["standard_deduction"]["value"][status]
    itf = facts.get("itemized_facts") or {}

    def itemized(A):
        sales = bool(itf.get("deduct_sales_tax") or itf.get("use_sales_tax") or A.get("5a_sales_tax"))
        o = {"17a": dollars(A.get("17"))}
        room = max(0, dollars(A.get("5e")) - dollars(A.get("5b")) - dollars(A.get("5c")))
        capv = c["state_tax_addback_cap"]["value"]
        o["17b"] = 0 if sales else min(dollars(A.get("5a")), room, capv["mfs" if status == "mfs" else "all"])
        ph = c["itemized_phaseout"]["value"]
        o["17c"] = dollars(D(max(0, L["1"] - ph["threshold_mfs" if status == "mfs" else "threshold"])) * D(ph["rate"]))
        o["total"] = max(0, o["17a"] - o["17b"] - o["17c"])
        o["limited"] = not sales and o["17b"] < dollars(A.get("5a"))
        return o
    fsa = FM.get("schedule_a")
    it = itemized(fsa) if fsa else None
    use = bool(it) and it["total"] > std
    if it and md.get("itemize") is not None:
        use = bool(md["itemize"])
    if use:
        L.update({k: it[k] for k in ("17a", "17b", "17c")})
        if it["limited"]:
            notes.append(f"Line 17b adds back ${it['17b']:,} of state income tax, not all you paid, because the federal limit on state and local taxes already cut the deduction. Property tax counts first, as in the Comptroller's own example; Maryland accepts any reasonable way of splitting it.")
    L["17"] = it["total"] if use else std
    L["18"] = L["16"] - L["17"]
    L["19"] = L["D"]
    L["20"] = max(0, L["18"] - L["19"])

    # Tax, and the 2% tax on capital gain
    cg = None
    k2 = c["capital_gain_tax"]["value"]
    L["20a"] = 0
    if L["1"] > k2["federal_agi_over"] and L["1c"] > 0:
        ex = md.get("capital_gain_exclusions") or {}
        cg = {"1": L["1c"]}
        for ln, key in (("2", "primary_residence"), ("3", "retirement_plans"), ("4", "livestock"), ("5", "preservation_land"), ("6", "section_179_property"), ("7", "affordable_housing")):
            cg[ln] = dollars(ex.get(key))
        cg["8"] = sum(cg[k] for k in "234567")
        cg["9"] = L["20a"] = max(0, cg["1"] - cg["8"])
        if not md.get("capital_gain_exclusions"):
            ask("md_capital_gain", f"Your federal income is over ${k2['federal_agi_over']:,}, so Maryland adds 2% to your ${L['1c']:,} of capital gain. Did any of it come from selling your main home (for under $1.5 million), property used in a business that could be expensed under Section 179, breeding livestock, or land under a conservation easement? Give the amounts, or answer that there were none.")
    L["21"] = state_tax(L["20"], status, c)
    L["21a"] = 0
    L["21b"] = dollars(D(L["20a"]) * D(k2["rate"]))
    gross = L["21"] + L["21a"] + L["21b"]

    # Earned income credit
    ec = c["earned_income_credit"]["value"]
    feic = dollars(V.get("earned_income_credit", F.get("27a")))
    kids = len(fed.get("schedule_eic") or [])
    married = status in ("mfj", "mfs")
    L["eic_not_federal"] = False
    if not feic and not dependent and status != "mfs" and not L["1e"]:
        known = [a for a in ages.values() if a is not None]
        if not kids and known and min(known) < ec["minimum_age_waived_below"] and not facts.get("claimable_as_qualifying_child_of_another"):
            old = f"{tax_year - 30}-01-01"
            earned = V.get("earned_income", sum(dollars(V.get(k)) for k in ("wages_total", "other_earned_income")) + max(0, dollars(s1.get("3")) + dollars(s1.get("6")) - dollars(s1.get("15"))))
            e = SC.load_module("earned-income-credit", "earned_income_credit").run({"filing_status": status, "agi": L["1"], "earned_income": earned, "investment_income": invest, "qualifying_children_with_ssn": 0,
                "taxpayer_dob": old, "spouse_dob": old, "taxpayer_has_valid_ssn": facts.get("taxpayer_has_valid_ssn", True), "spouse_has_valid_ssn": facts.get("spouse_has_valid_ssn", True)}, tax_year)
            feic = e["gives_lines"]["form_1040.earned_income_credit"]
            L["eic_not_federal"] = bool(feic)
            if feic:
                notes.append(f"Maryland doesn't use the federal minimum age of 25 for the earned income credit without children. Yours is based on the ${feic:,} the federal credit would have been.")
        if facts.get("taxpayer_has_valid_ssn") is False or (joint and facts.get("spouse_has_valid_ssn") is False):
            refer("md_eic_itin", "Maryland gives its earned income credit to people who file with an ITIN and would otherwise qualify for the federal one (Instruction 18). Taxman doesn't figure it; the credit isn't on this return.")
    full = not kids and not married
    L["eic_child"] = bool(kids and feic)
    L["22"] = feic if full else dollars(D(feic) * D(ec["with_child_or_married"]))
    after = max(0, gross - L["22"])
    if full:
        L["44"] = max(0, L["22"] - gross)
    else:
        L["44"] = max(0, dollars(D(feic) * D(ec["refundable_with_child_or_married"])) - gross) if feic and not after else 0

    # Poverty level credit
    wages_se = L["1a"] + max(0, dollars(s1.get("3"))) + max(0, dollars(s1.get("6")))
    pv = c["poverty"]["value"]
    persons = len(people) + len(deps)
    guide = pv["guideline"][min(persons, 8) - 1] + max(0, persons - 8) * pv["each_more"]
    poor = not dependent and max(L["7"], wages_se) < guide and wages_se > 0
    L["23"] = dollars(D(wages_se) * D(pv["rate"])) if poor and after else 0
    if poor and status == "mfs":
        notes.append("If you filed a joint federal return, the poverty level credit uses the joint federal income, and you may not qualify.")
    L["1b"] = dollars(V.get("earned_income", wages_se)) if L["22"] or L["23"] or (poor and county) else 0

    # County tax and its credits
    cty = county or {"rate": "0", "code": "", "name": "", "towns": {}}
    L["28"] = local_tax(L["20"], status, cty, c)
    lr = local_rate(L["20"], status, cty)
    L["local_rate"] = None if "brackets" in cty or not county else lr
    L["29"] = dollars(D(feic) * D(lr) * 10)
    L["30"] = dollars(D(wages_se) * D(lr)) if poor else 0

    # Form 502CR
    CR = {}
    b = c["child_care_credit"]["value"]
    ccol = "joint" if joint else "single"
    if dollars(care.get("11")):
        rate = next((r for top, r in b[ccol] if L["1"] < top), None)
        if rate:
            CR.update({"B1": L["1"], "B2": dollars(care["11"]), "B3": rate}); CR["B4"] = dollars(D(CR["B2"]) * D(rate))
            CR["CC7"] = max(0, CR["B4"] - gross) if L["1"] <= b["refundable_up_to"][ccol] else 0
    tc, teach = c["teacher_credit"]["value"], md.get("teacher_tuition") or {}
    for p, x in (("taxpayer", "a"), ("spouse", "b")):
        t = teach.get(p)
        if t and p in people:
            CR["C2" + x], CR["C3" + x] = dollars(t.get("paid")), dollars(t.get("reimbursed"))
            CR["C4" + x] = max(0, CR["C2" + x] - CR["C3" + x]); CR["C6" + x] = min(tc, CR["C4" + x])
    CR["C7"] = CR.get("C6a", 0) + CR.get("C6b", 0)
    lt, ltc = c["long_term_care_credit"]["value"], []
    for r in md.get("long_term_care_insurance") or []:
        prem = dollars(r.get("premium"))
        if prem and not r.get("claimed_before"):
            ltc.append({**r, "credit": min(prem, lt["up_to_40" if int(r.get("age") or 0) <= 40 else "over_40"])})
    if len(ltc) > 4:
        refer("md_long_term_care_rows", "More than four insured people on Form 502CR Part E: list the rest on a second Form 502CR.")
        ltc = ltc[:4]
    CR["E5"] = sum(r["credit"] for r in ltc)
    sn = c["senior_credit"]["value"]
    over = sum(1 for p in people if (ages[p] or 0) >= sn["age"])
    if over and L["1"] <= sn[col]["limit"]:
        CR["M1"] = sn["joint"]["one_of_two"] if joint and over == 1 else sn[col]["amount"]
    part_a, oc = [], c["other_state_credit"]["value"]
    states = list(md.get("other_states") or [])
    nyr = (others or {}).get("NY") or {}
    ny, NL = nyr.get("ny_tax_for_other_states"), nyr.get("lines") or {}
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        inc = dollars(D(NL.get("36")) * min(D(1), D(NL.get("45")))) if NL.get("36") and NL.get("45") else ny["income"]
        states.append({"state": "NY", "income": inc, "tax": ny["tax"]})
        notes.append(f"Form 502CR Part A uses your New York nonresident return (Form IT-203): ${ny['tax']:,} of tax on ${inc:,}, which is New York taxable income times its income percentage, as the form asks.")
    for s in states:
        s = {**s, "state": str(s.get("state") or "").upper()}
        if s["state"] in oc["none"]:
            notes.append(f"{s['state']} has no income tax on wages, so Maryland gives no credit for it.")
        elif s["state"] in oc["reciprocal_wages"] and not s.get("not_wages"):
            notes.append(f"{s['state']} and Maryland don't tax each other's residents on wages, so there is no credit here for {s['state']} tax on wages: ask {s['state']} for a refund on its nonresident return. If the income wasn't wages, or the tax was a Pennsylvania city's or township's, mark it not_wages.")
        elif dollars(s.get("tax")) and dollars(s.get("income")):
            part_a.append(other_state_part_a(s, L, status, cty, c))
    for w in facts.get("w2s") or []:
        w15 = str(w.get("box15_state") or "").upper()
        if w15 and w15 != "MD" and w15 not in oc["none"] and w15 not in oc["reciprocal_wages"] and w15 not in {s.get("state", "").upper() for s in states} and dollars(w.get("box17_state_tax")):
            ask("md_other_state_wages", f"{w.get('employer') or 'A W-2'} withheld {w15} tax. Prepare the {w15} nonresident return first, then give Taxman the income it taxed and its tax (other_states) for Maryland's credit.")
    CR["AA1"], CR["BB1"] = sum(a["A17"] for a in part_a), sum(a["A18"] for a in part_a)
    CR["AA2"], CR["AA3"], CR["AA5"], CR["AA13"] = CR.get("B4", 0), CR["C7"], CR["E5"], CR.get("M1", 0)
    CR["AA14"] = sum(CR[k] for k in ("AA1", "AA2", "AA3", "AA5", "AA13"))
    sl = dollars(md.get("student_loan_credit_certified"))
    CR["CC1"] = min(sl, c["student_loan_credit"]["value"])
    ct = c["child_tax_credit"]["value"]
    hc = {str(x).strip().lower() for x in md.get("children_with_disability") or []}
    nk = [d for d in deps if d["age"] is not None and (d["age"] < ct["under_age"] or (d["age"] < ct["disabled_under_age"] and {d["first"].lower(), f"{d['first']} {d['last']}".strip().lower()} & hc))]
    CR["CC8"] = 0
    if L["1"] <= ct["federal_agi_limit"]:
        steps = -(-max(0, L["1"] - ct["threshold"]) // ct["step"])
        CR["CC8"] = max(0, ct["amount"] - steps * ct["reduction"]) * len(nk)
        if "children_with_disability" not in md and any(d["age"] is not None and ct["under_age"] <= d["age"] < ct["disabled_under_age"] for d in deps):
            ask("md_child_disability", "Does any child aged 6 to 16 have a disability that needs special education and related services? Maryland's $500 child tax credit covers them too, with a copy of the assessment. Give the names, or an empty list.")
    CR["CC10"] = CR["CC1"] + CR.get("CC7", 0) + CR["CC8"]
    used_cr = bool(CR["AA14"] or CR["BB1"] or CR["CC10"])

    L["24"], L["25"] = CR["AA14"], 0
    L["26"] = L["22"] + L["23"] + L["24"]
    L["27"] = max(0, gross - L["26"])
    if L["24"] and L["26"] > gross and not poor:
        notes.append("Some Form 502CR credits are more than your state tax. They aren't refunded and, for these, don't carry forward.")
    L["31"] = CR["BB1"]
    L["32"] = L["29"] + L["30"] + L["31"]
    L["33"] = max(0, L["28"] - L["32"])
    L["34"] = L["27"] + L["33"]
    gifts = md.get("contributions") or {}
    for ln, k in (("35", "chesapeake_bay"), ("36", "developmental_disabilities"), ("37", "cancer"), ("38", "fair_campaign"), ("39", "veterans")):
        L[ln] = dollars(gifts.get(k))
    L["40"] = L["34"] + sum(L[k] for k in ("35", "36", "37", "38", "39"))

    _, w17, missing = SC.w2_state(facts, "MD")
    if missing:
        ask("md_w2_state_boxes", "What are boxes 15-19 on each W-2 (state, state wages, state tax withheld, local wages, local tax withheld)? Most Maryland employers put the county tax in box 17 with the state's.")
    w19 = sum(dollars(w.get("box19_local_tax")) for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "MD")
    L["41"] = w17 + w19 + dollars(md.get("withholding_1099"))
    L["42"] = 0
    L["43"] = dollars(md.get("estimated_payments")) + dollars(md.get("prior_year_overpayment_applied")) + dollars(md.get("extension_payment"))
    L["45"] = CR["CC10"]
    L["46"] = L["41"] + L["43"] + L["44"] + L["45"]
    L["47"], L["48"] = max(0, L["40"] - L["46"]), max(0, L["46"] - L["40"])
    L["49"] = min(L["48"], dollars(md.get("credit_to_next_year")))
    L["50"] = L["48"] - L["49"]
    L["52"] = L["47"]
    if L["40"] - L["41"] - L["44"] - L["45"] > c["estimated_tax"]["value"]:
        notes.append(f"Your tax after Maryland withholding is over ${c['estimated_tax']['value']:,}. If you didn't pay enough estimated tax during 2025, Maryland may charge interest (Form 502UP); Taxman doesn't figure it and leaves line 51 blank, so the Comptroller will bill you if any is due. For 2025 it waives interest caused only by the new tax rates.")

    # Itemizing for Maryland needs itemizing on the federal return
    if not fsa:
        A = SC.federal_schedule_a(facts, fed, tax_year, [], "md", "Maryland") if itf else None
        alt = itemized(A) if A else None
        if alt and alt["total"] > std:
            t2 = max(0, L["18"] + L["17"] - alt["total"] - L["19"])
            save = L["21"] - state_tax(t2, status, c) + L["28"] - local_tax(t2, status, cty, c)
            if save > 0:
                notes.append(f"Worth comparing: Maryland lets you itemize only if you itemize on the federal return. Your itemized deductions would lower Maryland tax by about ${save:,}, but they are ${max(0, dollars(V.get('deduction')) - dollars(A.get('17'))):,} below your federal standard deduction, so federal tax would go up. To see both, set elect_to_itemize to true and run again.")
        elif not itf and L["34"]:
            notes.append(f"Maryland's standard deduction is small (${std:,}), and you can itemize for Maryland only if you itemize on the federal return too. If you have mortgage interest, property tax, gifts or large medical costs, give them to Taxman (itemized_facts) to see which way costs less overall.")
    f502r = None
    if L["1d"] or any(benefits.values()):
        f502r = {"age": ages, "disabled": disabled, "benefits": benefits, "uv": {p: P[p]["u"] + P[p]["v"] for p in people}, "exclusion": {p: P[p]["exclusion"] for p in people}, "rows": {ln: {p: sum(r["amount"] for r in R if r["who"] == p and KINDS[r["kind"]] == ln) for p in people} for ln in "1234567"}}
        f502r["8"] = sum(sum(x.values()) for x in f502r["rows"].values())
        if rail:
            notes.append("Railroad retirement goes in Part 5 of Form 502R, not Part 4, so its line 8 is less than federal lines 4b and 5b by that amount.")
    return {"skill": SKILL, "tax_year": tax_year, "rules_status": c["status"], "filing_status": status, "lines": L, "place": place, "itemized": use, "exemption_boxes": X, "dependents": deps, "additions": adds, "pensions": R,
            "form_502su": su, "form_502r": f502r, "form_502cg": cg, "form_502cr": CR if used_cr else None, "part_a": part_a, "long_term_care": ltc, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"federal_agi": L["1"], "maryland_agi": L["16"], "deduction": L["17"], "exemptions": L["19"], "taxable_net_income": L["20"], "state_tax": gross, "county": place["county"], "county_tax": L["28"],
                        "credits": gross + L["28"] - L["34"], "total_tax": L["34"], "payments": L["41"] + L["43"], "refundable_credits": L["44"] + L["45"], "refund": L["50"], "amount_owed": L["47"]}}


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, ok in (("Form 502B", r["dependents"]), ("Form 502SU", r["form_502su"]), ("Form 502R", r["form_502r"]), ("Form 502CG", r["form_502cg"]), ("Form 502CR (all four pages)", r["form_502cr"]), ("a copy of each other state's return", r["part_a"])) if ok]
    if r["form_502cr"] and r["form_502cr"].get("CC1"):
        att.append("the Higher Education Commission's certificate for the student loan credit")
    if r["form_502r"] and any(r["form_502r"]["disabled"].values()):
        att.append("the physician's statement of total disability")
    return ["Sign and date page 4" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + " in blue or black ink, and write in the Social Security numbers, your daytime phone number and, for direct deposit, your bank details.",
            "Put your W-2s (and 1099s showing Maryland tax) on the front of Form 502" + (", and after page 4: " + ", ".join(att) if att else "") + ". Don't send a copy of the federal return.",
            "Mail to " + (m["payment"] + f", with a check for ${L['47']:,} payable to Comptroller of Maryland and Form PV on top (your SSN, \"2025\" and \"income tax\" on the check; nothing stapled to Form 502), or pay at marylandcomptroller.gov" if L["47"] else m["refund"]) + "."]
