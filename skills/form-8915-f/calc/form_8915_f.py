"""Form 8915-F (Rev. December 2025): qualified disaster retirement plan distributions and repayments, for 2021 and later
disasters (one form per person per disaster year in item B). Gives the amounts added to Form 1040 lines 5b (line 15) and 4b
(line 26); the gross distributions stay on lines 4a/5a. No 10% additional tax on line 6. Part IV (home purchase
distributions) refers out. Standard library only."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def prior_spread(disaster_year, tax_year, by_year):
    """Worksheet 2 (or 4) lines 1 and 2: last year's and the year before's line 11 (or 22), counted only for forms filed for
    the disaster year through two years after it (Supplemental Information tables). by_year {year: amount, 0 if the box was checked}."""
    pick = lambda y: dollars((by_year or {}).get(str(y), (by_year or {}).get(y))) if disaster_year <= y <= disaster_year + 2 else 0
    return pick(tax_year - 1), pick(tax_year - 2)


def repayment(r):
    """Worksheets 3 and 5: excess repayments carried from last year (last year's line 14 less line 13, less any carried back)
    plus repayments made for this year's form by the filing due date."""
    r = r or {}
    w3a = max(0, dollars(r.get("last_year_repayment_line")) - dollars(r.get("last_year_income_line")))
    return max(0, w3a - dollars(r.get("carried_back"))) + dollars(r.get("this_year"))


def allocate(cols, total):
    """Line 5b(3): spread column (b) over lines 2-4 by a reasonable method (here, in proportion to column (a))."""
    s = sum(cols)
    if s <= total:
        return list(cols)
    out = [dollars(D(x) * D(total) / D(s)) for x in cols]
    out[max(range(len(cols)), key=lambda i: cols[i])] += total - sum(out)
    return out


def run(facts, tax_year):
    """facts: person, disaster_year (item B), disasters [{fema, reported_on_prior_form (bool)}], prior_distributions (line 1b: earlier
    qualified disaster distributions for these disasters), confirmed_qualified (bool: main home in the disaster area, economic loss,
    distributions inside the qualified disaster distribution period), distributions {plan, traditional_ira, roth_ira} (lines 2-4
    column (a), 1099-R box 1), not_qualified (line 5a), plan_cost (line 9), ira_basis_on_form_8606 (bool), elect_all_this_year
    (lines 11 and 22), prior_line_11 / prior_line_22 {year: amount}, repayments {plan: {...}, ira: {...}} (Worksheets 3 and 5),
    home_purchase_distributions (Part IV, refers out)."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    B = int(facts.get("disaster_year") or tax_year)
    lim = c["per_disaster_limit"]["value"] if B >= 2021 else c["per_disaster_limit"]["pre_2021_value"]
    if B < 2021:
        oos.append({"item": "8915f_2020_disasters", "why": "2020 disasters (Form 8915-E carryovers and the coronavirus) aren't built."})
    if facts.get("home_purchase_distributions"):
        oos.append({"item": "8915f_part_iv", "why": "Part IV (qualified distributions for buying or building a main home in the disaster area) isn't built."})
    dz = facts.get("distributions") or {}
    a = [dollars(dz.get("plan")), dollars(dz.get("traditional_ira")), dollars(dz.get("roth_ira"))]
    L = {}
    if sum(a):
        if not facts.get("confirmed_qualified"):
            gaps.append({"gap_id": f"{facts.get('person', 'taxpayer')}_8915f_qualified", "question": "Was your main home in the disaster area during the incident period, did you have an economic loss from the disaster, and was each distribution made in the qualified disaster distribution period (from the start of the incident to 180 days after the later of the start or the declaration)?"})
        ds = facts.get("disasters") or [{}]
        old = sum(1 for d in ds if d.get("reported_on_prior_form"))
        new = len(ds) - old
        if old:
            L["1a"] = lim * old
            L["1b"] = dollars(facts.get("prior_distributions"))
            L["1c"] = max(0, L["1a"] - L["1b"])
            L["1d"] = lim * new
            L["1e"] = L["1c"] + L["1d"]
        else:
            L["1e"] = lim * len(ds)
        L["2a"], L["3a"], L["4a"] = a
        L["5a"] = dollars(facts.get("not_qualified"))
        L["5b_a"] = sum(a) - L["5a"]
        L["5b_b"] = min(L["5b_a"], L["1e"])
        L["2b"], L["3b"], L["4b"] = allocate(_less(a, L["5a"]), L["5b_b"])
        L["6"] = L["5b_b"]
        L["7"] = sum(a) - L["6"]
    else:
        L.update({"2b": 0, "3b": 0, "4b": 0, "6": 0, "7": 0})
    elect = bool(facts.get("elect_all_this_year"))
    spread = D(c["spread_years"]["value"])
    if L["2b"]:
        L["8"] = L["2b"]
        L["9"] = min(L["8"], dollars(facts.get("plan_cost")))
        L["10"] = L["8"] - L["9"]
        L["11"] = L["10"] if elect else dollars(D(L["10"]) / spread)
    w1, w2 = prior_spread(B, tax_year, facts.get("prior_line_11"))
    L["12"] = w1 + w2
    L["13"] = L.get("11", 0) + L["12"]
    L["14"] = repayment((facts.get("repayments") or {}).get("plan"))
    L["15"] = max(0, L["13"] - L["14"])
    if L["3b"] or L["4b"]:
        if facts.get("ira_basis_on_form_8606") or L["4b"]:
            oos.append({"item": "8915f_lines_18_19", "why": "IRA disaster distributions reported on Form 8606 (basis in a traditional IRA, or a Roth IRA) take lines 18-19 from Form 8606 lines 15b/25b; that link isn't built."})
        L["20"] = L["3b"]
        L["21"] = L["20"]
        L["22"] = L["21"] if elect else dollars(D(L["21"]) / spread)
    w1, w2 = prior_spread(B, tax_year, facts.get("prior_line_22"))
    L["23"] = w1 + w2
    L["24"] = L.get("22", 0) + L["23"]
    L["25"] = repayment((facts.get("repayments") or {}).get("ira"))
    L["26"] = max(0, L["24"] - L["25"])
    carry = {"plan": max(0, L["14"] - L["13"]), "ira": max(0, L["25"] - L["24"])}
    if not elect and (L.get("11") or L.get("22")):
        notes.append(f"The rest of this year's taxable amount is spread over {tax_year + 1} and {tax_year + 2}: keep this form for Worksheets 2 and 4 next year.")
    if L["7"]:
        notes.append(f"Line 7 (${L['7']:,}) isn't a qualified disaster distribution: report it as an ordinary IRA/pension distribution (it may owe the 10% additional tax).")
    return {"skill": "form-8915-f", "tax_year": tax_year, "rules_status": c["status"], "person": facts.get("person", "taxpayer"),
            "required": bool(sum(a) or L["13"] or L["24"] or L["14"] or L["25"]), "lines": L, "notes": notes,
            "excess_repayment_carryforward": carry,
            "gives_lines": {"form_1040.pensions_taxable_8915f": L["15"], "form_1040.ira_taxable_8915f": L["26"],
                            "form_1040.pensions_gross_qualified": L["2b"], "form_1040.ira_gross_qualified": L["3b"] + L["4b"],
                            "nonqualified_part": {"plan": L.get("2a", 0) - L["2b"], "traditional_ira": L.get("3a", 0) - L["3b"], "roth_ira": L.get("4a", 0) - L["4b"]},
                            "form_5329.exempt_qualified_disaster": L["6"]},
            "out_of_scope": oos, "open_items": gaps, "ready": not (oos or gaps)}


def _less(cols, amount):
    """Take line 5a (non-qualified amounts) out of the columns, largest first."""
    cols, left = list(cols), amount
    for i in sorted(range(len(cols)), key=lambda i: -cols[i]):
        t = min(cols[i], left); cols[i] -= t; left -= t
    return cols
