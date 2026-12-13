"""Schedule E (2025): Part I rental real estate and royalties, Part II partnerships and S corporations,
Part III estates and trusts, Part V line 41 -> Schedule 1 line 5. Passive losses are limited by form-8582:
call activities() first, run form-8582 on them, then run() with its allowed losses.
Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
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

def depreciation(building, tax_year, c):
    """GDS straight line, mid-month convention (Pub. 946), figured by formula rather than the rounded Table A-6/A-7a percentages:
    a full year is basis / recovery period; the first year counts the month placed in service as half a month; the total is capped
    at the basis; in the year of sale it counts the months before the month of sale plus half that month (Pub. 946, Sale or Other
    Disposition Before the Recovery Period Ends). building: basis (building only, no land), placed_in_service (YYYY-MM-DD),
    class (residential|nonresidential), prior_depreciation (allowed or allowable before this year), date_sold (YYYY-MM-DD)."""
    basis = Decimal(dollars(building.get("basis")))
    per = Decimal(c["recovery_period_years"]["value"][building.get("class", "residential")])
    y, m = [int(x) for x in building["placed_in_service"].split("-")[:2]]
    if y > tax_year:
        return 0, None
    full = basis / per
    months = (Decimal(12 - m) + Decimal("0.5")) if y == tax_year else Decimal(12)
    sold = building.get("date_sold")
    if sold and int(sold[:4]) == tax_year:
        if y == tax_year:
            raise ValueError("placed in service and sold in the same year")
        months = Decimal(int(sold[5:7]) - 1) + Decimal("0.5")
    amt = full * months / 12
    left = basis - Decimal(dollars(building.get("prior_depreciation")))
    d = dollars(max(Decimal(0), min(amt, left)))
    f4562 = {"19": "h" if building.get("class", "residential") == "residential" else "i", "b": f"{m:02d}/{y}", "c": dollars(basis),
             "d": "27.5 yrs" if building.get("class", "residential") == "residential" else "39 yrs", "e": "MM", "f": "S/L", "g": d} if y == tax_year else None
    return d, f4562

def _ask(gaps, gid, q):
    if not any(g["gap_id"] == gid for g in gaps):
        gaps.append({"gap_id": gid, "question": q})

def worksheet_5_1(p, ex, F, itemizing, status, c):
    """Pub. 527 (2025) Worksheet 5-1 for a dwelling unit used as a home and rented 15 days or more. ex: the whole unit's
    expenses by Schedule E line, line 18 = the whole unit's depreciation for the year. F: Part I line F (rental days / all days).
    Returns the worksheet lines and the Schedule E amounts by line. Lines 2c and 6a (casualty losses) aren't built."""
    W = {"F": f"{F:.4f}", "1": dollars(p.get("rents"))}
    paid12, tax16 = ex.get("12", 0), ex.get("16", 0)
    ded12 = dollars(p.get("mortgage_interest_deductible")) if p.get("mortgage_interest_deductible") is not None else paid12
    r = lambda x: dollars(Decimal(x) * F)
    rent_tax = r(tax16)
    if itemizing:
        W["2a"], W["4b"] = r(ded12), r(paid12 - ded12)
        lim = c["worksheet_5_1_salt"]["by_filing_status"][status]
        salt = dollars(p.get("state_local_taxes_total"))
        if salt <= lim:
            W["2b"], W["4c"] = rent_tax, 0
        else:                                   # Line 2b Worksheet: lines 5-10
            l5, l6 = salt, rent_tax
            l7 = l5 - l6
            l8 = max(0, lim - l7)
            W["line_2b_worksheet"] = {"5": l5, "6": l6, "7": l7, "8": l8, "9": min(l6, l8), "10": l6 - min(l6, l8)}
            W["2b"], W["4c"] = min(l6, l8), l6 - min(l6, l8)
    else:
        W["2a"], W["2b"], W["4b"], W["4c"] = 0, 0, r(paid12), rent_tax
    direct = [str(k) for k in (p.get("direct_expense_lines") or c["worksheet_5_1_direct_lines"]["value"])]
    W["2c"] = 0
    W["2d"] = sum(ex.get(k, 0) for k in direct)
    W["2e"] = W["2a"] + W["2b"] + W["2c"] + W["2d"]
    W["3"] = max(0, W["1"] - W["2e"])
    oper = {k: r(ex.get(k, 0)) for k in [str(x) for x in range(5, 20)] if k not in direct and k not in ("12", "16", "18") and ex.get(k)}
    W["4a"] = sum(oper.values())
    W["4d"] = dollars(p.get("prior_operating_carryover"))
    W["4e"] = W["4a"] + W["4b"] + W["4c"] + W["4d"]
    W["4f"] = min(W["3"], W["4e"])
    W["5"] = max(0, W["3"] - W["4f"])
    W["6a"] = 0
    W["6b"] = r(ex.get("18", 0))
    W["6c"] = dollars(p.get("prior_depreciation_carryover"))
    W["6d"] = W["6a"] + W["6b"] + W["6c"]
    W["6e"] = min(W["5"], W["6d"])
    W["7a"], W["7b"] = W["4e"] - W["4f"], W["6d"] - W["6e"]
    # Schedule E: lines 2a, 2b, 2d in full; line 4f allocated (the instructions let you choose) to interest, taxes, then
    # the operating lines in Schedule E order, then the prior-year carryover on line 19; line 6e on line 18.
    sched = {k: ex.get(k, 0) for k in direct}
    sched["12"], sched["16"] = W["2a"], W["2b"]
    left = W["4f"]
    for k, amt in [("12", W["4b"]), ("16", W["4c"])] + sorted(oper.items(), key=lambda kv: int(kv[0])) + [("19", W["4d"])]:
        take = min(left, amt); left -= take
        sched[k] = sched.get(k, 0) + take
    sched["18"] = W["6e"]
    return W, sched


def _property(p, i, facts, tax_year, c, oos, gaps):
    """One Part I column. Returns the column dict or None when the property doesn't belong on Schedule E."""
    name = p.get("name") or f"property {chr(65 + i)}"
    typ = str(p.get("type", "1"))
    if p.get("substantial_services"):
        oos.append({"item": f"sche_{name}_services", "why": f"{name}: rentals with substantial services for tenants (such as maid service) go on Schedule C, not Schedule E."})
        return None
    disp = p.get("disposed")
    if disp and not (isinstance(disp, dict) and disp.get("entire") and disp.get("fully_taxable") and not disp.get("related_party")):
        oos.append({"item": f"sche_{name}_disposition", "why": f"{name}: only an entire disposition in a fully taxable sale to an unrelated person is built (partial, related-party and installment dispositions aren't)."})
    if disp and p.get("building") and int(str(p["building"].get("placed_in_service", "0"))[:4] or 0) == tax_year:
        oos.append({"item": f"sche_{name}_same_year", "why": f"{name}: placed in service and sold in the same year isn't built."})
        p = {**p, "building": None}
    if typ == "7":
        oos.append({"item": f"sche_{name}_self_rental", "why": f"{name}: self-rental income is recharacterized as nonpassive (Reg. 1.469-2(f)(6)); not built."})
    if typ == "3" and p.get("average_stay_days") is None:
        _ask(gaps, f"sche_{name}_stay", f"{name}: what was the average guest stay? 7 days or less means it isn't a rental activity under the passive rules.")
    elif typ == "3" and int(p["average_stay_days"]) <= 7:
        oos.append({"item": f"sche_{name}_short_stay", "why": f"{name}: an average stay of 7 days or less isn't a rental activity under the passive rules (material participation tests apply); not built."})
    col = {"name": name, "type": typ, "owner": p.get("owner", "taxpayer")}
    fr, pu = int(p.get("fair_rental_days") or 0), int(p.get("personal_use_days") or 0)
    share = Decimal(1)
    if typ != "6":
        if p.get("fair_rental_days") is None:
            _ask(gaps, f"sche_{name}_days", f"{name}: how many days was it rented at a fair rental price in 2025, and how many days did you, your family or anyone paying less than fair rent use it?")
        col["2"] = {"fair_rental_days": fr, "personal_use_days": pu, "qjv": bool(p.get("qjv"))}
        home = pu > max(c["personal_use_days_min"]["value"], Decimal(fr) * Decimal(c["personal_use_pct"]["value"]))
        if home and fr < c["home_rented_under_days"]["value"]:
            col["excluded"] = f"Used as a home and rented fewer than {c['home_rented_under_days']['value']} days: the rent isn't income and the rental expenses aren't deductible (mortgage interest and taxes may go on Schedule A)."
            return col
        if home:
            col["used_as_home"] = True
            if p.get("casualty_loss"):
                oos.append({"item": f"sche_{name}_ws51_casualty", "why": f"{name}: casualty losses on Worksheet 5-1 (lines 2c and 6a) aren't built."})
            if p.get("days_available_not_rented"):
                oos.append({"item": f"sche_{name}_ws51_available_days", "why": f"{name}: days held out for rent but not rented change how interest and taxes may be allocated; not built."})
            if facts.get("itemizing") is None:
                _ask(gaps, f"sche_{name}_itemizing", f"{name}: will you itemize deductions? Worksheet 5-1 treats mortgage interest and real estate taxes differently.")
        if pu and fr:
            share = Decimal(fr) / Decimal(fr + pu)
            col["rental_share"] = f"{share:.4f}"
    col["3"] = dollars(p.get("rents"))
    col["4"] = dollars(p.get("royalties"))
    ex = {str(k): dollars(v) for k, v in (p.get("expenses") or {}).items()}
    sub13 = {k: ex.pop(k) for k in ("13a", "13b") if k in ex}   # 2026: line 13 split into 13a vehicle loan and 13b other interest
    if sub13:
        ex["13"] = ex.get("13", 0) + sum(sub13.values())
    bldg = p.get("building")
    if "18" not in ex and bldg:
        ex["18"], f4562 = depreciation(bldg, tax_year, c)
        if f4562:
            col["form_4562_line_19"] = f4562
    elif "18" not in ex and typ not in ("5", "6"):
        _ask(gaps, f"sche_{name}_depreciation", f"{name}: what depreciation did you claim last year (or the building's cost without land and the date it was first rented)?")
    if p.get("placed_in_service_2025_other_property"):
        oos.append({"item": f"sche_{name}_4562", "why": f"{name}: appliances, improvements or other property placed in service in {tax_year} need Form 4562 (MACRS, special allowance, section 179); not built."})
    if col.get("used_as_home"):
        W, sched = worksheet_5_1(p, ex, share, bool(facts.get("itemizing")), facts["filing_status"], c)
        col["worksheet_5_1"] = W
        for k in [str(x) for x in range(5, 20)]:
            col[k] = sched.get(k, 0)
        col["carryover_to_2026"] = {"operating_expenses": W["7a"], "excess_casualty_and_depreciation": W["7b"]}
        col["schedule_a_rental_part"] = {"mortgage_interest": W["2a"], "real_estate_tax": dollars(Decimal(ex.get("16", 0)) * share)} if facts.get("itemizing") else {"mortgage_interest": 0, "real_estate_tax": 0}
    else:
        for k in [str(x) for x in range(5, 20)]:
            col[k] = dollars(Decimal(ex.get(k, 0)) * share) if share != 1 else ex.get(k, 0)
    if share != 1 and (ex.get("12") or ex.get("16")):
        col["personal_part_interest_taxes"] = {"12": ex.get("12", 0) - col["12"], "16": ex.get("16", 0) - col["16"]}
    col["20"] = sum(col[str(k)] for k in range(5, 20))
    col["21"] = col["3"] + col["4"] - col["20"]
    if col["21"] < 0 and p.get("all_at_risk") is False:
        oos.append({"item": f"sche_{name}_6198", "why": f"{name}: a loss with amounts not at risk needs Form 6198; not built."})
    if col.get("used_as_home"):
        col["activity"] = None     # IRC 469(j)(10): a dwelling unit used as a home is limited by Worksheet 5-1, not the passive rules
    elif typ == "6":
        col["activity"] = None     # royalties aren't a passive activity (portfolio income) unless derived in a trade or business
    else:
        own = p.get("ownership_share")
        ap = p.get("active_participation")
        if ap is None and col["21"] < 0:
            _ask(gaps, f"sche_{name}_active", f"{name}: did you (or your spouse) make the management decisions, such as approving tenants, setting the rent and approving repairs?")
        if own is not None and Decimal(str(own)) < Decimal(c["active_participation_min_ownership"]["value"]):
            ap = False
        st = facts["filing_status"]
        if st == "mfs" and not facts.get("lived_apart_all_year"):
            ap = False     # Form 8582 Part IV caution: MFS who lived with the spouse use Part V
        col["activity"] = {"id": f"E1:{name}", "name": name, "part": "IV" if ap else "V", "net": col["21"],
                           "prior_unallowed": dollars(p.get("prior_unallowed")), "report_on": "Schedule E, line 22"}
        if isinstance(disp, dict) and disp.get("entire"):
            col["activity"].update({"entire_disposition": True, "disposition_gain": dollars((facts.get("disposition_gains") or {}).get(name))})
    return col

def _k1_activities(e, j, oos, gaps):
    """Activities from one Schedule K-1 (1065 or 1120-S). Returns rows for line 28 plus passive activities."""
    name = e.get("name") or f"entity {chr(65 + j)}"
    kind = e.get("kind", "P")
    rows = []
    items = (("ordinary", dollars(e.get("ordinary"))), ("rental_real_estate", dollars(e.get("rental_real_estate"))), ("other_rental", dollars(e.get("other_rental"))))
    sec179 = dollars(e.get("section_179"))
    for k in ("upe", "prior_basis_losses_allowed", "gambling", "other_schedule_e_items"):
        if e.get(k):
            oos.append({"item": f"sche_{name}_{k}", "why": f"{name}: {k.replace('_', ' ')} on Schedule E Part II isn't built."})
    if e.get("ptp"):
        oos.append({"item": f"sche_{name}_ptp", "why": f"{name}: publicly traded partnership losses are kept separate from other passive activities; not built."})
    if e.get("foreign"):
        oos.append({"item": f"sche_{name}_foreign", "why": f"{name}: foreign partnership (Form 8865 and column (c)); not built."})
    total = sum(v for _, v in items) - sec179
    if total < 0 or e.get("disposed") or e.get("loan_repayment") or (kind == "S" and e.get("distributions")):
        if e.get("basis_and_at_risk_cover_loss") is None:
            _ask(gaps, f"sche_{name}_basis", f"{name}: is your basis{' (stock and loans to the S corporation, Form 7203)' if kind == 'S' else ' in the partnership'} and amount at risk at least the loss and distributions on your K-1? If you aren't sure, a preparer needs to figure it.")
        elif not e["basis_and_at_risk_cover_loss"]:
            oos.append({"item": f"sche_{name}_basis", "why": f"{name}: the loss is limited by basis{' (Form 7203)' if kind == 'S' else ''} or the at-risk rules (Form 6198); not built."})
    for item, amt in items:
        if not amt:
            continue
        if item == "ordinary":
            mp = e.get("materially_participates")
            if mp is None:
                _ask(gaps, f"sche_{name}_mp", f"{name}: did you materially participate in its business in 2025 (for example, more than 500 hours)? If not, its income or loss is passive.")
            passive = not mp
            part = "V"
        else:
            passive = True
            part = "IV" if (item == "rental_real_estate" and e.get("active_participation") and not e.get("limited_partner")) else "V"
        if sec179 and passive:
            oos.append({"item": f"sche_{name}_179_passive", "why": f"{name}: a section 179 deduction from a passive activity goes through Form 8582; not built."})
        rows.append({"name": name, "kind": kind, "item": item, "amount": amt, "passive": passive,
                     "activity": {"id": f"E2:{name}:{item}", "name": f"{name} ({item.replace('_', ' ')})", "part": part, "net": amt,
                                  "prior_unallowed": dollars((e.get("prior_unallowed") or {}).get(item)), "report_on": "Schedule E, line 28"} if passive else None})
    return rows, sec179

def activities(facts, tax_year):
    """Passive activities for form-8582 (current net and prior-year unallowed loss)."""
    r = run({**facts, "passive_allowed": {}}, tax_year)
    return r["passive_activities"]

def run(facts, tax_year):
    """facts: filing_status, lived_apart_all_year (MFS), real_estate_professional,
    properties [{name, type (1-8), owner, fair_rental_days, personal_use_days, qjv, average_stay_days (type 3), rents, royalties,
                 expenses {"5".."19"}, building {basis, placed_in_service, class, prior_depreciation} (when line 18 isn't given),
                 active_participation, ownership_share, all_at_risk, prior_unallowed, substantial_services, disposed,
                 qbi_trade_or_business (rental treated as a trade or business for section 199A)}],
    partnerships [{name, kind P|S, ein, owner, ordinary (K-1 1065 box 1 / 1120-S box 1), rental_real_estate (box 2), other_rental (box 3),
                   section_179, se_earnings (1065 box 14 code A), qbi (1065 box 20 code Z / 1120-S box 17 code V; true if the items are QBI),
                   materially_participates, active_participation, limited_partner, basis_and_at_risk_cover_loss, prior_unallowed {item: amt}}],
    estates_trusts [{name, ein, passive, income (K-1 1041 boxes 6-8), deduction_or_loss, estimated_tax_credited (box 13 code A)}],
    passive_allowed {activity id: allowed loss (positive), from form-8582}; None or {} with no losses means no limit applies.
    A property sold this year has disposed {entire, fully_taxable, related_party} and its building's date_sold; disposition_gains
    {property name: Form 4797 gain or loss} come from form-4797 (gain_by_activity)."""
    c = load_rules(tax_year)
    oos, gaps, info = [], [], []
    if facts.get("real_estate_professional"):
        oos.append({"item": "sche_line_43", "why": "Real estate professional (line 43): rentals may be nonpassive by material participation; not built."})
    for k, why in (("remic", "REMIC residual interests (Part IV)"),):
        if facts.get(k):
            oos.append({"item": f"sche_{k}", "why": f"{why} aren't built."})
    cols = [x for x in (_property(p, i, facts, tax_year, c, oos, gaps) for i, p in enumerate(facts.get("properties") or [])) if x]
    k1rows, sec179 = [], {}
    for j, e in enumerate(facts.get("partnerships") or []):
        rows, s179 = _k1_activities(e, j, oos, gaps)
        k1rows += rows
        if s179:
            sec179[e.get("name") or f"entity {chr(65 + j)}"] = (s179, e)
    farm = [r for r in (facts.get("farm_rentals") or []) if r]          # form-4835 results (line 40)
    acts = [col["activity"] for col in cols if not col.get("excluded") and col.get("activity")] + [r["activity"] for r in k1rows if r["activity"]] \
        + [r["activity"] for r in farm if r.get("activity")]
    allowed = facts.get("passive_allowed")
    need = any(a["net"] < 0 or a["prior_unallowed"] for a in acts)
    if need and not allowed and allowed != {}:
        gaps.append({"gap_id": "sche_form_8582", "question": "Passive losses need the form-8582 result (allowed loss per activity)."})
    al = lambda a: dollars((allowed or {}).get(a["id"], 0)) if need and allowed is not None else (max(0, -a["net"]) + a["prior_unallowed"])
    # Part I
    L = {}
    for col in cols:
        if col.get("excluded") or "21" not in col:
            continue
        a = col.get("activity")
        if col["type"] == "6":
            col["22"] = None
        elif col["21"] < 0 or (a and a["prior_unallowed"]):
            col["22"] = -al(a) if a else col["21"]
        else:
            col["22"] = None
    pc = [col for col in cols if "21" in col and not col.get("excluded")]
    L["23a"] = sum(col["3"] for col in pc)
    L["23b"] = sum(col["4"] for col in pc)
    L["23c"] = sum(col["12"] for col in pc)
    L["23d"] = sum(col["18"] for col in pc)
    L["23e"] = sum(col["20"] for col in pc)
    L["24"] = sum(col["21"] for col in pc if col["21"] > 0)
    L["25"] = sum(col["21"] for col in pc if col["type"] == "6" and col["21"] < 0) + sum(col["22"] for col in pc if col.get("22"))
    L["26"] = L["24"] + L["25"]
    # Part II
    line28 = []
    for r in k1rows:
        row = {"a": r["name"] if r["item"] == "ordinary" else f"{r['name']} ({r['item'].replace('_', ' ')})", "b": r["kind"]}
        if r["passive"]:
            if r["amount"] >= 0:
                row["h"] = r["amount"]
            if r["amount"] < 0 or r["activity"]["prior_unallowed"]:
                row["g"] = al(r["activity"])
        else:
            row["k" if r["amount"] >= 0 else "i"] = abs(r["amount"])
        line28.append(row)
    for nm, (s, e) in sec179.items():
        if not any(r["name"] == nm and r["passive"] for r in k1rows):
            line28.append({"a": f"{nm} (section 179)", "b": e.get("kind", "P"), "j": s})
    tot = lambda k: sum(r.get(k, 0) for r in line28)
    L["29a"] = {"h": tot("h"), "k": tot("k")}
    L["29b"] = {"g": tot("g"), "i": tot("i"), "j": tot("j")}
    L["30"] = L["29a"]["h"] + L["29a"]["k"]
    L["31"] = -(L["29b"]["g"] + L["29b"]["i"] + L["29b"]["j"])
    L["32"] = L["30"] + L["31"]
    # Part III
    line33, es = [], 0
    for e in facts.get("estates_trusts") or []:
        if dollars(e.get("deduction_or_loss")):
            oos.append({"item": f"sche_trust_{e.get('name')}_loss", "why": f"{e.get('name')}: estate or trust deductions or losses (final-year items) aren't built."})
        inc = dollars(e.get("income"))
        if e.get("passive") is None and inc:
            _ask(gaps, f"sche_trust_{e.get('name')}_passive", f"{e.get('name')}: is the estate or trust income from a business or rental you didn't materially participate in (passive)?")
        line33.append({"a": e.get("name"), "d" if e.get("passive") else "f": inc})
        es += dollars(e.get("estimated_tax_credited"))
    L["34a"] = {"d": sum(r.get("d", 0) for r in line33), "f": sum(r.get("f", 0) for r in line33)}
    L["34b"] = {"c": 0, "e": 0}
    L["35"] = L["34a"]["d"] + L["34a"]["f"]
    L["36"] = 0
    L["37"] = L["35"] + L["36"]
    L["39"] = 0
    # Line 40: Form 4835 line 32 (income) or line 34c (deductible loss after Forms 6198 and 8582)
    f40 = []
    for r in farm:
        a = r.get("activity")
        amt = -al(a) + (max(0, a["net"]) if a["prior_unallowed"] else 0) if a else r["net"]
        f40.append({"name": r.get("name"), "amount": amt})
    L["40"] = sum(x["amount"] for x in f40)
    L["42"] = sum(dollars((r.get("lines") or {}).get("7")) for r in farm)
    L["41"] = L["26"] + L["32"] + L["37"] + L["39"] + L["40"]
    # what other forms need
    se = {}
    for e in facts.get("partnerships") or []:
        if dollars(e.get("se_earnings")):
            se[e.get("owner", "taxpayer")] = se.get(e.get("owner", "taxpayer"), 0) + dollars(e.get("se_earnings"))
    nonpassive_business = sum(r["amount"] for r in k1rows if not r["passive"] and r["item"] == "ordinary") - sum(s for nm, (s, e) in sec179.items() if not any(r["name"] == nm and r["passive"] for r in k1rows))
    qbi = []
    for col in pc:
        if col["type"] != "6" and facts.get("properties") and next((p for p in facts["properties"] if (p.get("name") or "") == col["name"]), {}).get("qbi_trade_or_business"):
            qbi.append({"name": col["name"], "net_profit": col["22"] if col.get("22") is not None else col["21"]})
    for e in facts.get("partnerships") or []:
        if e.get("qbi"):
            rs = [r for r in k1rows if r["name"] == (e.get("name") or "")]
            amt = sum((-al(r["activity"]) if r["passive"] and (r["amount"] < 0 or r["activity"]["prior_unallowed"]) else r["amount"]) for r in rs) - dollars(e.get("section_179"))
            if any(r["passive"] and r["amount"] < 0 and al(r["activity"]) < -r["amount"] for r in rs):
                oos.append({"item": f"sche_{e.get('name')}_qbi_suspended", "why": f"{e.get('name')}: QBI with a suspended passive loss is tracked separately (Form 8995 instructions); not built."})
            qbi.append({"name": e.get("name"), "net_profit": amt})
    for col in pc:
        if col.get("personal_part_interest_taxes"):
            info.append({"item": f"sche_{col['name']}_schedule_a", "note": f"{col['name']}: the personal-use share of mortgage interest ({col['personal_part_interest_taxes']['12']}) and taxes ({col['personal_part_interest_taxes']['16']}) isn't a rental expense; it may be deductible on Schedule A."})
        if col.get("form_4562_line_19"):
            info.append({"item": f"sche_{col['name']}_form_4562", "note": f"{col['name']}: placed in service in {tax_year}, so Form 4562 is required (Part III line 19{col['form_4562_line_19']['19']})."})
    for r, x in zip(farm, f40):
        if r.get("qbi_trade_or_business"):
            qbi.append({"name": r.get("name"), "net_profit": x["amount"]})
    passive_acts = acts
    unallowed = {a["id"]: max(0, -a["net"]) + a["prior_unallowed"] - al(a) for a in acts if (a["net"] < 0 or a["prior_unallowed"])}
    required = bool(cols or line28 or line33 or farm)
    return {"skill": "schedule-e", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "lines": L, "part_i": cols, "line_28": line28, "line_33": line33, "line_40": f40, "passive_activities": passive_acts,
            "unallowed_carryforward": {k: v for k, v in unallowed.items() if v},
            "gives_lines": {"schedule_1.rental_royalty_partnership_trust": L["41"], "schedule_se.k1_se_earnings": se,
                            "schedule_a.mortgage_interest_rental_part": sum(col.get("schedule_a_rental_part", {}).get("mortgage_interest", 0) for col in cols),
                            "schedule_a.real_estate_tax_rental_part": sum(col.get("schedule_a_rental_part", {}).get("real_estate_tax", 0) for col in cols),
                            "form_8960.line_4a_schedule_e": L["41"], "form_8960.line_4b_nonpassive_business": -nonpassive_business,
                            "form_8995.qbi_items": qbi, "form_1040.estimated_tax_from_trust": es},
            "out_of_scope": oos, "open_items": gaps + info, "ready": not oos and not gaps}
