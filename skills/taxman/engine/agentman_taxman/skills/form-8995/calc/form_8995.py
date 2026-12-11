"""Form 8995 (qualified business income deduction, simplified). Amounts keep cents, as the
form and the IRS test returns do. Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
C2 = Decimal("0.01")

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def D(x):
    return Decimal(str(x or 0))

def cents(x):
    return x.quantize(C2, rounding=ROUND_HALF_UP)

def allocate_se_deduction(businesses, deductible_se_tax):
    """Deductible SE tax split across profitable businesses by profit."""
    pos = [max(D(b["net_profit"]), 0) for b in businesses]
    tot = sum(pos)
    return [cents(D(deductible_se_tax) * p / tot) if tot else Decimal(0) for p in pos]

def run(facts, tax_year):
    """facts: filing_status, taxable_income_before_qbi (1040 line 11a minus 12e minus 13b),
    net_capital_gain_plus_qualified_dividends,
    businesses: [{"name", "net_profit", "self_employed_health_insurance", "retirement_contributions",
                  "specified_service": bool, "deductible_se_tax" (optional: this row's share; when every row has it, no split)}],
    deductible_se_tax (total, split by profit when rows don't carry their own share),
    qbi_loss_carryforward (positive number), reit_dividends (1099-DIV box 5), ptp_income,
    reit_ptp_loss_carryforward (positive number), cooperative_patron (bool)."""
    c = load_rules(tax_year)
    oos = []
    status = facts["filing_status"]
    ti = D(facts.get("taxable_income_before_qbi"))
    if ti > c["threshold"]["by_filing_status"][status]:
        oos.append({"item": "form_8995a", "why": "Taxable income is over the simplified-form limit. Form 8995-A (wage and property limits, specified service rules) is not built yet."})
    if facts.get("cooperative_patron"):
        oos.append({"item": "cooperative_patron", "why": "Patrons of agricultural or horticultural cooperatives must use Form 8995-A."})
    if D(facts.get("ptp_income")):
        oos.append({"item": "ptp_income", "why": "Publicly traded partnership income needs the partnership statement skill, not built yet."})
    bs = facts.get("businesses", [])
    if bs and all("deductible_se_tax" in b for b in bs):     # caller already split it (Schedule C and K-1 rows with SE earnings)
        se = [D(b["deductible_se_tax"]) for b in bs]
    else:
        se = allocate_se_deduction(bs, facts.get("deductible_se_tax", 0)) if bs else []
    rows = []
    for b, s in zip(bs, se):
        q = D(b["net_profit"]) - s - D(b.get("self_employed_health_insurance")) - D(b.get("retirement_contributions"))
        rows.append({"name": b.get("name", ""), "net_profit": str(D(b["net_profit"])), "less_se_tax": str(s),
                     "less_health_insurance": str(D(b.get("self_employed_health_insurance"))),
                     "less_retirement": str(D(b.get("retirement_contributions"))), "qbi": str(cents(q))})
    L = {}
    L["2"] = sum((D(r["qbi"]) for r in rows), Decimal(0))
    L["3"] = -D(facts.get("qbi_loss_carryforward"))
    L["4"] = max(Decimal(0), L["2"] + L["3"])
    L["5"] = cents(L["4"] * D(c["rate"]["value"]))
    L["6"] = D(facts.get("reit_dividends")) + D(facts.get("ptp_income"))
    L["7"] = -D(facts.get("reit_ptp_loss_carryforward"))
    L["8"] = max(Decimal(0), L["6"] + L["7"])
    L["9"] = cents(L["8"] * D(c["rate"]["value"]))
    L["10"] = L["5"] + L["9"]
    L["11"] = ti
    L["12"] = D(facts.get("net_capital_gain_plus_qualified_dividends"))
    L["13"] = max(Decimal(0), L["11"] - L["12"])
    L["14"] = cents(L["13"] * D(c["rate"]["value"]))
    L["15"] = min(L["10"], L["14"])
    md = c.get("minimum_deduction")
    if md:   # 2026 layout: line 16 minimum deduction, 17 the greater, 18-19 carryforwards (2026 Instructions for Form 8995)
        L["16"] = minimum_deduction(bs, rows, md)
        L["17"] = max(L["15"], L["16"])
        L["18"] = min(Decimal(0), L["2"] + L["3"])
        L["19"] = min(Decimal(0), L["6"] + L["7"])
        ded, qcf, rcf = L["17"], L["18"], L["19"]
    else:
        L["16"] = min(Decimal(0), L["2"] + L["3"])
        L["17"] = min(Decimal(0), L["6"] + L["7"])
        ded, qcf, rcf = L["15"], L["16"], L["17"]
    lines = {k: str(v) for k, v in L.items()}
    return {"skill": "form-8995", "tax_year": tax_year, "rules_status": c["status"], "line_1": rows, "lines": lines,
            "gives_lines": {"form_1040.business_income_deduction": str(ded),
                            "carryforward.qbi_loss": str(-qcf), "carryforward.reit_ptp_loss": str(-rcf)},
            "out_of_scope": oos, "open_items": [], "ready": not oos}


def minimum_deduction(businesses, rows, md):
    """Minimum deduction (2026 on): the amount when aggregate QBI from active businesses (material participation,
    IRC 469(h)) is at least the floor. A business counts as active only when materially_participates is true."""
    active = sum((D(r["qbi"]) for b, r in zip(businesses, rows) if b.get("materially_participates") is True), Decimal(0))
    return Decimal(md["amount"]) if active >= Decimal(md["active_qbi_at_least"]) else Decimal(0)
