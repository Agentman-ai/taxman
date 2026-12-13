"""Form 8995-A (2025): qualified business income deduction above the simplified-form threshold.

Built: Part II (lines 2-16) per business, Part III phased-in reduction (lines 17-26), Part IV (lines 27-40, without the
cooperative DPAD), Schedule A applicable percentage for specified service businesses, and Schedule C loss netting
(a business loss and a prior-year QBI loss apportioned to businesses with positive QBI in proportion to their QBI).
Not built (refer out): aggregation (Schedule B), patrons of cooperatives (Schedule D, line 38), PTP income.
Amounts keep cents, as the form does.

Facts: filing_status, taxable_income_before_qbi, net_capital_gain_plus_qualified_dividends, deductible_se_tax (when rows
don't carry their share), qbi_loss_carryforward, reit_dividends, reit_ptp_loss_carryforward,
businesses: [{name, net_profit, self_employed_health_insurance, retirement_contributions, deductible_se_tax,
              specified_service (bool), w2_wages, ubia, aggregated, cooperative_patron}]
"""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
C2 = Decimal("0.01")

def load_rules(tax_year):
    with open(os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")) as fh:
        return json.load(fh)

def D(x):
    return Decimal(str(x or 0))

def cents(x):
    return x.quantize(C2, rounding=ROUND_HALF_UP)

def run(facts, tax_year):
    c = load_rules(tax_year)
    st = facts["filing_status"]
    oos, gaps = [], []
    ti = D(facts.get("taxable_income_before_qbi"))
    thr, rng = D(c["threshold"]["by_filing_status"][st]), D(c["phase_in_range"]["by_filing_status"][st])
    rate = D(c["rate"]["value"])
    bs = facts.get("businesses", [])
    for b in bs:
        for k, why in (("aggregated", "aggregation (Schedule B)"), ("cooperative_patron", "patron of a cooperative (Schedule D)")):
            if b.get(k):
                oos.append({"item": f"8995a_{k}", "why": f"{b.get('name')}: {why} isn't built."})
        if ti > thr and (b.get("w2_wages") is None or b.get("ubia") is None) and D(b.get("net_profit")) > 0:
            gaps.append({"gap_id": f"8995a_{b.get('name')}_wages", "question": f"{b.get('name')}: what W-2 wages did it pay in {tax_year}, and what is the original cost (UBIA) of its depreciable property still in use? Above ${thr:,.0f} the deduction is limited by them."})
        if b.get("specified_service") is None and ti > thr:
            gaps.append({"gap_id": f"8995a_{b.get('name')}_sstb", "question": f"{b.get('name')}: is it a specified service business (health, law, accounting, consulting, financial services, performing arts, athletics, or one whose main asset is the owner's skill or reputation)?"})
    if D(facts.get("ptp_income")):
        oos.append({"item": "ptp_income", "why": "Publicly traded partnership income isn't built."})
    se_total = D(facts.get("deductible_se_tax"))
    pos = [max(D(b["net_profit"]), 0) for b in bs]
    rows = []
    for i, b in enumerate(bs):
        se = D(b["deductible_se_tax"]) if "deductible_se_tax" in b else (cents(se_total * pos[i] / sum(pos)) if sum(pos) else Decimal(0))
        q = cents(D(b["net_profit"]) - se - D(b.get("self_employed_health_insurance")) - D(b.get("retirement_contributions")))
        rows.append({"name": b.get("name", ""), "qbi": q, "w2": D(b.get("w2_wages")), "ubia": D(b.get("ubia")), "sstb": bool(b.get("specified_service")),
                     "materially_participates": b.get("materially_participates")})
    # Schedule A: applicable percentage for specified service businesses
    if ti <= thr:
        app = Decimal(1)
    elif ti <= thr + rng:
        app = Decimal(1) - (ti - thr) / rng
    else:
        app = Decimal(0)
    for r in rows:
        if r["sstb"]:
            r["applicable_percentage"] = str(app)
            r["qbi"], r["w2"], r["ubia"] = cents(r["qbi"] * app), cents(r["w2"] * app), cents(r["ubia"] * app)
    # Schedule C: losses (this year's and the carryforward) apportioned to businesses with positive QBI by their QBI
    loss = sum((-r["qbi"] for r in rows if r["qbi"] < 0), Decimal(0)) + D(facts.get("qbi_loss_carryforward"))
    gain_rows = [r for r in rows if r["qbi"] > 0]
    gtot = sum((r["qbi"] for r in gain_rows), Decimal(0))
    carry = Decimal(0)
    if loss:
        if loss >= gtot:
            carry = loss - gtot
            for r in gain_rows: r["qbi_after_loss"] = Decimal(0)
        else:
            left = loss
            for j, r in enumerate(gain_rows):
                share = cents(loss * r["qbi"] / gtot) if j < len(gain_rows) - 1 else left
                left -= share
                r["qbi_after_loss"] = r["qbi"] - share
    cols = []
    for r in gain_rows:
        L = {"2": r.get("qbi_after_loss", r["qbi"])}
        L["3"] = cents(L["2"] * rate)
        if ti <= thr:
            L["13"] = L["3"]
        else:
            L["4"] = r["w2"]; L["5"] = cents(L["4"] * D(c["wage_rate"]["value"])); L["6"] = cents(L["4"] * D(c["wage_rate_alt"]["value"]))
            L["7"] = r["ubia"]; L["8"] = cents(L["7"] * D(c["ubia_rate"]["value"])); L["9"] = L["6"] + L["8"]
            L["10"] = max(L["5"], L["9"]); L["11"] = min(L["3"], L["10"])
            L["12"] = Decimal(0)
            if ti <= thr + rng and L["10"] < L["3"]:     # Part III phased-in reduction
                P = {"17": L["3"], "18": L["10"]}; P["19"] = P["17"] - P["18"]
                P["20"], P["21"] = ti, thr; P["22"] = P["20"] - P["21"]; P["23"] = rng
                P["24"] = P["22"] / P["23"]; P["25"] = cents(P["19"] * P["24"]); P["26"] = P["17"] - P["25"]
                L["12"] = P["26"]; L["part_iii"] = {k: str(v) for k, v in P.items()}
            L["13"] = max(L["11"], L["12"])
        L["14"] = Decimal(0); L["15"] = L["13"] - L["14"]
        cols.append({"name": r["name"], **{k: (v if isinstance(v, dict) else str(v)) for k, v in L.items()}})
    T = {}
    T["27"] = sum((D(cl["15"]) for cl in cols), Decimal(0))
    T["28"] = D(facts.get("reit_dividends"))
    T["29"] = -D(facts.get("reit_ptp_loss_carryforward"))
    T["30"] = max(Decimal(0), T["28"] + T["29"])
    T["31"] = cents(T["30"] * rate)
    T["32"] = T["27"] + T["31"]
    T["33"] = ti
    T["34"] = D(facts.get("net_capital_gain_plus_qualified_dividends"))
    T["35"] = max(Decimal(0), T["33"] - T["34"])
    T["36"] = cents(T["35"] * rate)
    T["37"] = min(T["32"], T["36"])
    T["38"] = Decimal(0)
    T["39"] = T["37"] + T["38"]
    md = c.get("minimum_deduction")
    if md:   # 2026 layout: line 40 minimum deduction, 41 the greater, 42 REIT/PTP carryforward (2026 Form 8995-A)
        active = sum((r["qbi"] for r in rows if r.get("materially_participates") is True), Decimal(0))
        T["40"] = Decimal(md["amount"]) if active >= Decimal(md["active_qbi_at_least"]) else Decimal(0)
        T["41"] = max(T["39"], T["40"])
        T["42"] = min(Decimal(0), T["28"] + T["29"])
        ded, rcf = T["41"], T["42"]
    else:
        T["40"] = min(Decimal(0), T["28"] + T["29"])
        ded, rcf = T["39"], T["40"]
    return {"skill": "form-8995-a", "tax_year": tax_year, "rules_status": c["status"],
            "businesses": cols, "lines": {k: str(v) for k, v in T.items()}, "applicable_percentage": str(app),
            "gives_lines": {"form_1040.business_income_deduction": str(ded), "carryforward.qbi_loss": str(carry),
                            "carryforward.reit_ptp_loss": str(-rcf)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
