"""Form 8962: premium tax credit (rules per year in rules/{year}/; 2026: no credit above 400% of the poverty line, no repayment limit). Reconciles advance payments (APTC) from Form 1095-A.
Net credit (line 26) goes to Schedule 3 line 9; excess APTC repayment (line 29) to Schedule 2 line 1a."""
from decimal import Decimal, ROUND_HALF_UP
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

def applicable_figure(line5, c):
    """Table 2: whole-percent line 5 -> applicable figure (4 decimals)."""
    a = c["applicable_figure"]
    if line5 > 400 and a.get("above_400") == "no_credit":
        return Decimal(0)
    if line5 >= 400 and a.get("top") is not None:
        return Decimal(a["top"])
    for lo, hi, start, end in a["bands"]:
        if lo <= line5 <= hi:
            f = Decimal(start) + (Decimal(end) - Decimal(start)) * Decimal(line5 - lo) / Decimal(hi - lo)
            return f.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return Decimal(0)

def poverty_line(size, state, c):
    t = (c.get("poverty_line") or c["poverty_line_2024"])["alaska" if state == "AK" else "hawaii" if state == "HI" else "48_states_dc"]
    return t["first"] + t["each_additional"] * (size - 1)

def line_5(line3, line4, c):
    """Household income as a percentage of the poverty line: the ratio's digits after two decimal places are dropped
    (0.9984 -> 99, 1.8565 -> 185), and anything over 400% is entered as 401 (2025 Instructions for Form 8962, line 5)."""
    pct = int(Decimal(line3) * 100 / Decimal(line4)) if line4 else 0
    return min(pct, c["line_5_cap"])

def repayment_limit(line5, single, c):
    if c.get("repayment_limit") is None or line5 >= 400:
        return None
    for lo, hi, amt in c["repayment_limit"]["single" if single else "other"]:
        if lo <= line5 < hi:
            return amt
    return None

def run(facts, tax_year):
    """facts: filing_status, tax_family_size, state (2-letter, for AK/HI), magi (line 2a: AGI + tax-exempt interest +
    nontaxable Social Security + excluded foreign income), dependents_magi (line 2b, only dependents required to file),
    can_be_claimed_as_dependent, mfs_exception (domestic abuse or spousal abandonment), marketplace_estimated_at_least_100 (bool),
    policies: [{annual: {premium, slcsp, aptc}} or {months: [{month, premium, slcsp, aptc}]}, shared_with_another_taxpayer,
                premiums_unpaid_months], other_coverage_eligible (any month someone was eligible for employer coverage, Medicaid,
    CHIP or Medicare), alternative_marriage_calculation, self_employed_health_insurance_on_marketplace_plan."""
    c = load_rules(tax_year)
    gaps, oos, notes = [], [], []
    pols = facts.get("policies") or []
    if not pols:
        return {"skill": "form-8962", "tax_year": tax_year, "rules_status": c["status"], "required": False, "lines": {},
                "gives_lines": {"schedule_3.net_premium_tax_credit": 0, "schedule_2.excess_aptc_repayment": 0},
                "out_of_scope": [], "open_items": [], "ready": True}
    st = facts["filing_status"]
    if any(p.get("shared_with_another_taxpayer") for p in pols) or facts.get("alternative_marriage_calculation"):
        oos.append({"item": "form_8962_part_iv_v", "why": "Shared policy allocation (Part IV) or the alternative calculation for year of marriage (Part V) is not built."})
    if facts.get("self_employed_health_insurance_on_marketplace_plan"):
        oos.append({"item": "form_8962_sehi", "why": "Self-employed health insurance deduction for a Marketplace plan needs the Pub. 974 iterative calculation; not built."})
    if facts.get("other_coverage_eligible") is None:
        gaps.append({"gap_id": "8962_other_coverage", "question": "In any month you had Marketplace coverage, was anyone on it eligible for coverage through a job, Medicaid, CHIP or Medicare? (Months they were eligible may not qualify.)"})
    elif facts["other_coverage_eligible"]:
        oos.append({"item": "form_8962_coverage_months", "why": "Someone was eligible for other minimum essential coverage; working out which months count isn't built."})
    L = {}
    size = int(facts.get("tax_family_size") or (2 if st == "mfj" else 1))
    L["1"] = size
    L["2a"] = dollars(facts.get("magi"))
    L["2b"] = dollars(facts.get("dependents_magi"))
    L["3"] = max(0, L["2a"] + L["2b"])
    L["4"] = poverty_line(size, facts.get("state"), c)
    L["5"] = line_5(L["3"], L["4"], c)
    applicable = True
    why = None
    if facts.get("can_be_claimed_as_dependent"):
        applicable, why = False, "You can be claimed as someone else's dependent."
    elif st == "mfs" and not facts.get("mfs_exception"):
        applicable, why = False, "Married filing separately without the domestic abuse or spousal abandonment exception."
    elif L["5"] < 100:
        if facts.get("marketplace_estimated_at_least_100") is None:
            gaps.append({"gap_id": "8962_below_100", "question": "Your household income is under 100% of the poverty line. When you enrolled, did the Marketplace estimate your income would be at least 100% of it, and were advance payments made for at least one month?"})
        elif not facts["marketplace_estimated_at_least_100"]:
            applicable, why = False, "Household income under 100% of the poverty line, and the Marketplace exception doesn't apply."
    if applicable and L["5"] > 400 and c["applicable_figure"].get("above_400") == "no_credit":
        applicable, why = False, "Household income is above 400% of the federal poverty line, so there is no premium tax credit for this year."
    L["6"] = applicable
    L["7"] = str(applicable_figure(L["5"], c))
    L["8a"] = dollars(Decimal(L["3"]) * Decimal(L["7"]))
    L["8b"] = dollars(Decimal(L["8a"]) / Decimal(12))
    months = {}
    annual = {"premium": 0, "slcsp": 0, "aptc": 0}
    use_annual = all("annual" in p for p in pols) and len(pols) == 1
    for p in pols:
        if "annual" in p:
            for k in annual: annual[k] += dollars(p["annual"].get(k))
            if not use_annual:
                for m in range(1, 13):
                    mm = months.setdefault(m, {"premium": 0, "slcsp": 0, "aptc": 0})
                    for k in annual: mm[k] += dollars(Decimal(dollars(p["annual"].get(k))) / 12)
        for row in p.get("months") or []:
            m = months.setdefault(int(row["month"]), {"premium": 0, "slcsp": 0, "aptc": 0})
            unpaid = int(row["month"]) in (p.get("premiums_unpaid_months") or [])
            m["premium"] += 0 if unpaid else dollars(row.get("premium"))
            m["slcsp"] = max(m["slcsp"], dollars(row.get("slcsp")))   # same state and policy family: one SLCSP
            m["aptc"] += dollars(row.get("aptc"))
    L["10"] = use_annual
    if use_annual:
        d = max(0, annual["slcsp"] - L["8a"])
        L["11"] = {"a": annual["premium"], "b": annual["slcsp"], "c": L["8a"], "d": d, "e": min(annual["premium"], d), "f": annual["aptc"]}
        L["24"] = L["11"]["e"] if applicable else 0
        L["25"] = L["11"]["f"]
    else:
        tot_e = tot_f = 0
        for m in range(1, 13):
            r = months.get(m)
            if not r:
                continue
            cc = L["8b"] if (r["premium"] or r["slcsp"]) else 0
            d = max(0, r["slcsp"] - cc)
            e = min(r["premium"], d)
            L[str(11 + m)] = {"a": r["premium"], "b": r["slcsp"], "c": cc, "d": d, "e": e, "f": r["aptc"]}
            tot_e += e; tot_f += r["aptc"]
        L["24"] = tot_e if applicable else 0
        L["25"] = tot_f
    L["26"] = max(0, L["24"] - L["25"])
    L["27"] = max(0, L["25"] - L["24"])
    lim = repayment_limit(L["5"], st == "single", c) if L["27"] else None
    L["28"] = lim
    L["29"] = L["27"] if lim is None else min(L["27"], lim)
    if why:
        notes.append(f"Not an applicable taxpayer: {why} No premium tax credit; advance payments are repaid" + (" in full (no repayment limit this year)." if c.get("repayment_limit") is None else " subject to line 28."))
    if st == "mfs" and not facts.get("mfs_exception") and any(p.get("covers_spouse_tax_family") for p in pols):
        oos.append({"item": "form_8962_mfs_half", "why": "MFS with a policy that also covered the spouse's tax family: the half-APTC rule isn't built."})
    ok = not oos and not gaps
    return {"skill": "form-8962", "tax_year": tax_year, "rules_status": c["status"], "required": True, "lines": L, "notes": notes,
            "gives_lines": {"schedule_3.net_premium_tax_credit": L["26"] if ok else 0,
                            "schedule_2.excess_aptc_repayment": L["29"] if ok else 0},
            "out_of_scope": oos, "open_items": gaps, "ready": ok}
