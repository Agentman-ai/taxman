"""IRA deduction (Schedule 1 line 20, 2025): Pub 590-A Worksheets 1-1 and 1-2.
Also hands Form 8606 line 1 (nondeductible contributions) and Form 5329 the excess
traditional contribution. Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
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

def dollar_limit(dob, c):
    if not dob:
        return None
    return c["contribution_limit_50_plus"]["value"] if dob <= c["age_50_born_on_or_before"]["value"] else c["contribution_limit"]["value"]

def compensation_limits(people, status):
    """Taxable compensation each person can contribute against. On a joint return the lower earner may also use the other spouse's
    compensation less that spouse's IRA contributions (traditional and Roth) (Pub 590-A, Kay Bailey Hutchison spousal IRA)."""
    comp = {k: max(0, dollars(p.get("compensation"))) for k, p in people.items()}
    if status != "mfj" or len(people) < 2:
        return comp
    a, b = sorted(people, key=lambda k: comp[k])
    other = comp[b] - dollars(people[b].get("traditional_contributions")) - dollars(people[b].get("roth_contributions"))
    return {**comp, a: comp[a] + max(0, other)}

def range_for(person, status, spouse_covered, lived_with_spouse, c):
    st = "single" if (status == "mfs" and lived_with_spouse is False) else status
    if person.get("covered_by_workplace_plan"):
        return c["phaseout_covered"]["value"][st], st in ("mfj", "qss")
    if spouse_covered and st in ("mfj", "mfs"):
        return c["phaseout_spouse_covered"]["value"][st], False
    return None, False

def worksheet_1_2(magi, rng, joint_covered, age50, comp, contrib, c):
    start = rng[1]
    if magi >= start:
        return 0
    l3 = start - magi
    if l3 >= (20000 if joint_covered else 10000):
        return min(comp, contrib)
    r = c["worksheet_1_2_rate"]["value"]
    rate = Decimal(r[("joint_covered" if joint_covered else "other") + ("_50" if age50 else "")])
    l4 = int((Decimal(l3) * rate / 10).to_integral_value(rounding=ROUND_CEILING)) * 10
    l4 = max(l4, c["rounding"]["value"]["minimum"])
    return min(l4, comp, contrib)

def worksheet_1_1(w, contributions, c):
    """Pub 590-B (2025) Worksheet 1-1, figuring the taxable part of this year's traditional IRA distributions before the
    IRA deduction is known. w: basis_prior (basis at Dec 31, 2024), value_dec31 (all traditional, SEP and SIMPLE IRAs plus
    outstanding rollovers), distributions (not converted, not rolled over), conversions (to Roth IRAs).
    contributions: all traditional contributions for 2025, deductible or not (line 2)."""
    L = {1: dollars(w.get("basis_prior")), 2: dollars(contributions)}
    L[3] = L[1] + L[2]
    L[4] = dollars(w.get("value_dec31"))
    conv = dollars(w.get("conversions"))
    L[5] = dollars(w.get("distributions")) + conv
    L[6] = L[4] + L[5]
    r = Decimal(L[3]) / Decimal(L[6]) if L[6] else Decimal(1)
    r = min(Decimal(1), r.quantize(Decimal(1).scaleb(-c["worksheet_1_1_places"]["value"]), rounding=ROUND_HALF_UP))
    L[7] = f"{r:.{c['worksheet_1_1_places']['value']}f}"
    L[8] = dollars(Decimal(L[5]) * r)
    L[9] = L[5] - L[8]
    if conv:
        L[10] = dollars(Decimal(L[9]) * Decimal(conv) / Decimal(L[5]))
        L[11] = L[9] - L[10]
    return L

def run(facts, tax_year):
    """facts: filing_status, lived_with_spouse (MFS only), people {taxpayer|spouse: {date_of_birth,
    compensation (wages + Schedule SE net earnings - deductible SE tax), covered_by_workplace_plan (W-2 box 13),
    traditional_contributions (for 2025, incl. Jan 1-Apr 15 2026), roth_contributions, deduct_less (optional amount),
    prior_excess (excess traditional contributions still in the IRA at the start of 2025: 2024 Form 5329 line 16 less any withdrawn)}},
    magi_low / magi_high: AGI before any IRA deduction with taxable IRA distributions and conversions at their
    lowest and highest possible amounts (equal when there are none), magi_addbacks {name: amount},
    social_security_benefits (bool), sep_simple_plan_deduction (Schedule 1 line 16, any),
    worksheet_1_1 {taxpayer|spouse: {basis_prior, value_dec31, distributions, conversions}} for everyone whose IRA distributions
    or conversions are in neither magi_low nor magi_high's lower end (Pub 590-B Worksheet 1-1)."""
    c = load_rules(tax_year)
    status = facts["filing_status"]
    people = {k: v for k, v in (facts.get("people") or {}).items() if v}
    oos, gaps = [], []
    if dollars(facts.get("sep_simple_plan_deduction")):
        oos.append({"item": "schedule_1_line_16", "why": "Self-employed SEP/SIMPLE/qualified plan deductions reduce IRA compensation; not built yet."})
    add = sum(dollars(v) for k, v in (facts.get("magi_addbacks") or {}).items() if k in c["magi_addbacks"]["value"])
    lo, hi = dollars(facts.get("magi_low")) + add, dollars(facts.get("magi_high", facts.get("magi_low"))) + add
    ws = {who: worksheet_1_1(w, (people.get(who) or {}).get("traditional_contributions"), c) for who, w in (facts.get("worksheet_1_1") or {}).items() if w}
    exact = lo + sum(L[9] for L in ws.values()) if ws else None
    comp_lim = compensation_limits(people, status)
    covered = {k: bool(p.get("covered_by_workplace_plan")) for k, p in people.items()}
    out, ded_total, used_ws = {}, 0, False
    for who, p in people.items():
        trad = dollars(p.get("traditional_contributions"))
        prior_x = dollars(p.get("prior_excess"))
        lim = dollar_limit(p.get("date_of_birth"), c)
        if (trad or prior_x) and lim is None:
            gaps.append({"gap_id": f"{who}_dob", "question": f"What is the {who}'s date of birth? Age 50 by the end of {tax_year} raises the IRA limit to ${c['contribution_limit_50_plus']['value']:,}."}); continue
        if not trad and not prior_x:
            out[who] = {"contributions": 0, "deduction": 0, "nondeductible": 0, "excess": 0, "limit": min(lim or 0, comp_lim.get(who, 0))}
            continue
        limit = min(lim, comp_lim[who])
        within = min(trad, limit)
        other = [k for k in people if k != who]
        rng, joint_cov = range_for(p, status, any(covered[k] for k in other), facts.get("lived_with_spouse"), c)
        if rng is None:
            d, max_d = within, limit
        else:
            d_lo = worksheet_1_2(lo, rng, joint_cov, lim == c["contribution_limit_50_plus"]["value"], comp_lim[who], min(trad, lim), c)
            d_hi = worksheet_1_2(hi, rng, joint_cov, lim == c["contribution_limit_50_plus"]["value"], comp_lim[who], min(trad, lim), c)
            m_used = lo
            if d_lo != d_hi and exact is not None:
                used_ws, m_used = True, exact
                d_lo = d_hi = worksheet_1_2(exact, rng, joint_cov, lim == c["contribution_limit_50_plus"]["value"], comp_lim[who], min(trad, lim), c)
            if d_lo != d_hi:
                gaps.append({"gap_id": f"{who}_worksheet_1_1", "question": f"Your IRA deduction is partly phased out and depends on how much of this year's IRA distributions or conversions is taxable. What was your IRA basis at the end of {tax_year - 1} (last Form 8606, line 14) and the value of all your traditional, SEP and SIMPLE IRAs on December 31, {tax_year}?"}); continue
            if facts.get("social_security_benefits") and min(lo, exact if exact is not None else lo) < rng[1]:
                oos.append({"item": f"{who}_ira_deduction_with_social_security", "why": "With social security benefits and a workplace plan, the IRA deduction needs Pub 590-A Appendix B worksheets. Not built yet."}); continue
            d = d_lo
            max_d = worksheet_1_2(m_used, rng, joint_cov, lim == c["contribution_limit_50_plus"]["value"], comp_lim[who], lim, c)
        ws15 = None
        if prior_x:
            # Pub 590-A Worksheet 1-5: excess contributions left in the IRA from earlier years, deductible up to this year's unused room
            ws15 = {1: max_d, 2: trad, 3: max(0, max_d - trad), 4: prior_x}
            ws15[5] = min(ws15[3], ws15[4])
        if p.get("deduct_less") is not None:
            d = min(d, max(0, dollars(p["deduct_less"])))
        nondeductible = within - d
        if ws15:
            d += ws15[5]
        out[who] = {"contributions": trad, "limit": limit, "phaseout_range": rng, "deduction": d, "nondeductible": nondeductible, "excess": trad - within,
                    **({"worksheet_1_5": ws15} if ws15 else {})}
        ded_total += d
    return {"skill": "ira-deduction", "tax_year": tax_year, "rules_status": c["status"], "required": ded_total > 0, "people": out,
            "worksheet_1_1": ws if used_ws else {}, "magi_worksheet_1_1": exact if used_ws else None,
            "lines": {"20": ded_total},
            "gives_lines": {"schedule_1.ira_deduction": ded_total,
                            **{f"form_8606.{w}.line_1": v["nondeductible"] for w, v in out.items()},
                            **{f"form_5329.{w}.line_15_excess": v["excess"] for w, v in out.items()}},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
