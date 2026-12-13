"""Form 1062 (Rev. December 2026): election to pay the net income tax on gain from selling qualified farmland to a
qualified farmer in four equal annual installments (IRC 1062). Parts I-III; Schedule A (Form 1062) per sale. 2026 on."""
import json, os
from decimal import Decimal, ROUND_HALF_UP
_HERE = os.path.dirname(os.path.abspath(__file__))


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No Form 1062 rules for tax year {tax_year}: section 1062 applies to tax years beginning after July 4, 2025")
    with open(p) as fh:
        return json.load(fh)


def schedule_a(sale):
    """Schedule A (Form 1062) lines 9-13 for one sale, or line 13 only for a partner's or shareholder's K-1 share."""
    if sale.get("k1_share_gain") is not None:
        return {"13": dollars(sale["k1_share_gain"]), "from_k1": True}
    L = {"9": dollars(sale.get("gross_proceeds")), "10": dollars(sale.get("net_sales_price", sale.get("gross_proceeds"))),
         "11": dollars(sale.get("unadjusted_basis")), "12": dollars(sale.get("adjusted_basis"))}
    L["13"] = L["10"] - L["12"]
    return L


def run(facts, tax_year, taxfn):
    """facts: farmland_sales [{description, date_sold, gross_proceeds, net_sales_price, unadjusted_basis, adjusted_basis
    (or k1_share_gain), farm_use_10_years, covenant_10_years, buyer_qualified_farmer, elect (default True)}],
    taxable_income, tax (Form 1040 line 16), additions (Schedule 2 line 1z), credits {4a, 4b, 4c, 4d}.
    taxfn(taxable_income, gain_removed) refigures line 9 (the tax on line 8, with the same gain removed from net capital gain)."""
    c = load_rules(tax_year)
    gaps, oos, sched = [], [], []
    for s in facts.get("farmland_sales") or []:
        if s.get("elect") is False:
            continue
        name = s.get("description") or "the farmland"
        for k, q in (("farm_use_10_years", f"Was {name} used as a farm (or leased to a qualified farmer) for substantially all of the 10 years before the sale?"),
                     ("covenant_10_years", f"Is {name} subject to a covenant limiting it to farming for the 10 years after the sale (a section 1062 covenant)?"),
                     ("buyer_qualified_farmer", f"Is the buyer of {name} an individual actively engaged in farming (a qualified farmer)?")):
            if s.get(k) is None:
                gaps.append({"gap_id": f"1062_{k}", "question": q})
            elif s.get(k) is False:
                oos.append({"item": "form_1062_not_qualified", "why": f"{name}: not a qualified sale ({k.replace('_', ' ')} is no), so the section 1062 election isn't available."})
        sched.append({"description": name, **schedule_a(s)})
    if oos or gaps or not sched:
        return {"skill": "form-1062", "tax_year": tax_year, "rules_status": c["status"], "required": False, "schedules_a": sched,
                "lines": {}, "gives_lines": {"schedule_3.line_13e": 0, "form_1040.line_24b": 0}, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
    cr = facts.get("credits") or {}
    L = {"1": dollars(facts.get("tax")), "2": dollars(facts.get("additions"))}
    L["3"] = L["1"] + L["2"]
    for k in ("4a", "4b", "4c", "4d"):
        L[k] = dollars(cr.get(k))
    L["4z"] = L["4a"] + L["4b"] + L["4c"] + L["4d"]
    L["5"] = max(0, L["3"] - L["4z"])
    L["6"] = dollars(facts.get("taxable_income"))
    L["7"] = sum(x["13"] for x in sched if x["13"] > 0)
    L["8"] = max(0, L["6"] - L["7"])
    L["9"] = dollars(taxfn(L["8"], L["6"] - L["8"]))
    L["10"] = L["2"]                         # additions that don't depend on taxable income stay the same
    L["11"] = L["9"] + L["10"]
    left = L["11"]                           # refigure each credit against the lower liability, in the form's order
    for k in ("4a", "4b", "4c", "4d"):
        L["12" + k[1]] = min(L[k], left); left -= L["12" + k[1]]
    L["12z"] = min(L["12a"] + L["12b"] + L["12c"] + L["12d"], L["11"])
    L["13"] = L["11"] - L["12z"]
    L["14"] = max(0, L["5"] - L["13"])
    L["15"] = dollars(Decimal(L["14"]) * Decimal(c["installments"]["first_share"]))
    rest = L["14"] - L["15"]
    notes = [f"Section 1062: {L['14']:,} of tax on the farmland gain is paid in {c['installments']['value']} installments: {L['15']:,} now (line 24b) "
             f"and about {rest / 3:,.0f} with each of the next three returns. Attach Schedule A (Form 1062) and a copy of each section 1062 covenant."] if L["14"] else []
    return {"skill": "form-1062", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["14"]), "schedules_a": sched,
            "lines": L, "notes": notes, "remaining_installments": rest,
            "gives_lines": {"schedule_3.line_13e": L["14"], "form_1040.line_24b": L["15"]},
            "out_of_scope": [], "open_items": [], "ready": True}
