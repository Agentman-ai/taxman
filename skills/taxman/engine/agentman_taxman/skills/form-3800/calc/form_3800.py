"""Form 3800 (2025): general business credit for individuals. Current-year credits from Form 8835 (Part III lines 1f and 4e),
Form 8911 Part I (line 1s) and Form 8936 Part II (line 1y), and non-passive carryforwards from earlier years (Part IV, columns (f)
and (b)), limited by Part II Sections A and C; line 38 goes to Schedule 3 line 6a. Credits are used carryforwards first (earliest
year first), then current-year credits; non-specified credits before specified credits. Passive activity credits come in
already limited by form-8582-cr (Part I lines 2-3, Part II lines 32-33). Unused credit: carried back 1 year (an amended 2024
return) and then forward 20 years. The empowerment zone credit (Form 8844), elective payment and transfer elections refer out.
Standard library only."""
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


def _use(items, amount):
    """Apply `amount` to items in order (each {line, year, amount}); returns per-item used amounts."""
    out = []
    for it in items:
        u = min(it["amount"], amount)
        amount -= u
        out.append({**it, "used": u, "left": it["amount"] - u})
    return out


def run(facts, tax_year):
    """facts: credits {Part III line: amount} (1f, 1s, 1y non-specified; 4e specified), carryforwards [{line, year, amount}]
    (non-passive Part IV column (f); 'line' as on Part III, e.g. '1f' or '4e'), regular_tax (Form 1040 line 16 + Schedule 2 line 1z),
    alternative_minimum_tax (Form 6251 line 11), foreign_tax_credit (Schedule 3 line 1), other_credits (line 10b),
    tentative_minimum_tax (Form 6251 line 9), carryback_room_2024 (credit the 2024 return can still absorb, if known),
    passive {line_2, line_3, line_32, line_33, allowed_items [{line, year, amount}]} from form-8582-cr,
    passive_credits (unlimited; refers out without form-8582-cr), empowerment_zone, other_credits_3800, elective_payment (refer out)."""
    c = load_rules(tax_year)
    oos, notes = [], []
    pas = facts.get("passive") or {}
    for k, why in (("passive_credits", "Passive activity credits need form-8582-cr first (Part I lines 2-3)."),
                   ("empowerment_zone", "The empowerment zone employment credit (Form 8844, Section B) isn't built."),
                   ("other_credits_3800", "Other general business credits (besides Forms 8835, 8911 and 8936) aren't built."),
                   ("elective_payment", "Elective payment and credit transfer elections aren't built.")):
        if facts.get(k):
            oos.append({"item": f"3800_{k}", "why": why})
    built, spec_lines = c["built_lines"]["value"], c["specified_lines"]["value"]
    cur = {k: dollars(v) for k, v in (facts.get("credits") or {}).items() if dollars(v)}
    for k in cur:
        if k not in built and k not in spec_lines:
            oos.append({"item": f"3800_line_{k}", "why": f"Form 3800 Part III line {k} isn't built."})
    cf = []
    for x in facts.get("carryforwards") or []:
        yr, amt = int(x["year"]), dollars(x["amount"])
        if yr < tax_year - c["carryforward_years"]["value"]:
            notes.append(f"A {yr} credit carryforward of ${amt:,} has expired (20-year limit); an unused qualified business credit may be deductible (section 196).")
            continue
        cf.append({"line": str(x["line"]), "year": yr, "amount": amt})
    cf.sort(key=lambda x: x["year"])
    cf_ns = [x for x in cf if x["line"] not in spec_lines]
    cf_sp = [x for x in cf if x["line"] in spec_lines]
    cur_ns = [{"line": k, "year": tax_year, "amount": v} for k, v in cur.items() if k in built]
    cur_sp = [{"line": k, "year": tax_year, "amount": v} for k, v in cur.items() if k in spec_lines]
    for x in pas.get("allowed_items") or []:   # passive credits allowed by Form 8582-CR are used like current credits
        it = {"line": str(x["line"]), "year": int(x.get("year") or tax_year), "amount": dollars(x["amount"]), "passive": True}
        if it["amount"]:
            (cur_sp if it["line"] in spec_lines or it["line"].startswith("4") else cur_ns).append(it)
    L = {f"III_{k}": v for k, v in cur.items()}
    L["III_2"] = sum(x["amount"] for x in cur_ns if not x.get("passive"))
    L["III_5"] = sum(x["amount"] for x in cur_sp if not x.get("passive"))
    L["III_6"] = L["III_2"] + L["III_5"]
    L["IV_6"] = sum(x["amount"] for x in cf_ns)
    L["IV_5"] = sum(x["amount"] for x in cf_sp)
    # Part I
    L["1"] = L["III_2"]
    L["2"] = dollars(pas.get("line_2"))
    L["3"] = dollars(pas.get("line_3"))
    L["4"] = L["IV_6"]
    L["6"] = L["1"] + L["3"] + L["4"]
    # Part II Section A
    L["7"] = dollars(facts.get("regular_tax"))
    L["8"] = dollars(facts.get("alternative_minimum_tax"))
    L["9"] = L["7"] + L["8"]
    L["10a"] = dollars(facts.get("foreign_tax_credit"))
    L["10b"] = dollars(facts.get("other_credits"))
    L["10c"] = L["10a"] + L["10b"]
    L["11"] = max(0, L["9"] - L["10c"])
    L["12"] = max(0, L["7"] - L["10c"])
    L["13"] = dollars(Decimal(max(0, L["12"] - c["net_regular_tax_floor"]["value"])) * Decimal(c["net_regular_tax_floor"]["rate"]))
    if L["11"] == 0:
        L["14"] = L["15"] = None
        L["16"] = 0
    else:
        L["14"] = dollars(facts.get("tentative_minimum_tax"))
        L["15"] = max(L["13"], L["14"])
        L["16"] = max(0, L["11"] - L["15"])
    L["17"] = min(L["6"], L["16"])
    # Section B (empowerment zone) not built
    L["26"] = 0
    # Section C: specified credits are allowed against tentative minimum tax
    L["27"] = max(0, L["11"] - L["13"])
    L["28"] = L["17"] + L["26"]
    L["29"] = max(0, L["27"] - L["28"])
    L["30"] = L["III_5"]
    L["32"] = dollars(pas.get("line_32"))
    L["33"] = dollars(pas.get("line_33"))
    L["34"] = L["IV_5"]
    L["36"] = L["30"] + L["33"] + L["34"]
    L["37"] = min(L["29"], L["36"])
    L["38"] = L["28"] + L["37"]
    cur_ns.sort(key=lambda x: x["year"]); cur_sp.sort(key=lambda x: x["year"])
    used = _use(cf_ns + cur_ns, L["17"]) + _use(cf_sp + cur_sp, L["37"])
    cf_used = [u for u in used if u["year"] < tax_year]
    L["IV_g"] = sum(u["used"] for u in cf_used)
    unused_current = sum(u["left"] for u in used if u["year"] == tax_year)
    carryforward = [{"line": u["line"], "year": u["year"], "amount": u["left"]} for u in used if u["left"] and u["year"] < tax_year]
    back = min(unused_current, dollars(facts.get("carryback_room_2024"))) if facts.get("carryback_room_2024") is not None else 0
    if unused_current:
        notes.append(f"${unused_current:,} of {tax_year} credit is unused. It is first carried back to {tax_year - 1} (amend with Form 1040-X; IRC 39) as far as the {tax_year - 1} tax limit allows; the rest carries forward up to 20 years.")
        if facts.get("carryback_room_2024") is None:
            notes.append(f"The {tax_year - 1} carryback room isn't known, so the whole unused {tax_year} credit is shown as carried forward to {tax_year + 1}.")
    left = unused_current - back
    for u in used:
        if u["year"] == tax_year and u["left"] and left:
            take = min(u["left"], left)
            carryforward.append({"line": u["line"], "year": tax_year, "amount": take})
            left -= take
    if L["6"] or L["36"]:
        notes.append("With a general business credit, attach Form 6251 even if no AMT is owed.")
    return {"skill": "form-3800", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["6"] or L["36"]), "lines": L,
            "credit_use": used, "unused_credit": unused_current + sum(x["amount"] for x in carryforward if x["year"] < tax_year),
            "carryback_to_2024": back, "carryforward_to_2026": carryforward, "notes": notes,
            "gives_lines": {"schedule_3.line_6a": L["38"], "form_6251.attach": bool(L["6"] or L["36"])},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
