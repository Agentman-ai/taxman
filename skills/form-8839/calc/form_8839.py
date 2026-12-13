"""Form 8839 (2025): qualified adoption expenses. Part III (employer benefits, to Form 1040 line 1f)
runs first; Part II gives the refundable part (line 13, to Form 1040 line 30) and the nonrefundable
part (line 18, to Schedule 3 line 6c). Rules per year in rules/{year}/constants.json."""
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

def ratio(magi, c):
    over = magi - c["phaseout_start"]["value"]
    if over <= 0:
        return Decimal(0)
    r = (Decimal(over) / Decimal(c["phaseout_divisor"]["value"])).quantize(Decimal(1).scaleb(-c["ratio_places"]["value"]), rounding=ROUND_HALF_UP)
    return min(Decimal(1), r)

def eligible(ch, gaps, tax_year=2025):
    """Child under 18 for part of the year, or physically or mentally unable to care for themselves; has an SSN, ATIN or ITIN;
    not the spouse's child. Foreign adoptions qualify only once final."""
    name = ch.get("name", "child")
    if ch.get("spouses_child"):
        return False
    if not (ch.get("born_after_2007") or ch.get("disabled")):
        gaps.append({"gap_id": f"{name}_age", "question": f"Was {name} under 18 during {tax_year}, or unable to care for themselves? Only then is the adoption eligible."}); return False
    if not ch.get("identifying_number"):
        gaps.append({"gap_id": f"{name}_tin", "question": f"What is {name}'s SSN? If it won't arrive in time, apply for an ATIN (Form W-7A); for a child who isn't a U.S. citizen or resident, an ITIN (Form W-7)."}); return False
    return True

def part_iii(facts, c, gaps):
    """children [{name, w2_box12_t (benefits received in 2025), prior_benefits, special_needs, final_in_2025, ...}],
    magi_part_iii: AGI with all of line 23 included (+ Form 2555/4563/Puerto Rico exclusions)."""
    kids = [ch for ch in facts.get("children") or [] if dollars(ch.get("w2_box12_t"))]
    if not kids:
        return {}, {}
    L, per = {}, {}
    L["23"] = sum(dollars(ch["w2_box12_t"]) for ch in kids)
    r = ratio(dollars(facts.get("magi_part_iii")), c)
    L["27"] = f"{r:.3f}"
    L["29"] = 0
    for ch in kids:
        name = ch.get("name", "child")
        if not eligible(ch, gaps, c.get("tax_year", 2025)):
            per[name] = 0; continue
        l21 = max(0, c["max_per_child"]["value"] - dollars(ch.get("prior_benefits")))
        l24 = l21 if (ch.get("special_needs") and ch.get("final_in_2025")) else min(l21, dollars(ch["w2_box12_t"]))
        l29 = l24 - dollars(Decimal(l24) * r)
        per[name] = l29; L["29"] += l29
    L["30"] = L["29"]
    L["31"] = L["23"] - L["30"]          # may be negative (special-needs adoption with less shown in box 12)
    return L, per

def run(facts, tax_year):
    """facts: filing_status, mfs_exception (lived apart last 6 months, child lived with you more than half the year, you paid
    more than half the upkeep), magi (Form 1040 line 11b + Form 2555/4563/Puerto Rico exclusions), magi_part_iii,
    tax_line_18, credits_before_adoption (Form 1040 line 19 + Schedule 3 lines 1-4, 5b, 6d, 6f, 6g, 6l, 6m),
    carryforward_from_prior_years (line 15), children [{name, born_after_2007, disabled, special_needs, foreign,
    identifying_number, final_in_2025, final_before_2025, qualified_expenses (allocable to 2025 under the timing
    rules, including any paid with employer benefits), prior_credit_expenses (line 3), w2_box12_t, prior_benefits}]."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    if facts.get("filing_status") == "mfs" and not facts.get("mfs_exception"):
        return {"skill": "form-8839", "tax_year": tax_year, "rules_status": c["status"], "required": False, "lines": {},
                "gives_lines": {"form_1040.adoption_benefits": 0, "form_1040.refundable_adoption_credit": 0, "schedule_3.adoption_credit": 0},
                "carryforward_to_2026": 0, "out_of_scope": [], "ready": True,
                "open_items": [{"gap_id": "mfs_adoption", "note": "Married filing separately: no adoption credit or exclusion unless you lived apart the last 6 months, the child lived with you more than half the year and you paid more than half the upkeep."}]}
    p3, excluded = part_iii(facts, c, gaps)
    L = dict(p3)
    r = ratio(dollars(facts.get("magi")), c)
    kids = []
    for ch in facts.get("children") or []:
        name = ch.get("name", "child")
        if ch.get("foreign") and not (ch.get("final_in_2025") or ch.get("final_before_2025")):
            continue      # foreign adoption: no credit until final
        if not eligible(ch, [], tax_year) or not (dollars(ch.get("qualified_expenses")) or (ch.get("special_needs") and ch.get("final_in_2025"))):
            continue
        l2 = c["max_per_child"]["value"]; l3 = dollars(ch.get("prior_credit_expenses")); l4 = max(0, l2 - l3)
        if ch.get("special_needs") and ch.get("final_in_2025"):
            l5 = max(0, l2 - l3)
        else:
            l5 = max(0, dollars(ch.get("qualified_expenses")) - excluded.get(name, 0))
        l6 = min(l4, l5)
        l10 = dollars(Decimal(l6) * r)
        l11a = l6 - l10
        l11b = min(l11a, c["refundable_per_child"]["value"])
        kids.append({"name": name, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "10": l10, "11a": l11a, "11b": l11b})
    if kids or dollars(facts.get("carryforward_from_prior_years")):
        L["9"] = f"{r:.3f}"
        L["children"] = kids
        L["11c"] = sum(k["11b"] for k in kids)
        L["12"] = sum(k["11a"] for k in kids)
        L["13"] = L["11c"]
        L["14"] = max(0, L["12"] - L["13"])
        L["15"] = dollars(facts.get("carryforward_from_prior_years"))
        L["16"] = L["14"] + L["15"]
        L["17"] = min(L["16"], max(0, dollars(facts.get("tax_line_18")) - dollars(facts.get("credits_before_adoption"))))
        L["18"] = min(L["16"], L["17"])
    carry = L.get("16", 0) - L.get("18", 0)
    if carry and dollars(facts.get("carryforward_from_prior_years")):
        oos.append({"item": "adoption_carryforward_years", "why": "Some carryforward is from earlier years; which year's credit expires first (5-year limit) needs the Adoption Credit Carryforward Worksheet with the prior-year amounts by year."})
    return {"skill": "form-8839", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L), "lines": L,
            "gives_lines": {"form_1040.adoption_benefits": L.get("31", 0), "form_1040.refundable_adoption_credit": L.get("13", 0),
                            "schedule_3.adoption_credit": L.get("18", 0)},
            "carryforward_to_2026": carry, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
