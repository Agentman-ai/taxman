"""Form 7203 (Rev. 12-2022, used for 2025): S corporation shareholder stock and debt basis.

Built: Part I stock basis, Part II debt basis for one loan (formal note or open account), Part III
allowable loss and deduction items with prior-year carryovers, default ordering (nondeductible
items before losses). Not built: the Regs. 1.1367-1(g) election, more than one loan, debt basis
restoration in a year with distributions, partial stock sales or redemptions (line 13 is taken as given).

Facts: beginning_stock_basis, contributions, income {"3a".."3m"}, distributions,
nondeductible {"8a","8b","8c"}, other_decreases (line 13), losses {"35".."46"} (positive amounts),
carryover {"35".."46"} (from last year's column e), loan {beginning_balance, additional,
repayment, beginning_debt_basis, kind: "formal"|"open_account"}, elect_1367_1g.
"""
import json, os
from decimal import Decimal as D
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rules(tax_year):
    return json.load(open(os.path.join(HERE, "rules", str(tax_year), "constants.json")))

def dollars(x):
    return int(round(float(x or 0)))

def required(facts):
    return facts.get("beginning_stock_basis") is not None

def prorate(total_allow, amounts):
    """Allocate total_allow across amounts pro rata (i7203 Part III), whole dollars, remainder to the largest."""
    tot = sum(amounts.values())
    if tot <= total_allow:
        return dict(amounts)
    out = {k: int(D(v) * D(total_allow) / D(tot)) for k, v in amounts.items()}
    left = total_allow - sum(out.values())
    for k in sorted(amounts, key=lambda k: -amounts[k]):
        if left <= 0: break
        out[k] += 1; left -= 1
    return out

def run(facts, tax_year=2025):
    c = rules(tax_year)
    oos, gaps, L = [], [], {}
    if facts.get("elect_1367_1g"):
        oos.append({"item": "election_1367_1g", "why": "The election to take losses before nondeductible expenses isn't built."})
    if facts.get("loans"):
        oos.append({"item": "multiple_loans", "why": "More than one shareholder loan isn't built."})
    inc = {k: dollars(v) for k, v in (facts.get("income") or {}).items()}
    L["1"] = max(0, dollars(facts.get("beginning_stock_basis")))
    L["2"] = dollars(facts.get("contributions"))
    for k in c["income_lines"]:
        L[k] = inc.get(k, 0)
    L["4"] = sum(L[k] for k in c["income_lines"])
    L["5"] = L["1"] + L["2"] + L["4"]
    L["6"] = dollars(facts.get("distributions"))
    distribution_gain = max(0, L["6"] - L["5"])
    L["7"] = max(0, L["5"] - L["6"])
    nd = {k: dollars(v) for k, v in (facts.get("nondeductible") or {}).items()}
    for k in ("8a", "8b", "8c"):
        L[k] = nd.get(k, 0)
    L["9"] = L["8a"] + L["8b"] + L["8c"]
    L["10"] = max(0, L["7"] - L["9"])
    # Part III columns a, b
    cur = {k: dollars((facts.get("losses") or {}).get(k)) for k in c["loss_lines"]}
    cf = {k: dollars((facts.get("carryover") or {}).get(k)) for k in c["loss_lines"]}
    tot = {k: cur[k] + cf[k] for k in c["loss_lines"]}
    # Part II, one loan
    ln = facts.get("loan") or {}
    P = {}
    P["16"] = dollars(ln.get("beginning_balance")); P["17"] = dollars(ln.get("additional"))
    P["18"] = P["16"] + P["17"]; P["19"] = dollars(ln.get("repayment")); P["20"] = P["18"] - P["19"]
    P["21"] = dollars(ln.get("beginning_debt_basis", P["16"])); P["22"] = P["17"]
    net_increase = max(0, L["4"] - L["6"] - L["9"] - sum(cur.values()))
    P["23"] = min(net_increase, max(0, P["18"] - P["21"] - P["22"])) if P["18"] else 0
    if P["23"] and L["6"]:
        oos.append({"item": "debt_restoration_with_distributions", "why": "Debt basis restoration in a year with distributions isn't built."})
    P["24"] = P["21"] + P["22"] + P["23"]
    P["25"] = (D(P["24"]) / D(P["18"])) if P["18"] else D(0)
    P["26"] = dollars(D(P["19"]) * P["25"]) if P["19"] else 0
    P["27"] = P["24"] - P["26"]
    P["28"] = max(0, L["9"] - L["7"])
    P["29"] = max(0, P["27"] - P["28"])
    col_c = prorate(L["10"], tot)
    rest = {k: tot[k] - col_c[k] for k in tot}
    col_d = prorate(P["29"], rest)
    col_e = {k: rest[k] - col_d[k] for k in tot}
    L["11"] = sum(col_c.values()); P["30"] = sum(col_d.values())
    P["31"] = P["29"] - P["30"]
    L["12"] = P["23"]
    L["13"] = dollars(facts.get("other_decreases"))
    L["14"] = L["11"] + L["12"] + L["13"]
    L["15"] = max(0, L["10"] - L["14"])
    P["32"] = P["19"]; P["33"] = P["26"]; P["34"] = max(0, P["32"] - P["33"])
    III = {k: {"a": cur[k], "b": cf[k], "c": col_c[k], "d": col_d[k], "e": col_e[k]} for k in c["loss_lines"]}
    allowed = {c["loss_lines"][k]: col_c[k] + col_d[k] for k in c["loss_lines"]}
    return {"skill": "form-7203", "tax_year": tax_year, "rules_status": "final", "required": required(facts),
            "lines": {**L, **P}, "part_iii": III,
            "gives_lines": {"schedule_e.allowed_losses": allowed,
                            "carryover_to_2026": {k: v for k, v in col_e.items() if v},
                            "form_8949.distribution_gain": distribution_gain,
                            "loan_repayment_gain": {"amount": P["34"], "character": "ordinary (Form 4797)" if ln.get("kind") == "open_account" else "capital (Form 8949)"},
                            "ending_stock_basis": L["15"], "ending_debt_basis": P["31"]},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
