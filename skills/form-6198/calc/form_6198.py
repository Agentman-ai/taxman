"""Form 6198 (Rev. November 2025): at-risk limitations, one activity per run.

Facts: activity, items {"1": ordinary income or loss, "2a"/"2b"/"2c": gains or losses on dispositions, "3": other income
and gains, "4": other deductions and losses (a positive number)}, prior_disallowed (losses carried over from last year,
by item, added to this year's items), simplified {"6": adjusted basis at the start of the year (not below 0), "7": increases,
"9": decreases}, detailed {"11", "12", "14" (at the effective date) or "15b" (prior year's line 19b), "16": increases since,
"18": decreases since}.
item_4_parts {name: amount}: the losses that make up line 4 (for a K-1: section 179, rental real estate loss from box 2,
other rental loss from box 3, which aren't on line 1); they are added to items["4"] and the line 4 allowed amount is split
among them by size.
Gives the allowed loss for each item (in proportion to its share of the line 5 loss) and the carryover to 2026.
Not built: recapture when the amount at risk falls below zero (Pub. 925); passive activities still go through Form 8582.
"""
import json, os
from decimal import Decimal as D
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rules(tax_year):
    with open(os.path.join(HERE, "rules", str(tax_year), "constants.json")) as fh:
        return json.load(fh)

def dollars(x):
    return int(round(float(x or 0)))

def required(facts):
    return bool(facts.get("items"))

def run(facts, tax_year=2025):
    c = rules(tax_year)
    oos, gaps, L = [], [], {}
    parts = {k: dollars(v) for k, v in (facts.get("item_4_parts") or {}).items() if dollars(v) > 0}
    it = {k: dollars((facts.get("items") or {}).get(k)) + (sum(parts.values()) if k == "4" else 0) + dollars((facts.get("prior_disallowed") or {}).get(k)) * (-1 if k != "4" else 1)
          for k in ("1", "2a", "2b", "2c", "3", "4")}
    L.update(it)
    L["5"] = it["1"] + it["2a"] + it["2b"] + it["2c"] + it["3"] - it["4"]
    s, d = facts.get("simplified"), facts.get("detailed")
    if s is None and d is None:
        gaps.append({"item": "amount_at_risk", "question": f"{facts.get('activity', 'The activity')}: what was your adjusted basis (amount at risk) at the start of {tax_year}, and what was added and taken out during the year?"})
        s = {}
    if s is not None:
        L["6"] = max(0, dollars(s.get("6"))); L["7"] = dollars(s.get("7")); L["8"] = L["6"] + L["7"]
        L["9"] = dollars(s.get("9")); L["10a"] = L["8"] - L["9"]; L["10b"] = max(0, L["10a"])
    if d is not None:
        if d.get("15b") is not None:
            L["15"] = dollars(d["15b"])
        else:
            L["11"] = max(0, dollars(d.get("11"))); L["12"] = dollars(d.get("12")); L["13"] = L["11"] + L["12"]
            L["14"] = dollars(d.get("14")); L["15"] = max(0, L["13"] - L["14"])
        L["16"] = dollars(d.get("16")); L["17"] = L["15"] + L["16"]; L["18"] = dollars(d.get("18"))
        L["19a"] = L["17"] - L["18"]; L["19b"] = max(0, L["19a"])
    if min(L.get("10a", 0), L.get("19a", 0)) < 0 and max(L.get("10b", 0), L.get("19b", 0)) == 0:
        oos.append({"item": "at_risk_below_zero", "why": "The amount at risk fell below zero; recapture income may apply (Pub. 925); not built."})
    L["20"] = max(L.get("10b", 0), L.get("19b", 0))
    loss = -L["5"] if L["5"] < 0 else 0
    L["21"] = min(loss, L["20"]) if loss else 0
    # allowed share of each loss item (Instructions for Form 6198, line 21)
    losses = {k: (-v if k != "4" else v) for k, v in it.items() if (v < 0 if k != "4" else v > 0)}
    tot = sum(losses.values())
    allowed, carry = {}, {}
    if loss and tot:
        frac = D(L["21"]) / D(tot) if L["21"] < loss else D(1)
        for k, v in losses.items():
            allowed[k] = int((D(v) * frac).quantize(D("1")))
            if v - allowed[k]:
                carry[k] = v - allowed[k]
    by_part = {}
    if parts:   # split line 4's allowed amount among its parts by size; rounding remainder to the largest
        a4 = allowed.get("4", 0) if loss else sum(parts.values())
        tp = sum(parts.values())
        by_part = {k: int((D(a4) * v / tp).quantize(D("1"))) for k, v in parts.items()}
        if by_part and sum(by_part.values()) != a4:
            big = max(parts, key=lambda k: parts[k]); by_part[big] += a4 - sum(by_part.values())
    return {"skill": "form-6198", "tax_year": tax_year, "rules_status": "final", "required": required(facts) or bool(parts),
            "lines": L, "allowed_by_item": allowed, "allowed_by_part": by_part,
            "gives_lines": {"deductible_loss": L["21"], "carryover_to_2026": carry, "limited": bool(loss and L["21"] < loss)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not [g for g in gaps if "question" in g]}
