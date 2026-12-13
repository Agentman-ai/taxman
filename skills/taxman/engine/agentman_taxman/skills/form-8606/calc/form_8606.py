"""Form 8606 (2025), one per person: Part I nondeductible traditional IRA contributions and the
pro-rata taxable part of distributions, Part II Roth conversions, Part III Roth IRA distributions.
Rules per year in rules/{year}/constants.json."""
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
    """facts (one person): person, nondeductible_contributions (line 1, from ira-deduction),
    contributions_made_2026 (part of line 1 made Jan 1-Apr 15 2026), basis_prior (line 2: total basis from the last Form 8606),
    traditional_value_dec31 (line 6: all traditional, SEP and SIMPLE IRAs at Dec 31 2025 plus outstanding rollovers),
    distributions (line 7: traditional/SEP/SIMPLE distributions, not rolled over, converted, QCD or returned),
    conversions (line 8: net amount converted to Roth IRAs), roth_distributions (line 19: Roth IRA distributions that
    are not qualified and not rolled over), first_home_expenses, prior_first_home (prior qualified first-home amounts),
    roth_basis_contributions (line 22), roth_basis_conversions (line 24), disaster_distributions (bool),
    worksheet_1_1 (Pub 590-B Worksheet 1-1 lines, from ira-deduction, when the IRA deduction depended on this year's distributions)."""
    c = load_rules(tax_year)
    who = facts.get("person", "taxpayer")
    oos, gaps = [], []
    g = lambda k: dollars(facts.get(k))
    L = {}
    l1, l2, l7, l8, l19 = g("nondeductible_contributions"), g("basis_prior"), g("distributions"), g("conversions"), g("roth_distributions")
    if facts.get("disaster_distributions"):
        oos.append({"item": f"{who}_8606_disaster", "why": "Qualified disaster distributions (Form 8915-F) are not built yet."})

    if l1 or l2 or l7:
        L["1"], L["2"] = l1, l2
        L["3"] = l1 + l2
        if not (l7 or l8):
            L["14"] = L["3"]
        else:
            if facts.get("basis_prior") is None and l7:
                gaps.append({"gap_id": f"{who}_basis", "question": "What is your total basis in traditional IRAs from your last Form 8606 (line 14)? Enter 0 if you never made nondeductible contributions."})
            if facts.get("traditional_value_dec31") is None:
                gaps.append({"gap_id": f"{who}_ira_value", "question": f"What was the total value of all your traditional, SEP and SIMPLE IRAs on December 31, {tax_year} (your year-end statements)?"})
            L["4"] = g("contributions_made_2026")
            L["5"] = L["3"] - L["4"]
            ws = {int(k): v for k, v in (facts.get("worksheet_1_1") or {}).items()}
            if ws and L["5"] >= ws[8] and l7 and l8:
                oos.append({"item": f"{who}_8606_worksheet_1_1_partial_conversion", "why": "Worksheet 1-1 with both a conversion and other distributions: how the nontaxable amount splits between lines 13 and 17 isn't stated in Pub 590-B; not built."})
            if ws and L["5"] >= ws[8]:
                # Pub 590-B Worksheet 1-1, Form 8606 instructions 5-8: skip lines 6-12
                L["13"] = ws[8]
                L["14"] = L["3"] - L["13"]
                L["15a"] = ws.get(11, ws[9]) if l8 else ws[9]
                L["15b"] = 0
                L["15c"] = L["15a"]
                L["worksheet_1_1"] = ws
                if l8:
                    L["16"], L["17"] = l8, ws[8]
                    L["18"] = ws[10]
            else:
                L["6"], L["7"], L["8"] = g("traditional_value_dec31"), l7, l8
                L["9"] = L["6"] + L["7"] + L["8"]
                r = Decimal(L["5"]) / Decimal(L["9"]) if L["9"] else Decimal(1)
                r = min(Decimal(1), r.quantize(Decimal(1).scaleb(-c["line_10_places"]["value"]), rounding=ROUND_HALF_UP))
                L["10"] = f"{r:.{c['line_10_places']['value']}f}"
                L["11"] = dollars(Decimal(L["8"]) * r)
                L["12"] = dollars(Decimal(L["7"]) * r)
                over = L["11"] + L["12"] - max(0, L["5"])   # rounding can't make more than the basis nontaxable
                if over > 0:
                    cut = min(over, L["12"]); L["12"] -= cut; L["11"] -= over - cut
                L["13"] = L["11"] + L["12"]
                L["14"] = L["3"] - L["13"]
                L["15a"] = L["7"] - L["12"]
                L["15b"] = 0
                L["15c"] = L["15a"] - L["15b"]
    if l8 and "16" not in L:
        L["16"] = l8
        L["17"] = L.get("11", 0)
        L["18"] = L["16"] - L["17"]
    if l19:
        if facts.get("roth_basis_contributions") is None:
            gaps.append({"gap_id": f"{who}_roth_basis", "question": f"What is the total of all your regular Roth IRA contributions (1998 through {tax_year}), less any you already took out in earlier years?"})
        L["19"] = l19
        lim = max(0, c["first_home_lifetime_limit"]["value"] - g("prior_first_home"))
        L["20"] = min(g("first_home_expenses"), lim, l19)
        L["21"] = L["19"] - L["20"]
        L["22"] = g("roth_basis_contributions")
        L["23"] = max(0, L["21"] - L["22"])
        if L["23"]:
            L["24"] = g("roth_basis_conversions") + L.get("16", 0)
            L["25a"] = max(0, L["23"] - L["24"])
            L["25b"] = 0
            L["25c"] = L["25a"] - L["25b"]
    taxable = L.get("15c", 0) + L.get("18", 0) + L.get("25c", 0)
    return {"skill": "form-8606", "tax_year": tax_year, "rules_status": c["status"], "person": who, "required": bool(l1 or l2 or l8 or l19), "lines": L,
            "basis_carryforward": L.get("14", L.get("3", l2)),
            "gives_lines": {"form_1040.ira_taxable_from_8606": taxable, "form_5329.roth_line_23": L.get("23", 0),
                            "form_5329.roth_line_25c": L.get("25c", 0), "form_5329.traditional_line_15c": L.get("15c", 0)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
