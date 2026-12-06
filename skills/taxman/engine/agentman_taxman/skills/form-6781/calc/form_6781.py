"""Form 6781 (2025): section 1256 contracts marked to market (Part I) and straddles (Part II). Gives Schedule D line 4
(lines 8, 11a, 13a) and line 11 (lines 9, 11b, 13b). Standard library only."""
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


def run(facts, tax_year):
    """facts: contracts [{account, amount}] (line 1: 1099-B box 11 aggregate profit or loss, one row per account; losses negative),
    adjustments_1099b (line 4: straddle/hedging adjustments, signed), carryback_loss (line 6, box D: the net section 1256 contracts
    loss you elect to carry back, as a positive number), straddle_losses [{description, short_term (bool), sales_price, basis,
    unrecognized_gain}] (line 10), straddle_gains [{description, short_term, sales_price, basis}] (line 12), unrecognized_positions
    [{description, fmv, basis}] (Part III memo), elections {mixed_straddle, straddle_by_straddle, mixed_straddle_account} (refer out),
    collectibles_in_part_ii (refer out)."""
    c = load_rules(tax_year)
    oos, notes = [], []
    for k, name in (("mixed_straddle", "box A mixed straddle election"), ("straddle_by_straddle", "box B straddle-by-straddle identification"),
                    ("mixed_straddle_account", "box C mixed straddle account")):
        if (facts.get("elections") or {}).get(k):
            oos.append({"item": f"6781_{k}", "why": f"Form 6781 {name} (Temporary Regs. 1.1092(b)-3T/-4T) isn't built."})
    if facts.get("collectibles_in_part_ii"):
        oos.append({"item": "6781_collectibles", "why": "Collectibles gain or loss in Part II goes on the 28% Rate Gain Worksheet line 3, which isn't built."})
    rows = facts.get("contracts") or []
    L = {"2b": sum(min(0, dollars(r.get("amount"))) for r in rows), "2c": sum(max(0, dollars(r.get("amount"))) for r in rows)}
    L["3"] = L["2b"] + L["2c"]
    L["4"] = dollars(facts.get("adjustments_1099b"))
    L["5"] = L["3"] + L["4"]
    L["6"] = 0
    if facts.get("carryback_loss"):
        if L["5"] >= 0:
            notes.append("Box D needs a net loss on line 5; the carryback was ignored.")
        else:
            L["6"] = min(dollars(facts["carryback_loss"]), -L["5"])
            notes.append("Box D: carry the line 6 loss back on Form 1045 or an amended return (amended Form 6781 line 1 and Schedule D for each year).")
    L["7"] = L["5"] + L["6"]
    L["8"] = dollars(Decimal(L["7"]) * Decimal(c["short_term_share"]["value"]))
    L["9"] = dollars(Decimal(L["7"]) * Decimal(c["long_term_share"]["value"]))
    s10 = []
    for x in facts.get("straddle_losses") or []:
        f_ = max(0, dollars(x.get("basis")) - dollars(x.get("sales_price")))
        h = max(0, f_ - dollars(x.get("unrecognized_gain")))
        s10.append({"description": x.get("description"), "short_term": bool(x.get("short_term")), "f": f_, "g": dollars(x.get("unrecognized_gain")), "h": h,
                    "deferred": f_ - h})
    L["11a"] = -sum(x["h"] for x in s10 if x["short_term"])
    L["11b"] = -sum(x["h"] for x in s10 if not x["short_term"])
    s12 = [{"description": x.get("description"), "short_term": bool(x.get("short_term")),
            "f": max(0, dollars(x.get("sales_price")) - dollars(x.get("basis")))} for x in facts.get("straddle_gains") or []]
    L["13a"] = sum(x["f"] for x in s12 if x["short_term"])
    L["13b"] = sum(x["f"] for x in s12 if not x["short_term"])
    part3 = [{"description": x.get("description"), "e": max(0, dollars(x.get("fmv")) - dollars(x.get("basis")))} for x in facts.get("unrecognized_positions") or []]
    deferred = sum(x["deferred"] for x in s10)
    if deferred:
        notes.append(f"Straddle losses of ${deferred:,} are deferred (unrecognized gain on offsetting positions); carry them to 2026 as if incurred then.")
    short, long_ = L["8"] + L["11a"] + L["13a"], L["9"] + L["11b"] + L["13b"]
    return {"skill": "form-6781", "tax_year": tax_year, "rules_status": c["status"], "required": bool(rows or s10 or s12),
            "lines": L, "line_10": s10, "line_12": s12, "part_iii": part3, "deferred_straddle_loss": deferred, "notes": notes,
            "gives_lines": {"schedule_d.line_4_form_6781": short, "schedule_d.line_11_form_6781": long_},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
