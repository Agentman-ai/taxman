"""Pennsylvania Form PA-40 (full-year resident), tax year 2025.

run(facts, fed, tax_year, others) -> {"lines": {...}, "summary": {...}, "open_items": [...], "out_of_scope": [...], "notes": [...]}

Pennsylvania taxes eight classes of income at 3.07%, with no standard deduction or exemptions. A loss in one class
can't reduce another, and one spouse's loss can't reduce the other's income in the same class (PA-40 IN, Lines 4-6
and 9). Each class here is built from the federal facts with Pennsylvania's own rules:
  - compensation: W-2 box 16 for Pennsylvania W-2s (box 5 for other states' W-2s, to confirm), plus early retirement
    distributions above the contributions already taxed;
  - interest and dividends: federal amounts less U.S. and Pennsylvania obligations, plus other states' bond interest
    and mutual fund capital gain distributions (Schedules A and B);
  - gains: every sale on its own, without the federal wash-sale rule or loss limit (Schedule D);
  - rents: each property's net before passive-loss limits (Schedule E);
  - gambling: winnings less the cost of wagers (Schedule T).
Then Schedule O deductions, the tax, the resident credit for tax paid to another state (Schedule G-L, taking New
York's figures from a New York nonresident return when there is one), Tax Forgiveness (Schedule SP), the child and
dependent care credit (Schedule DC), use tax, payments. Amounts and their sources are in rules/2025/constants.json.
"""
import importlib.util, os
from datetime import date
from decimal import Decimal

_HERE = os.path.dirname(os.path.abspath(__file__))


def _common():
    spec = importlib.util.spec_from_file_location("state_common", os.path.join(_HERE, "..", "..", "state-returns", "calc", "state_common.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _common()
D, dollars = SC.D, SC.dollars
SKILL = "pa-40"
PEOPLE = ("taxpayer", "spouse")
CHILD = {"son", "daughter", "child", "stepson", "stepdaughter", "stepchild", "foster child", "grandson", "granddaughter", "grandchild", "adopted child"}


def load_rules(tax_year):
    return SC.load_rules(SKILL, tax_year, "constants.json", label="Pennsylvania")


def _who(x, default="taxpayer"):
    o = str((x or {}).get("owner") or (x or {}).get("person") or default).lower()
    return o if o in ("taxpayer", "spouse", "joint") else default


def _split(by):
    """{taxpayer, spouse, joint} -> {taxpayer, spouse}, joint halved (PA-40 IN: joint income is each spouse's half)."""
    j = D(by.get("joint", 0))
    return {p: dollars(D(by.get(p, 0)) + j / 2) for p in PEOPLE}


def class_total(by_person):
    """Lines 4-6: add the spouses' net incomes, or their net losses when both lost; a loss doesn't reduce the other's income."""
    v = list(by_person.values())
    pos = [x for x in v if x > 0]
    return sum(pos) if pos else sum(x for x in v if x < 0)


def _age_on(dob, on):
    if not dob:
        return None
    d = date.fromisoformat(str(dob))
    return Decimal(on.year - d.year - ((on.month, on.day) < (d.month, d.day))) + \
        (Decimal("0.5") if ((on.month - d.month) % 12 >= 6 if (on.month, on.day) >= (d.month, d.day) else (on.month + 12 - d.month) % 12 >= 6) else 0)


# ---------------------------------------------------------------- line 1a
def compensation(facts, pa, c, Y, open_items, oos, notes):
    """W-2s: box 16 when box 15 is PA; another state's W-2: box 5 (Medicare wages include 401(k) deferrals, which PA
    taxes), with a note to reconcile (PA-40 W-2 RW). Returns per-person amounts and the retirement items."""
    by = {"taxpayer": 0, "spouse": 0}
    w2s = facts.get("w2s") or []
    if pa.get("compensation") is not None:
        by = {p: dollars((pa["compensation"] or {}).get(p)) for p in PEOPLE} if isinstance(pa["compensation"], dict) else {"taxpayer": dollars(pa["compensation"]), "spouse": 0}
    else:
        other = []
        for w in w2s:
            p = "spouse" if _who(w) == "spouse" else "taxpayer"
            if str(w.get("box15_state") or "").upper() == "PA":
                by[p] += dollars(w.get("box16_state_wages"))
            else:
                by[p] += dollars(w.get("box5") if w.get("box5") is not None else w.get("box1"))
                other.append(w.get("employer") or "a W-2")
        if other:
            notes.append(f"Line 1a: {', '.join(other)} shows no Pennsylvania wages, so Medicare wages (box 5) are used: Pennsylvania taxes 401(k) deferrals. Check against the PA-40 W-2 RW reconciliation and give pennsylvania.compensation if they differ.")
            if any(str(w.get("box15_state") or "").upper() in c["reciprocal_states"]["value"] for w in w2s):
                notes.append("A reciprocal state (IN, MD, NJ, OH, VA or WV) withheld its tax from your pay: Pennsylvania gives no credit for it. File that state's return for a refund.")
    ret, items = {"taxpayer": 0, "spouse": 0}, []
    contrib = pa.get("retirement_contributions") or {}
    retired = pa.get("retired") or {}
    yend = date(Y, 12, 31)
    for i, r in enumerate(facts.get("forms_1099r") or []):
        name = r.get("payer") or f"1099-R #{i + 1}"
        p = "spouse" if _who(r) == "spouse" else "taxpayer"
        codes = set(str(r.get("box7_codes") or r.get("box7_code") or "").upper())
        gross = dollars(r.get("box1_gross"))
        dob = r.get("recipient_dob") or facts.get(f"{p}_date_of_birth")
        on = date.fromisoformat(str(r["distribution_date"])) if r.get("distribution_date") else yend
        age = _age_on(dob, on)
        ira = bool(r.get("ira_sep_simple"))
        why, taxable = None, 0
        if codes & {"G", "H"} or (dollars(r.get("rolled_over")) and dollars(r.get("rolled_over")) >= gross):
            why = "rolled over"
        elif "4" in codes:
            why = "paid because of the owner's death"
        elif codes & {"3", "B", "D", "E", "J", "K", "L", "N", "P", "R", "S", "T", "U", "W", "8"}:
            oos.append({"item": f"pa_1099r_{i}", "why": f"{name}: distribution code {''.join(sorted(codes))} under Pennsylvania's retirement rules (PA-40 IN, Retirement, Pensions, and Deferred Compensation). Not built."})
            continue
        elif "Q" in codes:
            why = "a qualified Roth distribution"
        elif ira and age is not None and age >= D(c["ira_exempt_age"]["value"]):
            why = "an IRA distribution at 59 1/2 or older"
        elif not ira and "7" in codes:
            if retired.get(p) is None:
                open_items.append({"gap_id": f"pa_retired_{p}", "question": f"{name}: had {'your spouse' if p == 'spouse' else 'you'} retired from this employer when the payments were made? Pennsylvania doesn't tax an eligible employer plan's payments after you retire."})
                why = "a normal distribution (retirement to confirm)"
            elif retired.get(p):
                why = "an employer plan's payment after retiring"
        if why is None:
            if age is None:
                open_items.append({"gap_id": f"pa_dob_{p}", "question": f"What is the {p}'s date of birth? Pennsylvania doesn't tax IRA distributions at 59 1/2 or older."})
            basis = contrib.get(name)
            if basis is None:
                open_items.append({"gap_id": f"pa_contributions_{i}", "question": f"{name}: how much had {'your spouse' if p == 'spouse' else 'you'} put into this account or plan over the years (all contributions, including pre-tax 401(k) or IRA contributions)? Pennsylvania taxed them when made, so an early distribution is taxed only above them."})
                basis = 0
            taxable = max(0, gross - dollars(basis))
            ret[p] += taxable
        items.append({"payer": name, "person": p, "gross": gross, "pa_taxable": taxable, "why_not_taxed": why})
    if facts.get("military_pay_outside_pa") or pa.get("military_pay"):
        oos.append({"item": "pa_military", "why": "Active-duty military pay earned outside Pennsylvania isn't taxable (PA-40 IN, Military Pay). Not built: give pennsylvania.compensation without it."})
    total = {p: by[p] + ret[p] for p in PEOPLE}
    return total, by, ret, items


# ---------------------------------------------------------------- the return
def run(facts, fed, tax_year=2025, others=None):
    Y = tax_year
    c = load_rules(Y)
    pa = facts.get("pennsylvania") or {}
    status = facts.get("filing_status", "single")
    F = fed["lines"]; FM = fed.get("forms") or {}; s1 = FM.get("schedule_1") or {}
    g1 = lambda k: dollars(s1.get(k))
    open_items, oos, notes = [], [], []
    L = {}

    if pa.get("residency", "full_year") != "full_year":
        oos.append({"item": "pa_part_year", "why": "Part-year residents and nonresidents (PA-40 with Schedules NRH and PA-40 NRC). Not built."})
    if status in ("hoh", "qss", "qw"):
        notes.append("Pennsylvania has no head of household or qualifying surviving spouse status: the return is filed as Single.")
    pa_status = {"mfj": "J", "mfs": "M"}.get(status, "S")
    dependent = bool(facts.get("taxpayer_claimed_as_dependent") or facts.get("claimed_as_dependent"))

    # ---- line 1: compensation
    comp, w2_by, ret_by, ret_items = compensation(facts, pa, c, Y, open_items, oos, notes)
    if dollars(pa.get("unreimbursed_expenses")):
        oos.append({"item": "pa_schedule_ue", "why": "Unreimbursed employee business expenses (PA Schedule UE, line 1b). Not built."})
    L["1a"] = sum(comp.values()); L["1b"] = 0; L["1c"] = L["1a"] - L["1b"]

    # ---- line 2: interest (Schedule A)
    ints = facts.get("interest") or []
    fed_int = dollars(F.get("2b")); exempt = dollars(F.get("2a"))
    treas = sum(dollars(i.get("box3_treasury_interest")) for i in ints)
    if exempt and pa.get("tax_exempt_interest_from_pennsylvania") is None:
        open_items.append({"gap_id": "pa_exempt_interest", "question": f"Of your ${exempt:,} of tax-exempt interest, how much came from Pennsylvania state or local bonds (or Pennsylvania municipal funds)? Pennsylvania taxes other states' bond interest."})
    pa_obl = min(exempt, dollars(pa.get("tax_exempt_interest_from_pennsylvania", exempt)))
    A = {"1": fed_int, "2": exempt, "3": 0}
    A["4"] = A["1"] + A["2"] + A["3"]
    A["5"] = 0; A["6"] = pa_obl; A["7"] = treas; A["8"] = 0
    A["9"] = A["5"] + A["6"] + A["7"] + A["8"]; A["10"] = max(0, A["4"] - A["9"])
    for k in ("11", "12", "13", "14", "15"):
        A[k] = 0
    A["16"] = A["10"]
    L["2"] = A["16"]
    sched_a = A if any(A[k] for k in ("2", "3", "5", "6", "7", "8", "11", "12", "13", "14", "15")) else None

    # ---- line 3: dividends and capital gain distributions (Schedule B)
    divs = facts.get("dividends") or []
    cgd = sum(dollars(d.get("box2a_cap_gain_dist")) for d in divs) + dollars(facts.get("capital_gain_distributions"))
    B = {"1": dollars(F.get("3b")), "2": 0, "3": 0, "4": min(dollars(F.get("3b")), dollars(pa.get("us_obligation_fund_dividends")))}
    B["5"] = B["2"] + B["3"] + B["4"]; B["6"] = B["1"] - B["5"]
    B["7"] = 0; B["8"] = 0; B["9c"] = 0; B["10"] = cgd; B["11"] = 0
    B["12"] = B["6"] + B["7"] + B["8"] + B["9c"] + B["10"] + B["11"]
    L["3"] = B["12"]
    sched_b = B if any(B[k] for k in ("2", "3", "4", "7", "8", "9c", "10", "11")) else None

    # ---- line 4: business (PA Schedule C/F not built)
    biz = sum(dollars(x) for x in (g1("3"), g1("6")))
    if biz or facts.get("businesses") or facts.get("farms"):
        oos.append({"item": "pa_schedule_c", "why": "Business or farm income needs PA Schedule C or F, with Pennsylvania's adjustments (no bonus depreciation, no federal self-employment deductions). Not built."})
    L["4"] = 0
    if facts.get("partnerships") or facts.get("estates_trusts") or facts.get("rental_royalty_farm_k1"):
        oos.append({"item": "pa_rk1", "why": "Partnership, S corporation, estate or trust income (PA Schedules RK-1, NRK-1, J). Not built."})

    # ---- line 5: gains (Schedule D): each sale on its own, no wash-sale rule, no loss limit or carryover
    sales_by = {"taxpayer": 0, "spouse": 0, "joint": 0}
    d_rows = []
    for i, s in enumerate(facts.get("sales") or []):
        basis = s.get("correct_basis") if s.get("correct_basis") is not None else s.get("basis")
        if basis is None:
            continue                           # the federal return already asks for the cost
        gain = dollars(s.get("proceeds")) - dollars(basis) - dollars(s.get("selling_expenses_not_reflected")) + dollars(s.get("option_premium_received_not_reflected"))
        if s.get("nominee"):
            continue
        who = _who(s)
        sales_by[who] += gain
        d_rows.append({"description": s.get("description") or f"Sale {i + 1}", "date_acquired": s.get("date_acquired"), "date_sold": s.get("date_sold"),
                       "proceeds": dollars(s.get("proceeds")) - dollars(s.get("selling_expenses_not_reflected")) + dollars(s.get("option_premium_received_not_reflected")),
                       "basis": dollars(basis), "gain": gain, "owner": who})
        if dollars(s.get("wash_sale_disallowed")):
            notes.append(f"Schedule D: '{s.get('description')}' had a federal wash-sale adjustment. Pennsylvania ignores wash sales, so the loss counts in full; check that the replacement shares' basis on your 1099-B doesn't also carry that loss.")
    if facts.get("form_4797_gain") or facts.get("dispositions") or facts.get("installment_sales") or pa.get("home_sale_gain"):
        oos.append({"item": "pa_schedule_d_other", "why": "Sales of business property, installment sales or a home sale on PA Schedule D (lines 4-11, Schedule 19). Not built."})
    gains = _split(sales_by)
    L["5"] = class_total(gains)
    L["5_loss"] = L["5"] < 0

    # ---- line 6: rents and royalties (Schedule E): each property's net, losses in full
    rent_by = {"taxpayer": 0, "spouse": 0, "joint": 0}
    e_props = []
    for p in (FM.get("schedule_e") or {}).get("part_i") or []:
        if dollars((p.get("2") or {}).get("personal_use_days")) or str(p.get("type")) == "3":
            oos.append({"item": "pa_schedule_e_personal_use", "why": f"{p.get('name')}: a property with personal use or short-term rentals (PA Schedule E lines 22 and 4). Not built."})
            continue
        net = dollars(p.get("3")) + dollars(p.get("4")) - dollars(p.get("20"))
        who = _who(p, "joint" if status == "mfj" else "taxpayer")
        rent_by[who] += net
        e_props.append({**{k: p.get(k) for k in ("name", "type")}, "owner": who, "lines": p, "net": net})
    if e_props and any(SC.walk(facts, "assets_2025")):
        oos.append({"item": "pa_depreciation", "why": "Assets placed in service in 2025: Pennsylvania doesn't allow bonus depreciation (PA Schedule E, line 16). Not built."})
    rents = _split(rent_by)
    L["6"] = class_total(rents)
    L["6_loss"] = L["6"] < 0
    L["4_loss"] = False

    # ---- line 7: estates and trusts (refer out above); line 8: gambling (Schedule T)
    L["7"] = 0
    T = {}
    w2g = {"taxpayer": 0, "spouse": 0}
    for x in facts.get("w2gs") or []:
        w2g["spouse" if _who(x) == "spouse" else "taxpayer"] += dollars(x.get("box1"))
    other_win = {"taxpayer": dollars(facts.get("gambling_winnings")), "spouse": 0}
    costs = pa.get("gambling_costs") or {}
    if (sum(w2g.values()) or sum(other_win.values())) and not costs and dollars(facts.get("gambling_losses")) == 0:
        open_items.append({"gap_id": "pa_gambling_costs", "question": "What did you spend on the tickets, bets and wagers behind your gambling winnings (documented)? Pennsylvania subtracts only those costs."})
    for p in PEOPLE:
        win = w2g[p] + other_win[p]
        cost = dollars(costs.get(p, facts.get("gambling_losses") if p == "taxpayer" else 0))
        T[p] = {"1": w2g[p], "2": other_win[p], "3": win, "4": cost, "5": max(0, win - cost)}
    L["8"] = T["taxpayer"]["5"] + T["spouse"]["5"]
    sched_t = T if L["8"] or any(T[p]["3"] for p in PEOPLE) else None

    # ---- line 9
    L["9"] = sum(max(0, L[k]) for k in ("1c", "2", "3", "4", "5", "6", "7", "8"))

    # ---- line 10: Schedule O
    O = schedule_o(facts, fed, pa, c, comp, gains, rents, T, L, status, open_items, oos)
    L["10"] = O["11"]; L["10_code"] = O["code"]
    L["11"] = max(0, L["9"] - L["10"])
    L["12"] = dollars(D(L["11"]) * D(c["tax_rate"]["value"]))

    # ---- payments
    L["13"] = sum(dollars(w.get("box17_state_tax")) for w in facts.get("w2s") or [] if str(w.get("box15_state") or "").upper() == "PA") \
        + dollars(pa.get("withholding_1099")) + dollars(pa.get("gambling_withholding"))
    if pa.get("withholding") is not None:
        L["13"] = dollars(pa["withholding"])
    L["14"] = dollars(pa.get("prior_year_credit")); L["15"] = dollars(pa.get("estimated_payments")); L["16"] = dollars(pa.get("extension_payment")); L["17"] = 0
    L["18"] = L["14"] + L["15"] + L["16"] + L["17"]

    # ---- line 22: resident credit (Schedule G-L)
    GL = resident_credit(pa, c, L, others, open_items, notes)
    L["22"] = sum(g["6"] for g in GL)

    # ---- lines 19-21: Tax Forgiveness (Schedule SP)
    SP = forgiveness(facts, fed, pa, c, L, status, dependent, open_items)
    claim = bool(SP and SP["16"])
    L["19a"] = SP["status_code"] if claim else None; L["19b"] = SP["2"] if claim else 0
    L["20"] = SP["11"] if claim else 0; L["21"] = SP["16"] if claim else 0

    # ---- line 23: child and dependent care (Schedule DC)
    DC = child_care(fed, c, L, status, pa)
    L["23"] = DC["2"] if DC else 0
    L["24"] = L["13"] + L["18"] + L["21"] + L["22"] + L["23"]

    # ---- line 25: use tax
    ut = pa.get("use_tax")
    if ut is None:
        open_items.append({"gap_id": "pa_use_tax", "question": "Did you buy anything online, by mail or out of state in 2025 without paying Pennsylvania sales tax? Give the use tax owed, 'chart' for the department's estimate (by where you live: Philadelphia, Allegheny County, or elsewhere), or 0. Line 25 can't be blank."})
        L["25"] = 0
    elif str(ut).lower() == "chart":
        L["25"] = use_tax_chart(L["9"], pa.get("locality", "other"), c)
    else:
        L["25"] = dollars(ut)

    L["26"] = max(0, L["12"] + L["25"] - L["24"]); L["27"] = 0; L["28"] = L["26"] + L["27"]
    L["29"] = max(0, L["24"] - L["12"] - L["25"] - L["27"])
    L["31"] = min(dollars(pa.get("apply_to_next_year")), L["29"])
    don = [(d.get("code"), dollars(d.get("amount"))) for d in (pa.get("donations") or [])][:5]
    for n, (code, amt) in zip(("32", "33", "34", "35", "36"), don):
        L[n], L[n + "_code"] = amt, code
    L["30"] = L["29"] - L["31"] - sum(a for _, a in don)
    if L["30"] < 0:
        notes.append("Refund donations and the credit to 2026 are more than the overpayment; lower them.")

    # ---- Working Pennsylvanians Tax Credit (no line in 2025)
    eic = dollars((fed.get("values") or {}).get("earned_income_credit"))
    w = c["wptc"]["value"]
    wptc = min(w["max"], dollars(D(eic) * D(w["rate"]))) if eic else 0
    if wptc:
        notes.append(f"Working Pennsylvanians Tax Credit: about ${wptc:,} (10% of your ${eic:,} federal EIC). The 2025 PA-40 has no line for it; the department figures it and adds it to your refund. Enclose a copy of your federal Form 1040.")

    if not pa.get("school_code") and not pa.get("school_district"):
        open_items.append({"gap_id": "pa_school_district", "question": "Which school district did you live in on Dec. 31, 2025 (name and the five-digit school code from the PA-40 booklet)?"})

    return {"skill": SKILL, "tax_year": Y, "rules_status": c["status"], "lines": L, "pa_status": pa_status,
            "compensation": {"by_person": comp, "w2": w2_by, "retirement": ret_by, "retirement_items": ret_items},
            "schedule_a": sched_a, "schedule_b": sched_b, "schedule_d": {"rows": d_rows, "by_person": gains} if d_rows else None,
            "schedule_e": {"properties": e_props, "by_person": rents} if e_props else None, "schedule_t": sched_t,
            "schedule_o": O if L["10"] else None, "schedule_gl": GL, "schedule_sp": SP if SP and SP["16"] else None, "schedule_dc": DC,
            "wptc_estimate": wptc, "open_items": open_items, "out_of_scope": oos, "notes": notes,
            "summary": {"pa_taxable_income": L["9"], "adjusted_taxable_income": L["11"], "tax": L["12"], "forgiveness": L["21"], "resident_credit": L["22"],
                        "other_credits": L["23"], "use_tax": L["25"], "payments": L["13"] + L["18"], "refund": L["30"] + L["31"] if L["29"] else 0,
                        "amount_owed": L["28"], "wptc_estimate": wptc}}


def schedule_o(facts, fed, pa, c, comp, gains, rents, T, L, status, open_items, oos):
    """PA Schedule O: 529 and ABLE contributions (capped per beneficiary, per contributor), HSA/MSA contributions and
    student loan interest allowed federally; each spouse's total limited to that spouse's line 9 income."""
    O = {"1": [], "3": []}
    col = {"taxpayer": {}, "spouse": {}}
    for key, line, cap in (("contributions_529", "1", c["deduction_529_cap"]["value"]), ("able_contributions", "3", c["deduction_able_cap"]["value"])):
        by_ben = {}
        for x in pa.get(key) or []:
            p = "spouse" if _who({"owner": x.get("by")}) == "spouse" else "taxpayer"
            k = (x.get("beneficiary"), p)
            by_ben[k] = by_ben.get(k, 0) + dollars(x.get("amount"))
        rows = {}
        for (ben, p), amt in by_ben.items():
            r = rows.setdefault(ben, {"beneficiary": ben, "ssn": next((x.get("beneficiary_ssn") for x in pa.get(key) or [] if x.get("beneficiary") == ben), None), "taxpayer": 0, "spouse": 0})
            r[p] = min(cap, amt)
        O[line] = list(rows.values())
        tot = line == "1" and "2" or "4"
        for p in PEOPLE:
            col[p][tot] = sum(r[p] for r in O[line])
    s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    hsa = {p: v for p, v in (facts.get("hsa") or {}).items() if v and p in PEOPLE}
    f8889 = (fed.get("forms") or {}).get("form_8889") or {}
    hsa_by = {p: dollars(((f8889.get(p) or {}).get("lines") or {}).get("13")) for p in PEOPLE} if isinstance(f8889, dict) and any(isinstance(f8889.get(p), dict) for p in PEOPLE) else None
    if hsa_by is None:
        hsa_by = {p: (dollars(s1.get("13")) if p == (next(iter(hsa)) if len(hsa) == 1 else "taxpayer") else 0) for p in PEOPLE}
    for p in PEOPLE:
        col[p]["5"] = dollars((pa.get("msa_contributions") or {}).get(p))
        col[p]["6"] = hsa_by[p]
        col[p]["7"] = min(c["student_loan_interest_cap"]["value"], dollars(s1.get("21"))) if p == "taxpayer" else 0
        col[p]["8"] = sum(col[p].get(k, 0) for k in ("2", "4", "5", "6", "7"))
        inc = comp[p] + max(0, gains[p]) + max(0, rents[p]) + T[p]["5"]
        joint_inv = L["2"] + L["3"]
        inc += dollars(D(joint_inv) / 2) if status == "mfj" else (joint_inv if p == "taxpayer" else 0)
        col[p]["9"] = inc
        col[p]["10"] = min(col[p]["8"], col[p]["9"])
    O["cols"] = col
    O["11"] = col["taxpayer"]["10"] + col["spouse"]["10"]
    kinds = [k for k, n in (("T", "2"), ("A", "4"), ("M", "5"), ("H", "6"), ("S", "7")) if any(col[p].get(n) for p in PEOPLE)]
    O["code"] = kinds[0] if len(kinds) == 1 else ("C" if kinds else None)
    return O


def resident_credit(pa, c, L, others, open_items, notes):
    """PA Schedule G-L, one per state: income taxed by both (by class), the other state's tax, the credit the lesser
    of that tax (adjusted when the other state taxed more income than Pennsylvania) and 3.07% of the income."""
    states = list(pa.get("other_states") or [])
    ny = ((others or {}).get("NY") or {}).get("ny_tax_for_other_states")
    if ny and ny["tax"] and not any(str(s.get("state")).upper() in ("NY", "NEW YORK") for s in states):
        states.append({"state": "New York", "income_by_class": {"compensation": ny["income"]}, "tax_due": ny["tax"], "tax_paid": ny["tax"], "_from": "IT-203"})
        notes.append(f"Schedule G-L uses your New York nonresident return (Form IT-203): ${ny['income']:,} of income and ${ny['tax']:,} of New York tax. Enclose a copy of the IT-203.")
    out = []
    pa_class = {"compensation": L["1c"], "interest": L["2"], "dividends": L["3"], "business": max(0, L["4"]), "gains": max(0, L["5"]),
                "rents": max(0, L["6"]), "estates": L["7"], "gambling": L["8"]}
    rows = {"compensation": "2c", "interest": "2d", "dividends": "2e", "business": "2f", "gains": "2g", "rents": "2h", "estates": "2i", "gambling": "2j"}
    rate = D(c["tax_rate"]["value"])
    for s in states:
        st = str(s.get("state"))
        if st.upper()[:2] in c["reciprocal_states"]["value"] and set((s.get("income_by_class") or {})) <= {"compensation"}:
            notes.append(f"{st} is a reciprocal state: no Pennsylvania credit for its tax on your compensation; claim a refund from {st}.")
            continue
        G = {"state": st, "A": {}, "B": {}, "C": {}}
        for cls, amt in (s.get("income_by_class") or {}).items():
            if cls not in rows:
                continue
            r = rows[cls]
            G["A"][r] = pa_class[cls]; G["B"][r] = dollars(amt); G["C"][r] = min(G["A"][r], G["B"][r])
        G["3"] = sum(G["C"].values())
        G["4a"] = dollars(s.get("tax_due")); G["4b"] = dollars(s.get("tax_paid", s.get("tax_due"))); G["4c"] = min(G["4a"], G["4b"])
        totB = sum(G["B"].values())
        G["s3_1"], G["s3_2"] = G["3"], totB
        G["s3_3"] = round(D(G["3"]) / D(totB), 6) if totB else Decimal(1)
        G["s3_4"] = (Decimal(1) - G["s3_3"]) if G["s3_3"] < 1 else Decimal(0)
        G["4d"] = dollars(G["s3_4"] * D(G["4c"])) if G["s3_3"] < 1 else 0
        G["4e"] = G["4c"] - G["4d"]
        G["5"] = dollars(D(G["3"]) * rate)
        G["6"] = min(G["4e"], G["5"])
        out.append(G)
    return out


def forgiveness(facts, fed, pa, c, L, status, dependent, open_items):
    """PA Schedule SP. Eligibility income: PA taxable income plus nontaxable interest, alimony, insurance proceeds and
    inheritances, gifts, nontaxable military pay, excluded home-sale gain, education aid and cash support (not Social
    Security, eligible retirement benefits, unemployment)."""
    if dependent:
        return None
    t = c["tax_forgiveness"]["value"]
    fd = fed.get("dependents") or []
    kids = [d for i, d in enumerate(facts.get("dependents") or [])
            if (i >= len(fd) or fd[i].get("dependent", True)) and str(d.get("relationship", "")).lower() in CHILD]   # PA-40 IN, Schedule SP Section II: a child claimed federally
    married = status in ("mfj", "mfs")
    ex = pa.get("eligibility_income") or {}
    S = {"status_code": "M" if married else "U", "2": len(kids), "children": kids}
    S["1"] = L["9"]
    ints = facts.get("interest") or []
    nontax_int = dollars(pa.get("tax_exempt_interest_from_pennsylvania", dollars(fed["lines"].get("2a")))) + sum(dollars(i.get("box3_treasury_interest")) for i in ints)
    s1 = (fed.get("forms") or {}).get("schedule_1") or {}
    for k, v in (("2", nontax_int), ("3", dollars(s1.get("2a")) + dollars(ex.get("alimony"))), ("4", dollars(ex.get("insurance_and_inheritances"))),
                 ("5", dollars(ex.get("gifts_awards_prizes"))), ("6", 0), ("7", dollars(ex.get("nontaxable_military"))),
                 ("8", dollars(ex.get("excluded_home_sale_gain"))), ("9", dollars(ex.get("educational_assistance"))), ("10", dollars(ex.get("cash_support_and_other")))):
        S[k + "x"] = v
    S["11"] = S["1"] + sum(S[k + "x"] for k in ("2", "3", "4", "5", "6", "7", "8", "9", "10"))
    base = t["married_base"] if married else t["unmarried_base"]
    top = base + t["per_dependent"] * S["2"]
    if S["11"] <= top:
        pct = Decimal(1)
    else:
        over = -(-(S["11"] - top) // t["step"])            # $250 steps above the 100% limit, rounded up
        pct = max(Decimal(0), Decimal(1) - D(t["step_decimal"]) * over) if over <= t["steps"] else Decimal(0)
    S["12"] = L["12"]; S["13"] = L["22"]; S["14"] = max(0, S["12"] - S["13"]); S["15"] = pct
    S["16"] = dollars(D(S["14"]) * pct)
    if pct and not ex and S["14"]:
        open_items.append({"gap_id": "pa_eligibility_income", "question": "For Tax Forgiveness: in 2025 did you (or your spouse) receive any insurance proceeds or inheritances, gifts or prizes, nontaxable military pay, scholarships or grants, or cash support from outside your household? Amounts of each (0 if none)."})
    return S


def child_care(fed, c, L, status, pa):
    """PA Schedule DC: the federal Form 2441 line 9a credit, capped by the chart; refundable."""
    f2441 = (fed.get("forms") or {}).get("form_2441") or {}
    amt = dollars(f2441.get("9a"))
    if not amt or (status == "mfs" and not pa.get("mfs_lived_apart")):
        return None
    q = len([x for x in (fed.get("dependents") or []) if x.get("child_care_qualifying")]) or (2 if dollars(f2441.get("3")) > 3000 else 1)
    ch = c["dc_cap"]["value"]
    hi = 1 if L["9"] > ch["income_limit"] else 0
    cap = (ch["two_or_more"] if q >= 2 else ch["one"])[hi]
    return {"1": q, "2": min(amt, cap), "federal_9a": amt, "cap": cap}


def use_tax_chart(income, locality, c):
    ch = c["use_tax_chart"]["value"]
    col = {"philadelphia": 1, "allegheny": 2}.get(str(locality).lower(), 3)
    for row in ch["rows"]:
        if income <= row[0]:
            return row[col]
    rate, cap = ch["over"][{1: "philadelphia", 2: "allegheny", 3: "other"}[col]]
    return min(cap, dollars(D(income) * D(rate)))


def review_checklist(r, facts):
    L = r["lines"]; m = load_rules(r["tax_year"])["mailing"]["value"]
    enc = ["W-2s and 1099-Rs"] + [n for n, k in (("Schedule A", "schedule_a"), ("Schedule B", "schedule_b"), ("Schedule D", "schedule_d"), ("Schedule E", "schedule_e"),
                                                  ("Schedule T", "schedule_t"), ("Schedule O", "schedule_o"), ("Schedule SP", "schedule_sp"), ("Schedule DC with federal Form 2441 and Schedule 3", "schedule_dc")) if r.get(k)]
    if r.get("schedule_gl"):
        enc.append("Schedule G-L with a copy of each other state's return")
    if r.get("wptc_estimate") or r.get("schedule_o") or r.get("schedule_sp"):
        enc.append("a copy of federal Form 1040 pages 1-2" + (" and Schedule 1" if r.get("schedule_o") else ""))
    where = m["payment"] if L["28"] else (m["refund"] if L["29"] else m["neither"])
    return ["Sign and date page 2 (both spouses on a joint return).",
            "Enclose: " + ", ".join(enc) + ".",
            "Mail to " + where + (f", with a check for ${L['28']:,} payable to PA Dept. of Revenue and Form PA-V" if L["28"] else "") + "."]
