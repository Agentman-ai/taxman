"""Arizona Form 140 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines", "schedule_a", "charitable", "credits", "form_301", "form_309", "ptc", "summary", "open_items", "out_of_scope", "notes"}

Arizona starts from federal AGI (line 12). It adds other states' bond interest and subtracts 25% of long-term gain on
assets bought after 2011, U.S. interest, part of government pensions, military retirement, Social Security, military pay,
529 contributions and, for 2025, the federal deductions for tips, overtime, car loan interest and seniors. Exemptions,
the standard or itemized deduction, 2.5%, then credits: dependents, family income tax, other states' tax (Form 309),
gifts (Forms 321, 322, 323, 352, summed on Form 301), excise tax and property tax (Form 140PTC).
Amounts and sources: rules/2025/constants.json.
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
SKILL = "az-140"
TYPES = ("government", "military", "railroad", "other")
GIFTS = (("321", "charitable_organizations"), ("322", "public_schools"), ("323", "private_school_tuition"), ("352", "foster_care_organizations"))


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Arizona")


def pct(amount, rate):
    return dollars(D(amount) * D(rate))


def pensions(facts, fed, az, open_items):
    """Taxable pensions by Arizona type: government (U.S. civil service, Arizona state or local), military, railroad, other."""
    given = {str(k).strip().lower(): v for k, v in (az.get("pension_types") or {}).items()}
    left = dollars(fed["lines"].get("5b"))
    out, ask = [], []
    for r in facts.get("forms_1099r") or []:
        if r.get("ira") or r.get("box7_ira_sep_simple"):
            continue
        amt = min(dollars(r.get("box2a_taxable", r.get("box1_gross"))), left)
        if amt <= 0:
            continue
        left -= amt
        kind = given.get(str(r.get("payer") or "").strip().lower())
        if kind not in TYPES:
            ask.append(r.get("payer") or "a payer")
            kind = "other"
        out.append({"payer": r.get("payer") or "", "who": "spouse" if (r.get("owner") or r.get("person")) == "spouse" else "taxpayer", "type": kind, "amount": amt})
    if ask:
        open_items.append({"gap_id": "az_pension_types", "question": "For " + ", ".join(ask) + ": is it a pension from the U.S. government or an Arizona state or local government (government), military retirement (military), railroad retirement (railroad), or anything else (other)? Arizona doesn't tax military and railroad retirement, and leaves out up to $2,500 per person of the government ones."})
    return out


def gain_after_2011(facts, fed, az, c, open_items):
    """Lines 20-23. Only gain on assets known to be bought after December 31, 2011 counts on line 23."""
    F, SD = fed["lines"], (fed.get("forms") or {}).get("schedule_d")
    net = dollars(F.get("7a", F.get("7")))
    if not SD:
        short, long = 0, net
    else:
        short, long = dollars(SD["lines"].get("7")), dollars(SD["lines"].get("15"))
    if long <= 0 or net <= 0:
        return net, short, long, 0
    if az.get("long_term_gain_after_2011") is not None:
        got = dollars(az["long_term_gain_after_2011"])
    else:
        got, seen = 0, dollars(0)
        rows = []
        for v in ((SD or {}).get("totals_only_sales") or [], (SD or {}).get("form_8949") or []):
            stack = [v]
            while stack:
                x = stack.pop()
                if isinstance(x, list):
                    stack += x
                elif isinstance(x, dict):
                    if "date_acquired" in x and "gain" in x:
                        rows.append(x)
                    else:
                        stack += [y for y in x.values() if isinstance(y, (list, dict))]
        for r in rows:
            if r.get("term") != "long":
                continue
            seen += dollars(r["gain"])
            d = str(r.get("date_acquired") or "")
            if d[:4].isdigit() and d > c["long_term_gain_share"]["acquired_after"]:
                got += dollars(r["gain"])
        if long > got and any(str(r.get("date_acquired") or "")[:4].isdigit() is False for r in rows if r.get("term") == "long") or long > seen:
            open_items.append({"gap_id": "az_gain_dates", "question": f"Of your ${long:,} of long-term gain, how much came from assets you can show were bought after December 31, 2011 (for inherited assets, bought by the person who died; for mutual fund distributions, only if the fund gives the dates)? Arizona leaves out 25% of it. Taxman counted ${max(0, got):,}."})
    return net, short, long, max(0, min(got, long, net))


def gift_credits(az, c, joint, half, notes, oos):
    """Forms 321, 322, 323 and 352: this year's credit, the carryover, and the 2025 gifts that can't also be deducted."""
    out = {}
    for form, key in GIFTS:
        rows = [g for g in az.get(key) or [] if dollars(g.get("amount"))]
        carry = {str(k): v for k, v in ((az.get("credit_carryovers") or {}).get(form) or {}).items()}
        if not rows and not carry:
            continue
        y25 = [g for g in rows if not str(g.get("date") or "").startswith("2026")]
        y26 = [g for g in rows if str(g.get("date") or "").startswith("2026")]
        t25, t26 = sum(dollars(g["amount"]) for g in y25), sum(dollars(g["amount"]) for g in y26)
        lim = c["gift_credits"]["value"][form]["joint" if joint or half else "single"]
        cur = min(t25 + t26, lim)
        if half:
            cur = dollars(D(cur) / 2)
        cv = []
        for y in range(2020, 2025):
            r = carry.get(str(y))
            if r:
                o, u = dollars(r.get("original")), dollars(r.get("used"))
                cv.append({"year": y, "original": o, "used": u, "available": max(0, o - u)})
        carried = sum(r["available"] for r in cv)
        deducted25 = sum(dollars(g["amount"]) for g in y25 if not g.get("not_deducted"))
        out[form] = {"rows_2025": y25, "rows_2026": y26, "total_2025": t25, "total_2026": t26, "total": t25 + t26, "limit": lim, "current": cur,
                     "carryover_rows": cv, "carryover": carried, "available": cur + carried, "not_deductible_2025": min(deducted25, cur)}
        if t25 + t26 > lim:
            more = " A gift above the limit to a certified school tuition organization may also count on Form 348, which Taxman doesn't prepare." if form == "323" else ""
            notes.append(f"Form {form}: your gifts of ${t25 + t26:,} are over the ${lim:,} limit, so the credit is ${cur:,}.{more}")
        if len(y25) > 3 or len(y26) > 3:
            oos.append({"item": f"az_form_{form}_continuation", "why": f"More than three gifts in one part of Form {form}: line 4 or 9 holds the total of the rest, and you list them on the Continuation Sheet (page 3 of the form)."})
    return out


def dependent_credit(L, status, c):
    v = c["dependent_credit"]["value"]
    full = L["10a"] * v["under_17"] + L["10b"] * v["age_17_and_over"]
    over = max(0, L["12"] - v["agi_limit"]["joint" if status == "mfj" else "single"])
    if not full or over > v["gone_above"]:
        return 0
    steps = -(-over // v["step"])
    return dollars(D(full) * (1 - D(v["reduction_per_step"]) * steps))


def family_credit(L, status, n_people, n_deps, c):
    v = c["family_credit"]["value"]
    table = v["income_limit"][status]
    income = max(0, L["42"]) + L["38"] + L["39"] + L["40"] + L["41"] + L["13"]
    if income > table[min(n_deps, len(table) - 1)]:
        return 0
    return min(v["maximum"][status], v["per_person"] * n_people)


def property_tax_credit(facts, fed, az, c, status, seniors, open_items, notes):
    """Form 140PTC. Household income leaves out Social Security and railroad retirement; the federal return gives yours."""
    P = az.get("property_tax_credit") or {}
    if P.get("claim") is False or not (seniors or P.get("ssi")):
        return None
    v = c["property_tax_credit"]["value"]
    joint = status == "mfj"
    F, s1 = fed["lines"], (fed.get("forms") or {}).get("schedule_1") or {}
    pay = {"taxpayer": 0, "spouse": 0}
    for w in facts.get("w2s") or []:
        pay["spouse" if w.get("person") == "spouse" else "taxpayer"] += dollars(w.get("box1"))
    pen = {"taxpayer": 0, "spouse": 0}
    for r in facts.get("forms_1099r") or []:
        pen["spouse" if (r.get("owner") or r.get("person")) == "spouse" else "taxpayer"] += dollars(r.get("box2a_taxable", r.get("box1_gross")))
    gain = max(-v["capital_loss_limit"], dollars(F.get("7a", F.get("7"))))
    you = {"a": pay["taxpayer"] + max(0, dollars(F.get("1z")) - pay["taxpayer"] - pay["spouse"]), "b": dollars(F.get("2a")) + dollars(F.get("2b")) + dollars(F.get("3b")),
           "c": dollars(s1.get("3")) + dollars(s1.get("6")), "d": gain, "e": pen["taxpayer"] + max(0, dollars(F.get("4b")) + dollars(F.get("5b")) - pen["taxpayer"] - pen["spouse"]),
           "f": dollars(s1.get("5")), "g": 0, "h": dollars(s1.get("2a")), "i": max(0, dollars(s1.get("9")) + dollars(P.get("other_income")))}
    sp = {k: 0 for k in "abcdefghi"}
    sp["a"], sp["e"] = pay["spouse"] if joint else 0, pen["spouse"] if joint else 0
    oth = {k: dollars((P.get("others_income") or {}).get(k)) for k in "abcdefghi"}
    alone = bool(P.get("lived_alone")) and not joint
    table = v["alone" if alone else "with_others"]
    J = sum(you.values()) + sum(sp.values()) + sum(oth.values())
    if J > v["with_others"][-1][0]:
        return None
    if not P or P.get("own_or_rent") is None or (P.get("property_taxes") is None and P.get("rent_property_taxes") is None):
        open_items.append({"gap_id": "az_property_tax_credit", "question": "You may qualify for Arizona's property tax credit (up to $502). Did you own or rent your home, did you live alone, what income did anyone else in the home have, and how much property tax did you pay in 2025 (renters: the amount on the landlord's Form 201)? Is anyone else in the home claiming it?"})
        return None
    if P.get("lived_alone") is None and not joint:
        open_items.append({"gap_id": "az_lived_alone", "question": "Did you live alone in 2025? If not, what income did the other people in your home have?"})
    if P.get("other_claim_in_household"):
        notes.append("Only one property tax credit is allowed per home, and someone else in yours is claiming it, so Form 140PTC wasn't prepared.")
        return None
    credit = next((amt for top, amt in table if max(0, J) <= top), 0)
    R = {"own": P["own_or_rent"] == "own", "ssi": bool(P.get("ssi")), "alone": alone, "you": you, "spouse": sp, "others": oth, "10": J, "11": credit,
         "12": dollars(P.get("property_taxes")), "13": dollars(P.get("rent_property_taxes"))}
    R["14"] = R["12"] + R["13"]
    R["15"] = min(R["11"], R["14"])
    R["19"] = R["15"]
    return R if R["15"] else None


def run(facts, fed, tax_year=2025, others=None):
    c = load_rules(tax_year)
    az = facts.get("arizona") or {}
    status = facts.get("filing_status", "single")
    status = {"qss": "hoh"}.get(status, status)
    joint, half = status == "mfj", status == "mfs"
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    if az.get("residency", "full_year") != "full_year":
        oos.append({"item": "az_form_140py_140nr", "why": "Part-year residents (Form 140PY) and nonresidents (Form 140NR). Not built."})
    if half:
        oos.append({"item": "az_married_separate", "why": "Arizona is a community property state: a married couple filing separately splits income, deductions and withholding between the two returns. Taxman's figures use only what's on your federal return."})
    for k, why in (("small_business_income_election", "The small business income return (Form 140-SBI)."), ("net_operating_loss", "Arizona net operating loss adjustments."),
                   ("partnerships", "Partnership, S corporation and trust adjustments (Schedules K-1) and the credit for entity-level tax (Form 355)."),
                   ("bonus_depreciation_before_2017", "Assets placed in service before 2017 with bonus depreciation (lines 17 and 26).")):
        if az.get(k) or (k == "partnerships" and any(facts.get(x) for x in ("partnerships", "s_corporations", "k1s"))):
            oos.append({"item": f"az_{k}", "why": why + " Not built."})
    if facts.get("filing_status") == "qss":
        notes.append("Arizona's Form 140 has no surviving spouse status; your return uses head of household. If your spouse died in 2025, file jointly instead.")

    L = {}
    dependent = bool(facts.get("taxpayer_claimed_as_dependent", facts.get("claimed_as_dependent")))
    end = f"{tax_year + 1}-01-01"          # someone born on January 1 counts as a year older on December 31
    seniors = [p for p in people if facts.get(f"{p}_date_of_birth") and SC.age_at(facts[f"{p}_date_of_birth"], end) >= 65]
    L["8"] = 0 if dependent else len(seniors)
    L["9"] = sum(1 for p in people if facts.get(f"{p}_blind"))
    par = {str(x).strip().lower() for x in az.get("qualifying_parents") or []}
    dep10, dep11 = [], []
    raw = facts.get("dependents") or []
    for i, d in enumerate(fed.get("dependents") or []):
        if d.get("dependent") is False:
            continue
        r = raw[i] if i < len(raw) else {}
        nm = " ".join(str(r.get(k) or "") for k in ("first_name", "last_name")).strip()
        row = {"first": r.get("first_name") or "", "last": r.get("last_name") or "", "ssn": r.get("ssn") or "", "relationship": r.get("relationship") or "", "months": r.get("months_lived_with_you")}
        dob = r.get("date_of_birth")
        if nm.lower() in par or str(r.get("first_name") or "").lower() in par:
            dep11.append(row)
            continue
        row["under_17"] = SC.age_at(dob, f"{tax_year}-12-31") < 17 if dob else bool(d.get("child_tax_credit"))
        dep10.append(row)
        if any(w in row["relationship"].lower() for w in ("parent", "mother", "father")) and "qualifying_parents" not in az:
            open_items.append({"gap_id": "az_qualifying_parent", "question": f"Was {nm or 'your parent'} 65 or older, did they live in your home all year, and did you pay more than half of their support and care costs? If so Arizona gives a $10,000 exemption instead of the $25 dependent credit. Give the names in qualifying_parents, or an empty list."})
    L["10a"], L["10b"] = sum(1 for r in dep10 if r["under_17"]), sum(1 for r in dep10 if not r["under_17"])
    L["11a"] = len(dep11)
    L["12"] = dollars(F.get("11b", F.get("11a")))
    L["13"] = 0
    L["14"] = L["12"] - L["13"]
    exempt = dollars(F.get("2a"))
    if exempt and az.get("tax_exempt_interest_from_arizona") is None:
        open_items.append({"gap_id": "az_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Arizona state or local bonds? Arizona taxes the rest."})
    L["15"] = max(0, exempt - dollars(az.get("tax_exempt_interest_from_arizona")))
    L["18"] = dollars(az.get("other_additions")) + dollars(az.get("nonqualified_529_withdrawals"))
    L["19"] = L["14"] + L["15"] + L["18"]
    L["20"], L["21"], L["22"], L["23"] = gain_after_2011(facts, fed, az, c, open_items)
    L["24"] = pct(L["23"], c["long_term_gain_share"]["value"])
    L["28"] = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(az.get("us_obligation_fund_dividends"))
    pens = pensions(facts, fed, az, open_items)
    by = lambda t, p=None: sum(r["amount"] for r in pens if r["type"] == t and p in (None, r["who"]))
    L["29a"] = sum(min(c["government_pension"]["value"], by("government", p)) for p in people)
    L["29b"] = by("military")
    L["30"] = dollars(F.get("6b")) + by("railroad")
    L["31"] = dollars(az.get("american_indian_wages"))
    L["32"] = dollars(az.get("military_pay"))
    cap = c["education_529"]["value"]["joint" if joint else "single"]
    for ln, key in (("34a", "contributions_529"), ("34b", "contributions_529a")):
        tot = {}
        for r in az.get(key) or []:
            b = str(r.get("beneficiary") or "").lower()
            tot[b] = tot.get(b, 0) + dollars(r.get("amount"))
        L[ln] = sum(min(cap, x) for x in tot.values())
    L["34c"] = L["34a"] + L["34b"]
    L["35"] = L["19"] - sum(L[k] for k in ("24", "28", "29a", "29b", "30", "31", "32", "34c"))
    if any(SC.walk(facts, "assets_2025")) or facts.get("properties"):
        notes.append("Arizona asks for all federal depreciation on line 17 and the same depreciation again on line 26. For anything placed in service after 2016 the two are equal, so your tax is the same; Taxman leaves both blank. If you still depreciate something bought before 2017 with bonus depreciation, tell Taxman (bonus_depreciation_before_2017).")

    # Gift credits, then the deduction choice (long-term care premiums only without itemizing)
    G = gift_credits(az, c, joint, half, notes, oos)
    not_deducted = sum(x["not_deductible_2025"] for x in G.values()) + dollars(az.get("gifts_2025_credited_on_2024_return"))
    A = SC.federal_schedule_a(facts, fed, tax_year, oos, "az", "Arizona")
    X = {}
    if A:
        gifts = {"1C": dollars(A.get("11")), "2C": dollars(A.get("12")), "3C": dollars(A.get("13"))}
        S = {"1": dollars(A.get("1")), "2": dollars(A.get("4")), "5": dollars(az.get("mortgage_credit_certificate_interest"))}
        S["3"], S["4"] = max(0, S["1"] - S["2"]), 0
        S["6"] = min(not_deducted, dollars(A.get("14")))
        S["8"] = dollars(az.get("deductions_for_untaxed_income"))
        S["9"], S["10"] = S["3"] + S["5"], S["4"] + S["6"] + S["8"]
        S["11"] = dollars(A.get("17"))
        S["12"], S["14"] = S["9"], S["10"]
        S["13"] = S["11"] + S["12"]
        S["15"] = max(0, S["13"] - S["14"])
        X = S
    else:
        gifts = {"1C": dollars(az.get("charitable_cash")), "2C": dollars(az.get("charitable_noncash")), "3C": 0}
        if gifts["1C"] + gifts["2C"] > L["12"] * D("0.3"):
            oos.append({"item": "az_gift_limits", "why": "Gifts over 30% of your income without a federal Schedule A: give Taxman your itemized amounts (itemized_facts) so the federal limits are applied."})
        if az.get("charitable_cash") is None and az.get("charitable_noncash") is None:
            open_items.append({"gap_id": "az_charity", "question": "How much did you give to charity in 2025, in cash and in goods? With the standard deduction Arizona still deducts 34% of it. Give 0 if none."})
    gifts["4C"] = sum(gifts.values())
    gifts["5C"] = min(not_deducted, gifts["4C"])
    gifts["6C"] = gifts["4C"] - gifts["5C"]
    gifts["7C"] = pct(gifts["6C"], c["charitable_increase"]["value"])
    std = 0 if dependent and az.get("no_standard_deduction") else c["standard_deduction"]["value"][status]
    ltc = dollars(az.get("long_term_care_premiums"))
    itemize = bool(X) and X["15"] > std + gifts["7C"] + ltc
    if az.get("itemize") is not None and X:
        itemize = bool(az["itemize"])
    one = FM.get("schedule_1a") or {}
    sub = {"C": dollars(az.get("federally_taxed_arizona_bond_interest")), "D": min(c["adoption_expenses"]["value"], dollars(az.get("adoption_expenses"))), "M": 0 if itemize else ltc,
           "V": dollars(az.get("other_subtractions")) + sum(dollars(one.get(k)) for k in ("13", "21", "30", "37"))}
    L["36"] = sum(sub.values())
    L["37"] = L["35"] - L["36"]
    E = c["exemptions"]["value"]
    L["38"], L["39"], L["41"] = L["8"] * E["age_65"], L["9"] * E["blind"], L["11a"] * E["parent"]
    L["40E"] = len(az.get("other_exemptions") or [])
    L["40"] = L["40E"] * E["other"]
    L["42"] = max(0, L["37"] - L["38"] - L["39"] - L["40"] - L["41"])
    L["43"], L["44"] = (X["15"], 0) if itemize else (std, gifts["7C"])
    L["45"] = max(0, L["42"] - L["43"] - L["44"])
    L["46"] = pct(L["45"], c["rate"]["value"])
    L["47"], L["48"] = 0, L["46"]
    L["49"] = dependent_credit(L, status, c)
    n_deps = L["10a"] + L["10b"] + L["11a"]
    L["50"] = 0 if dependent else family_credit(L, status, len(people) + n_deps, n_deps, c)
    ex = c["excise_credit"]["value"]
    L["56"] = 0
    if L["12"] <= ex["income_limit"][status] and not dependent and not az.get("sentenced_60_days") and facts.get("taxpayer_has_valid_ssn") is not False:
        L["56"] = min(ex["maximum"], ex["per_person"] * (len(people) + n_deps))
    P = property_tax_credit(facts, fed, az, c, status, seniors, open_items, notes)
    L["57"] = P["19"] if P else 0

    # Form 301: gift credits up to the tax left, then other states' tax on Arizona's tax after every other credit
    room = max(0, L["48"] - L["49"] - L["50"])
    want = sum(x["available"] for x in G.values())
    rows309 = []
    states = list(az.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"], "description": "NEW YORK INCOME"})
        notes.append(f"Form 309 uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    base = max(0, L["48"] - L["49"] - L["50"] - min(want, room) - L["56"] - L["57"])
    az_income = L["42"] + L["38"] + L["39"] + L["40"] + L["41"]
    for s in states:
        code = str(s.get("state") or "").upper()
        if code in c["other_state_credit"]["value"]["none"]:
            notes.append(f"{code}: Arizona gives its residents no credit for this state. If it taxed your income, look for a credit for Arizona's tax on that state's nonresident return.")
            continue
        inc = max(0, min(dollars(s.get("income")), az_income))
        whole = dollars(s.get("total_income_taxed_there", s.get("income")))
        r = {"state": code, "description": s.get("description") or "INCOME TAXED BY BOTH", "2": dollars(s.get("income")), "3": inc, "4": dollars(s.get("income")), "5": inc, "6": inc, "7": base, "8": inc, "9": az_income,
             "12": dollars(s.get("tax")), "13": inc, "14": whole}
        r["10"] = min(D(1), SC.round4(D(inc) / D(az_income))) if az_income else D(0)
        r["15"] = min(D(1), SC.round4(D(inc) / D(whole))) if whole else D(0)
        r["11"], r["16"] = dollars(D(base) * r["10"]), dollars(D(r["12"]) * r["15"])
        r["17"] = min(r["11"], r["16"])
        r["10"], r["15"] = str(r["10"].quantize(D("0.0001"))), str(r["15"].quantize(D("0.0001")))
        rows309.append(r)
    ostc = sum(r["17"] for r in rows309)
    f301 = None
    if G or ostc:
        used, left = {}, room
        used["309"] = min(ostc, left); left -= used["309"]
        for form, _ in GIFTS:
            if form in G:
                used[form] = min(G[form]["available"], left); left -= used[form]
                if G[form]["available"] > used[form]:
                    notes.append(f"Form {form}: ${G[form]['available'] - used[form]:,} of credit is more than this year's tax. Unused credit carries forward for up to five years.")
        f301 = {"26": L["46"], "30": 0, "31": L["46"], "32": L["49"] + L["50"], "33": room, "used": used, "58": sum(used.values()), "60": sum(used.values()),
                "available": {"309": {"a": ostc, "c": ostc}, **{k: {"a": x["current"], "b": x["carryover"], "c": x["available"]} for k, x in G.items()}} if ostc else {k: {"a": x["current"], "b": x["carryover"], "c": x["available"]} for k, x in G.items()}}
        f301["25"] = sum(x["c"] for x in f301["available"].values())
    L["51"] = f301["60"] if f301 else 0
    L["52"] = max(0, L["48"] - L["49"] - L["50"] - L["51"])

    _, w2tax, missing = SC.w2_state(facts, "AZ")
    if missing:
        open_items.append({"gap_id": "az_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    L["53"] = w2tax + dollars(az.get("withholding_1099"))
    L["54a"] = dollars(az.get("estimated_payments")) + dollars(az.get("prior_year_overpayment_applied"))
    L["54c"] = L["54a"]
    L["55"] = dollars(az.get("extension_payment"))
    L["59"] = L["53"] + L["54c"] + L["55"] + L["56"] + L["57"]
    L["60"], L["61"] = max(0, L["52"] - L["59"]), max(0, L["59"] - L["52"])
    L["62"] = min(L["61"], dollars(az.get("credit_to_next_year")))
    L["63"] = L["61"] - L["62"]
    L["79"], L["80"] = L["63"], L["60"]
    if L["60"] and L["37"] > c["estimated_tax_income"]["value"][status]:
        notes.append(f"You owe tax and your Arizona income is over ${c['estimated_tax_income']['value'][status]:,}: if it was in 2024 too, Arizona may add a penalty for not paying during the year (Form 221). Taxman doesn't compute it; the department will bill it.")
    if one and sub["V"] - dollars(az.get("other_subtractions")):
        notes.append(f"Arizona allows the new federal deductions for tips, overtime, car loan interest and seniors for 2025: ${sub['V'] - dollars(az.get('other_subtractions')):,}, on page 6, line V.")
    if itemize != bool(FM.get("schedule_a")):
        notes.append("You itemize for Arizona but not on the federal return." if itemize else "You take the standard deduction for Arizona although the federal return itemizes. It's larger here.")
    return {"skill": SKILL, "tax_year": tax_year, "rules_status": c["status"], "lines": L, "itemized": itemize, "schedule_a": X or None, "federal_schedule_a": A if itemize else None,
            "charitable": gifts if not itemize and gifts["7C"] else None, "other_subtractions": sub, "dependents": dep10, "parents": dep11, "gift_credits": G, "form_309": rows309, "form_301": f301, "ptc": P,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"federal_agi": L["12"], "arizona_agi": L["42"], "deduction": L["43"] + L["44"], "taxable_income": L["45"], "tax": L["46"], "credits": L["49"] + L["50"] + L["51"],
                        "excise_tax_credit": L["56"], "property_tax_credit": L["57"], "payments": L["53"] + L["54c"] + L["55"], "refund": L["63"], "amount_owed": L["60"]}}


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = ["Form 140PTC" + (" with your property tax statement" if r["ptc"]["own"] else " with the landlord's Form 201") if r.get("ptc") else None]
    if r.get("form_301"):
        att.append("Form 301" + "".join(f", {x}" for x in (["309"] if r["form_309"] else []) + list(r["gift_credits"])))
    if r.get("itemized"):
        att += ["the federal Schedule A", "Arizona Schedule A"]
    if r.get("form_309"):
        att.append("a copy of the other state's return")
    att = [a for a in att if a]
    return ["Sign page 2" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + (", sign Form 140PTC page 2," if r.get("ptc") else "") + " and write in the Social Security numbers, occupations and direct deposit details.",
            "Include all six pages of Form 140" + (", then " + ", ".join(att) if att else "") + ", with your W-2s (and 1099-Rs showing Arizona tax withheld) last. Don't staple anything.",
            "Mail to " + (m["payment"] + f" with a check for ${L['80']:,} payable to Arizona Department of Revenue (your SSN and \"2025 Form 140\" on it), or pay at AZTaxes.gov" if L["80"] else m["refund"]) + "."]
