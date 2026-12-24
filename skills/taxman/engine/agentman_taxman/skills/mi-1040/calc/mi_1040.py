"""Michigan Form MI-1040 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines", "schedule_1", "form_4884", "schedule_w", "cr", "summary", "open_items", "out_of_scope", "notes"}

Michigan starts from federal AGI (line 10). Schedule 1 adds other states' bond interest and the federal self-employment
tax deduction, and subtracts U.S. obligation interest, military and railroad retirement, taxable Social Security, state
refunds, 529 contributions and a deduction based on year of birth: the Michigan Standard Deduction, or a retirement
subtraction on Form 4884, whichever is larger. Exemptions, 4.25%, the credit for tax paid to another state, use tax, the
30% earned income credit, the homestead property tax credit (MI-1040CR) and withholding (Schedule W) follow.
Amounts and sources: rules/2025/constants.json.
"""
import importlib.util, json, os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "mi-1040"
TYPES = ("public", "police_fire", "private", "military", "railroad", "not_qualified")


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Michigan")


def school_district(mi, tax_year):
    """(code, name) from the five-digit code or the district name given."""
    table = json.load(open(os.path.join(_HERE, "..", "rules", str(tax_year), "school_districts.json")))["districts"]
    want = str(mi.get("school_district_code") or mi.get("school_district") or "").strip()
    if want.isdigit():
        want = want.zfill(5)
        return (want, table[want]) if want in table else (None, None)
    hits = [(k, v) for k, v in table.items() if want and v.lower() == want.lower()]
    return hits[0] if len(hits) == 1 else (None, None)


def _born(facts, p):
    s = facts.get(f"{p}_date_of_birth")
    return date.fromisoformat(s) if s else None


def _pick(d, joint):
    return d["joint" if joint else "single"]


def _by_person(v, p):
    return bool((v or {}).get(p)) if isinstance(v, dict) else False


def classify_pensions(facts, fed, mi, ask, open_items):
    """Each 1099-R's taxable amount with its Michigan type: public (State of Michigan, Michigan local or federal civil
    service), police_fire (public, line 6a), private, military, railroad, or not_qualified. An IRA paid after 59 1/2
    (code 7) is private. Others are asked about; until answered, a normal distribution (code 7) counts as private and
    every other code as not qualified."""
    given = {str(k).strip().lower(): v for k, v in (mi.get("pension_types") or {}).items()}
    left = dollars(fed["lines"].get("4b")) + dollars(fed["lines"].get("5b"))
    rows, unknown = [], []
    for r in facts.get("forms_1099r") or []:
        amt = min(dollars(r.get("box2a_taxable", r.get("box1_gross"))), left)
        if amt <= 0:
            continue
        left -= amt
        codes = str(r.get("box7_codes") or "").upper()
        kind = given.get(str(r.get("payer") or "").strip().lower())
        if kind not in TYPES:
            normal = "7" in codes
            kind = "private" if normal else "not_qualified"
            if not (normal and r.get("ira_sep_simple")) and "1" not in codes:
                unknown.append(r.get("payer") or "a 1099-R")
        rows.append({"payer": r.get("payer") or "", "ein": r.get("payer_ein") or r.get("ein") or "", "code": codes, "amount": amt, "type": kind,
                     "owner": "spouse" if r.get("owner") == "spouse" else "taxpayer"})
    if unknown and ask:
        open_items.append({"gap_id": "mi_pension_types", "question": "For Michigan's retirement subtraction, what kind of plan is each of these: " + ", ".join(unknown) +
                           "? Answer public (State of Michigan, a Michigan local government or school, or federal civil service), police_fire (Michigan police, fire or county corrections), private "
                           "(an employer pension, a 401(k) or 403(b) with employer contributions, or an IRA after 59 1/2), military, railroad, or not_qualified (a 457 plan, the Thrift Savings Plan, "
                           "a 401(k) or 403(b) with only your own unmatched contributions, or money taken before you could retire under the plan)."})
    return rows


def senior_deduction(facts, mi, c, joint, pens, line11, active, taxable_ss, personal, investment):
    """Schedule 1 lines 24-28 and Form 4884, by the book's "Which Section of Form 4884 Should I Complete?". The key person
    is the older spouse on a joint return. Works out every option the book allows and keeps the largest."""
    R = c["retirement"]["value"]
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    dob = {p: _born(facts, p) for p in people}
    out = {"25": 0, "26": 0, "27": 0, "28": 0, "form_4884": None, "options": {}, "24": {}}
    if not dob["taxpayer"]:
        return out
    key = min(d for d in dob.values() if d)
    iso = lambda k: date.fromisoformat(R[k])
    exempt = {p: _by_person(mi.get("ssa_exempt_pension"), p) for p in people}
    retired13 = {p: exempt[p] and _by_person(mi.get("retired_by_2013"), p) for p in people}
    age62 = iso("born_before_section_a") <= key <= iso("reached_62_born_through")
    boxC = {p: exempt[p] and (age62 or retired13[p]) for p in people}
    boxD = {p: retired13[p] and dob[p] and dob[p].year > 1952 for p in people}
    out["24"] = {"C": boxC, "D": boxD}
    lim = _pick(R["private_limit"], joint)
    pub = sum(r["amount"] for r in pens if r["type"] in ("public", "police_fire"))
    priv = sum(r["amount"] for r in pens if r["type"] == "private")
    fire = any(r["type"] == "police_fire" for r in pens)
    qualified = pub + priv
    std = _pick(R["standard_deduction"], joint)
    O = {}

    def section_a():
        l11 = max(0, lim - line11)
        l13 = max(0, l11 - pub)
        l15 = min(l13, priv)
        return {"9": lim, "10": line11, "11": l11, "12": pub, "13": l13, "14": priv, "15": l15, "16": pub + l15}

    def capped(cap):
        return min(pub + min(max(0, lim - line11 - pub), priv), cap)

    n_c = sum(boxC.values())
    if key < iso("born_before_section_a"):
        if qualified:
            O["A"] = section_a()["16"]
    else:
        if key <= iso("reached_67_born_through"):           # Worksheet 2
            tier2 = key <= iso("tier_2_born_through")
            n = n_c if tier2 else sum(1 for p in people if boxC[p] and boxD[p])
            w7 = max(0, std + R["ssa_exempt_each"] * n - active - line11)
            if tier2 or n:
                O["25"] = w7
            else:
                O["26"] = max(0, w7 - taxable_ss - personal)
        if qualified:
            if fire:
                O["A"] = section_a()["16"]
            else:
                if key < iso("section_d_born_before"):
                    O["D"] = min(dollars(D(max(0, lim - line11)) * D(R["section_d_share"])), qualified)
                if key > iso("reached_67_born_through") and any(exempt.values()):
                    if any(retired13.values()):
                        O["B"] = capped(std + R["ssa_exempt_each"] * n_c)
                    elif n_c:
                        O["C"] = capped(R["ssa_exempt_each"] * n_c)
    out["options"] = dict(O)
    best = max(O, key=lambda k: (O[k], k in "ABCD")) if O else None
    if best and O[best]:
        if best in ("25", "26"):
            out[best] = O[best]
        else:
            out["27"] = O[best]
            f = {"section": best, "police_fire": fire, "rows": [r for r in pens if r["type"] in ("public", "police_fire", "private")],
                 "box_6b": best == "B" and key > iso("reached_67_born_through")}
            if best == "A":
                f.update(section_a())
            else:
                f[{"B": "17", "C": "18", "D": "19"}[best]] = O[best]
            out["form_4884"] = f
    if key < iso("born_before_section_a"):
        out["28"] = min(max(0, _pick(R["senior_investment_limit"], joint) - line11 - out["27"]), max(0, investment))
    return out


def use_tax(mi, agi, c):
    """Worksheet 1: an amount; "table"; or purchases {"small": total of items under $1,000, "large": total of items of $1,000 or more}."""
    u = c["use_tax"]["value"]
    given, buys = mi.get("use_tax"), mi.get("untaxed_purchases")
    if given is None and buys is None:
        return None
    large = D((buys or {}).get("large")) * D(u["rate"]) if isinstance(buys, dict) else D(0)
    if given == "table":
        base = next((t for top, t in u["table"] if agi <= top), None)
        return dollars((D(agi) * D(u["above_rate"]) if base is None else D(base)) + large)
    if given is not None:
        return dollars(given)
    small = D((buys or {}).get("small")) if isinstance(buys, dict) else D(buys)
    return dollars(small * D(u["rate"]) + large)


def property_tax_credit(facts, fed, mi, c, status, dependent, open_items, oos, notes):
    """MI-1040CR. Household resources count taxable and nontaxable income; losses from business and rentals don't reduce them."""
    P = c["property_tax_credit"]["value"]
    H = mi.get("homestead")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    M = mi.get("household") or {}
    e = (FM.get("schedule_e") or {}).get("lines") or {}
    rents = dollars(e.get("26")) + dollars(e.get("40"))
    joint = status == "mfj"
    R = {}
    R["14"] = dollars(F.get("1z"))
    R["15"] = dollars(F.get("2a")) + dollars(F.get("2b")) + dollars(F.get("3b"))
    R["16"] = max(0, g("3") + g("4") + g("6") + g("5") - rents)
    R["17"] = max(0, rents)
    R["18"] = dollars(F.get("4b")) + dollars(F.get("5b"))
    R["19"] = dollars(F.get("7a", F.get("7"))) + dollars(M.get("excluded_home_sale_gain"))
    R["20"] = max(0, g("2a") + g("9") - g("8a") - min(P["small_gift_or_prize"], g("8b")))
    ss = sum(dollars(x.get("box5_net_benefits", x.get("net_benefits"))) if isinstance(x, dict) else dollars(x) for x in facts.get("social_security_benefits") or [])
    R["21"] = max(0, ss - dollars(M.get("medicare_premiums_withheld"))) + dollars(M.get("ssi"))
    R["22"] = dollars(M.get("child_support_and_foster_care"))
    R["23"] = g("7")
    R["24"] = max(0, dollars(M.get("gifts_and_expenses_paid_for_you")) - P["small_gift_or_prize"])
    R["25"] = dollars(M.get("other_nontaxable_income"))
    R["26"] = dollars(M.get("workers_comp_and_va_disability"))
    R["27"] = dollars(M.get("mdhhs_benefits"))
    R["28"] = sum(R[str(k)] for k in range(14, 28))
    R["29"] = R["28"]
    R["30"] = dollars(F.get("10"))
    R["31"] = dollars(M.get("health_insurance_premiums"))
    R["32"] = R["30"] + R["31"]
    R["33"] = max(0, R["29"] - R["32"])
    if H is None:
        if R["33"] <= P["resources_limit"] and not dependent:
            open_items.append({"gap_id": "mi_homestead", "question": f"Michigan's homestead property tax credit can be worth up to ${P['maximum']:,}. Did you own or rent your Michigan home in 2025? Owners: its 2025 taxable value and the property taxes "
                               "levied for 2025. Renters: each address, the landlord's name and address, the months and the monthly rent. (Or say you don't want to claim it.)"})
        return None
    if H.get("claim") is False:
        return None
    for k, why in (("moved", "Homeowners who moved during 2025 (Part 3, prorated taxes)."), ("facility", "Subsidized, service fee, cooperative, nursing or other special housing (Part 5)."),
                   ("farmland", "A homestead with unoccupied farmland (line 8).")):
        if H.get(k):
            oos.append({"item": f"mi_property_tax_credit_{k}", "why": why + " Not built: file MI-1040CR yourself or see michigan.gov/iit."})
            return None
    if status == "mfs" or dependent:
        oos.append({"item": "mi_property_tax_credit_separate", "why": "The homestead property tax credit on a separate return (Form 5049) or for someone claimed as a dependent. Not built."})
        return None
    if not any(k in M for k in ("child_support_and_foster_care", "gifts_and_expenses_paid_for_you", "other_nontaxable_income", "workers_comp_and_va_disability", "mdhhs_benefits", "ssi", "none")):
        open_items.append({"gap_id": "mi_household_resources", "question": "For the property tax credit Michigan also counts money that isn't taxed. In 2025, did your household receive child support, gifts or bills paid for you (over $300), workers' compensation or VA disability, "
                           "SSI, state assistance, or other untaxed income? And how much did you pay for health insurance yourselves (not through payroll)?"})
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    senior = any((_born(facts, p) or date.max) <= date.fromisoformat(P["born_through_65"]) for p in people)
    disabled = any(facts.get(f"{p}_blind") or _by_person(mi.get("disabled"), p) for p in people)
    R["5a"], R["5b"] = senior, disabled
    tv = dollars(H.get("taxable_value"))
    R["9"] = tv
    R["10"] = dollars(H.get("property_taxes")) if tv <= P["taxable_value_limit"] else 0
    if tv > P["taxable_value_limit"]:
        notes.append(f"Your home's taxable value (${tv:,}) is over ${P['taxable_value_limit']:,}, so its property taxes don't qualify for the Michigan property tax credit.")
    rows = [{**r, "total": dollars(D(r.get("months")) * D(r.get("monthly_rent")))} for r in H.get("rentals") or []]
    R["rentals"] = rows
    if len(rows) > 2:
        notes.append(f"You rented {len(rows)} homes: line 52 has room for two. Attach a sheet listing the others in the same columns.")
    R["11"] = sum(r["total"] for r in rows)
    R["12"] = dollars(D(R["11"]) * D(P["rent_share"]))
    R["13"] = R["10"] + R["12"]
    if not R["13"]:
        return None
    if R["33"] > P["resources_limit"]:
        notes.append(f"Your household resources (${R['33']:,}) are over ${P['resources_limit']:,}, so there is no Michigan property tax credit.")
        return None
    rate = D(P["threshold_rate"])
    if senior or disabled:
        rate = next((D(r) for top, r in P["senior_or_disabled_rates"] if R["33"] <= top), rate)
    R["34"] = dollars(D(R["33"]) * rate)
    R["35"] = max(0, R["13"] - R["34"])
    cap = P["maximum"]
    if disabled:
        R["39"] = min(cap, R["35"]); base = R["39"]
    elif senior:
        R["36"] = R["35"]
        R["37"] = next(p for top, p in P["senior_table"] if R["33"] <= top)
        R["38"] = min(cap, dollars(D(R["36"]) * R["37"] / 100)); base = R["38"]
    else:
        R["40"] = R["35"]
        R["41"] = min(cap, dollars(D(R["40"]) * D(P["general_share"]))); base = R["41"]
    if R["27"] and R["33"]:
        share = (D(max(0, R["33"] - R["27"])) / D(R["33"])).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)   # Worksheet 4
        base = dollars(D(base) * share)
    R["42"] = base
    R["43"] = next(p for top, p in P["phase_out_table"] if R["33"] <= top)
    R["44"] = dollars(D(R["42"]) * R["43"] / 100)
    if senior and R["11"]:                                                                                       # Worksheet 5
        rent = R["11"]
        if len(rows) > 1:                                          # moved between rentals: the previous home's final monthly rent x 12, if less
            rent = min(rent, dollars(D(rows[-2].get("monthly_rent")) * 12))
        alt = max(0, rent - dollars(D(R["33"]) * D(P["senior_renter_share"])))
        if min(cap, alt) > R["44"]:
            R["worksheet_5"] = {"A": R["44"], "B": rent, "C": dollars(D(R["33"]) * D(P["senior_renter_share"])), "D": alt}
            R["44"] = min(cap, alt)
            notes.append("The property tax credit uses the alternate credit for renters 65 or older (Worksheet 5), which is larger.")
    if any(facts.get(f"{p}_blind") for p in people) and tv:
        notes.append("Blind homeowners can use Form MI-1040CR-2 instead when it gives a larger credit. Taxman prepares only the MI-1040CR.")
    return R if R["44"] else None


def other_state_credit(mi, L, others, c, open_items, notes):
    """Line 18: for each government unit, the lesser of its tax and Michigan's tax times the whole percent of income
    subject to Michigan tax (line 14) that it also taxed, as in the book's example (page 11)."""
    states = list(mi.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "NY", "income": ny["income"], "tax": ny["tax"]})
        notes.append(f"Line 18 uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax.")
    rows = []
    for s in states:
        if str(s.get("state")).upper() in c["reciprocal_states"]["value"] and not s.get("local") and not s.get("not_wages"):
            notes.append(f"{s['state']}: Michigan has a reciprocal agreement, so {s['state']} shouldn't tax your wages. Ask {s['state']} for a refund instead of taking a Michigan credit.")
            continue
        inc, tax = dollars(s.get("income")), dollars(s.get("tax"))
        pct = min(100, dollars(D(inc) * 100 / D(L["14"]))) if L["14"] else 0
        rows.append({"state": s.get("state"), "income": inc, "tax": tax, "percent": pct, "credit": min(tax, dollars(D(L["17"]) * pct / 100))})
    return rows


def run(facts, fed, tax_year=2025, others=None):
    c = load_rules(tax_year)
    mi = facts.get("michigan") or {}
    status = facts.get("filing_status", "single")
    joint = status == "mfj"
    people = ["taxpayer", "spouse"] if joint else ["taxpayer"]
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    if mi.get("residency", "full_year") != "full_year":
        oos.append({"item": "mi_schedule_nr", "why": "Part-year residents and nonresidents (Schedule NR). Not built."})
    for k, why in (("partnerships", "Partnership or S corporation income: Michigan apportionment and the flow-through entity tax credit (Schedule FTE, MI-1040H)."),
                   ("net_operating_loss", "Net operating losses (Form 5674)."), ("deceased_spouse_benefits", "Retirement benefits or a subtraction based on a deceased spouse (Form 4884 Part 2)."),
                   ("renaissance_zone", "The Renaissance Zone deduction (line 15).")):
        if facts.get(k) or mi.get(k):
            oos.append({"item": f"mi_{k}", "why": why + " Not built."})
    if any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "mi_decoupling", "why": "Assets placed in service in 2025: Public Act 24 of 2025 has Michigan recompute bonus depreciation and Section 179 under the law in effect on December 31, 2024 (Schedule 1 lines 8 and 23). Not built."})

    L, S = {}, {}
    # Line 9: exemptions
    X = c["exemptions"]["value"]
    dependent = bool(facts.get("taxpayer_claimed_as_dependent", facts.get("claimed_as_dependent")))
    deps = [d for d in fed.get("dependents") or [] if d.get("dependent") is not False]
    L["9a_n"] = 0 if dependent else len(people) + len(deps)
    L["9b_n"] = sum(1 for p in people if facts.get(f"{p}_blind") or _by_person(mi.get("disabled"), p)) + int(mi.get("disabled_dependents") or 0)
    L["9c_n"], L["9d_n"] = int(mi.get("disabled_veterans") or 0), int(mi.get("stillbirth_certificates") or 0)
    L["9a"], L["9b"] = L["9a_n"] * X["personal"], L["9b_n"] * X["special"]
    L["9c"], L["9d"] = L["9c_n"] * X["disabled_veteran"], L["9d_n"] * X["stillbirth"]
    L["9e"] = X["claimed_as_dependent"] if dependent else 0
    L["9f"] = sum(L[k] for k in ("9a", "9b", "9c", "9d", "9e"))
    L["10"] = dollars(F.get("11b", F.get("11a")))

    # Schedule 1 additions
    exempt = dollars(F.get("2a"))
    if exempt and mi.get("tax_exempt_interest_from_michigan") is None:
        open_items.append({"gap_id": "mi_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Michigan state or local bonds? Michigan taxes the rest."})
    S["1"] = max(0, exempt - dollars(mi.get("tax_exempt_interest_from_michigan")))
    S["2"] = g("15")
    S["4"] = dollars(mi.get("out_of_state_losses"))
    S["8"] = dollars(mi.get("other_additions"))
    S["9"] = S["1"] + S["2"] + S["4"] + S["8"]
    # Subtractions
    treasury = sum(dollars(i.get("box3_treasury_interest")) for i in facts.get("interest") or []) + dollars(mi.get("us_obligation_fund_dividends"))
    S["10"] = treasury
    key = min([d for d in (_born(facts, p) for p in people) if d] or [date.max])
    pens = classify_pensions(facts, fed, mi, key < date.fromisoformat(c["retirement"]["value"]["section_d_born_before"]) or any(_by_person(mi.get("ssa_exempt_pension"), p) for p in people), open_items)
    tier1 = min(dollars(mi.get("railroad_tier_1_taxable")), dollars(F.get("6b")))
    S["11"] = sum(r["amount"] for r in pens if r["type"] in ("military", "railroad")) + tier1
    R67 = c["retirement"]["value"]
    if any(r["type"] == "public" for r in pens) and mi.get("ssa_exempt_pension") is None and key <= date.fromisoformat(R67["reached_62_born_through"]):
        open_items.append({"gap_id": "mi_ssa_exempt", "question": f"Is any of your government pension from a job that didn't pay into Social Security? Say which of you (it can add ${R67['ssa_exempt_each']:,} to the Michigan deduction), and whether you had retired from it by January 1, 2013."})
    active = dollars(mi.get("active_duty_pay"))
    ss = dollars(F.get("6b")) - tier1
    S["13"] = dollars(mi.get("out_of_state_income"))
    if (FM.get("schedule_e") or {}).get("part_i") and mi.get("out_of_state_income") is None and mi.get("out_of_state_losses") is None:
        open_items.append({"gap_id": "mi_rental_location", "question": "Is any of your rental property outside Michigan? Give the net income (out_of_state_income) or net loss (out_of_state_losses) from it, or 0. Michigan doesn't tax rent from property in other states."})
    S["14"] = ss + active
    S["16"] = g("1")
    lim = _pick(c["mesp_limits"]["value"], joint)
    S["17"] = min(lim, dollars(mi.get("mesp_contributions"))) + min(lim, dollars(mi.get("miable_contributions")))
    S["18"] = dollars(mi.get("met_contract_payments"))
    A = FM.get("schedule_a") or {}
    S["23"] = min(dollars(mi.get("wagering_losses_deducted")), dollars(A.get("16"))) + dollars(mi.get("other_subtractions"))
    investment = dollars(F.get("2b")) + dollars(F.get("3b")) + max(0, dollars(F.get("7a", F.get("7")))) - treasury
    sd = senior_deduction(facts, mi, c, joint, pens, S["11"], active, ss, L["9a"] + L["9d"], investment)
    for k in ("25", "26", "27", "28"):
        S[k] = sd[k]
    S["29"] = sum(S[k] for k in ("10", "11", "13", "14", "16", "17", "18", "23", "25", "26", "27", "28"))
    S["31"] = S["29"]

    L["11"], L["12"] = S["9"], L["10"] + S["9"]
    L["13"] = S["31"]
    L["14"] = max(0, L["12"] - L["13"])
    L["15"] = L["9f"]
    L["16"] = max(0, L["14"] - L["15"])
    L["17"] = dollars(D(L["16"]) * D(c["rate"]["value"]))
    credits = other_state_credit(mi, L, others, c, open_items, notes)
    L["18a"], L["18b"] = sum(r["tax"] for r in credits), min(L["17"], sum(r["credit"] for r in credits))
    L["21"] = max(0, L["17"] - L["18b"])
    L["22"] = 0
    ut = use_tax(mi, L["10"], c)
    if ut is None:
        open_items.append({"gap_id": "mi_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying Michigan's 6% sales tax? Give the total of items under $1,000 and of items of $1,000 or more, or the use tax owed, or \"table\" to use Michigan's estimate, or 0."})
    L["24"] = ut or 0
    L["25"] = L["21"] + L["22"] + L["24"]
    CR = property_tax_credit(facts, fed, mi, c, status, dependent, open_items, oos, notes)
    L["26"] = CR["44"] if CR else 0
    L["28a"] = dollars((fed.get("values") or {}).get("earned_income_credit"))
    L["28b"] = dollars(D(L["28a"]) * D(c["eitc_rate"]["value"]))

    # Schedule W
    W = {"t1": [], "t2": []}
    for w in facts.get("w2s") or []:
        if str(w.get("box15_state") or "").upper() == "MI" and dollars(w.get("box17_state_tax")):
            W["t1"].append({"who": "spouse" if w.get("person") == "spouse" else "taxpayer", "ein": w.get("ein") or "", "name": w.get("employer") or "", "amount": dollars(w.get("box1")), "tax": dollars(w["box17_state_tax"])})
    if any(not w.get("box15_state") for w in facts.get("w2s") or []):
        open_items.append({"gap_id": "mi_w2_state_boxes", "question": "What are boxes 15-17 on each W-2 (state, state wages, state tax withheld)?"})
    w1099 = mi.get("withholding_1099")
    for r in (w1099 if isinstance(w1099, list) else [{"payer": "FORMS 1099", "withheld": w1099}] if w1099 else []):
        W["t2"].append({"who": "spouse" if r.get("owner") == "spouse" else "taxpayer", "ein": r.get("ein") or "", "name": r.get("payer") or "", "amount": dollars(r.get("taxable")), "tax": dollars(r.get("withheld"))})
    listed = {r["name"].strip().lower() for r in W["t2"]}
    for r in pens:                            # military and railroad retirement is listed even without withholding
        if r["type"] in ("military", "railroad") and r["payer"].strip().lower() not in listed:
            W["t2"].append({"who": r["owner"], "ein": r["ein"], "name": r["payer"], "amount": r["amount"], "tax": 0})
    W["4"], W["5"] = sum(r["tax"] for r in W["t1"]), sum(r["tax"] for r in W["t2"])
    W["6"] = W["4"] + W["5"]
    L["31"] = W["6"]
    L["32"] = dollars(mi.get("estimated_payments")) + dollars(mi.get("extension_payment")) + dollars(mi.get("prior_year_credit_forward"))
    L["34"] = L["26"] + L["28b"] + L["31"] + L["32"]
    L["36"] = max(0, L["25"] - L["34"])
    L["37"] = max(0, L["34"] - L["25"])
    L["38"] = min(L["37"], dollars(mi.get("credit_to_next_year")))
    L["39"] = L["37"] - L["38"]
    L["40"] = bool(facts.get("digital_assets"))
    code, name = school_district(mi, tax_year)
    L["school_district"] = code
    if not code:
        open_items.append({"gap_id": "mi_school_district", "question": "Which Michigan public school district did you live in on December 31, 2025 (its name or five-digit code)?"})
    if L["36"] > c["estimated_tax_threshold"]["value"]:
        notes.append(f"You owe more than ${c['estimated_tax_threshold']['value']}: Michigan may add a penalty for not paying during the year (Form MI-2210). Taxman doesn't compute it; Treasury will bill it.")
    if "detroit" in str((facts.get("address") or {}).get("city") or "").lower() or code == "82010":
        notes.append("If you lived or worked in Detroit, you also file a City of Detroit return. Other Michigan cities with an income tax have their own returns. Taxman doesn't prepare them.")
    if sd["options"] and len(sd["options"]) > 1:
        label = {"25": "Tier 2 Michigan Standard Deduction", "26": "Tier 3 Michigan Standard Deduction", "A": "Form 4884 Section A", "B": "Form 4884 Section B", "C": "Form 4884 Section C", "D": "Form 4884 Section D"}
        notes.append("Deduction based on year of birth, the largest is used: " + ", ".join(f"{label[k]} ${v:,}" for k, v in sd["options"].items()) + ".")
    if sd["form_4884"] and len(sd["form_4884"]["rows"]) > 8:
        oos.append({"item": "mi_form_4973", "why": "More than eight retirement payers: list the rest on Form 4973 and check the box under line 8 of Form 4884. Not built."})
    has_s1 = bool(S["9"] or S["31"])
    return {"skill": SKILL, "tax_year": tax_year, "rules_status": c["status"], "lines": L, "schedule_1": S if has_s1 else None, "box_24": sd["24"],
            "form_4884": sd["form_4884"], "schedule_w": W if W["t1"] or W["t2"] else None, "cr": CR, "other_state_credits": credits, "school_district_name": name,
            "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"federal_agi": L["10"], "income_subject_to_tax": L["14"], "exemptions": L["15"], "taxable_income": L["16"], "tax": L["17"],
                        "credit_for_other_states": L["18b"], "use_tax": L["24"], "property_tax_credit": L["26"], "earned_income_credit": L["28b"],
                        "payments": L["31"] + L["32"], "refund": L["39"], "amount_owed": L["36"]}}


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    att = [n for n, k in (("Schedule 1", "schedule_1"), ("Form 4884", "form_4884"), ("MI-1040CR", "cr"), ("Schedule W (not your W-2s)", "schedule_w"),
                          ("a copy of the other state's return", "other_state_credits")) if r.get(k)]
    out = ["Sign page 3" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + (", sign the MI-1040CR too," if r.get("cr") else "") +
           " and write in the Social Security numbers and direct deposit details.",
           "Include all three pages of the MI-1040" + (", " + ", ".join(att) if att else "") + ", and copies of the federal schedules you filed (Schedules 1, 2, 3, A, C, D, E and F, and B if over $5,000).",
           "Mail to " + (m["payment"] + f" with a check for ${L['36']:,} payable to State of Michigan (last four digits of your SSN and \"2025 income tax\" on it), or pay at michigan.gov/iit" if L["36"] else m["refund"]) + "."]
    return out
