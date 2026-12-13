"""Self-employed SEP and solo 401(k) contributions for yourself: Pub. 560 (2025) Deduction Worksheet for Self-Employed,
Rate Table and Rate Worksheet. Gives Schedule 1 line 16. Constants in rules/{year}/constants.json."""
from decimal import Decimal as D, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(D(str(x or 0)).quantize(D("1"), rounding=ROUND_HALF_UP))

def self_employed_rate(plan_rate, c):
    """Rate Table for a whole percentage, otherwise the Rate Worksheet (line 1 / (1 + line 1), 3 places)."""
    r = D(str(plan_rate))
    pct = r * 100
    if pct == pct.to_integral_value() and str(int(pct)) in c["rate_table"]["value"]:
        return D(c["rate_table"]["value"][str(int(pct))])
    return (r / (1 + r)).quantize(D(1).scaleb(-c["rate_worksheet_places"]["value"]), rounding=ROUND_HALF_UP)

def run(facts, tax_year):
    """facts: person, plan_type ("sep" or "solo_401k"; "simple_ira" and "defined_benefit" refer out),
    net_profit (Schedule C line 31 / Schedule F line 34 of the business with the plan, step 1),
    schedule_se_line_1b (subtracted on step 1), deductible_se_tax (Schedule 1 line 15 for this person, step 2),
    plan_contribution_rate (decimal, e.g. 0.25; employer nonelective rate), employer_contribution (actual nonelective amount for yourself),
    elective_deferrals (solo 401(k), including designated Roth), elective_deferrals_other_plans (e.g. W-2 box 12 D/E/AA/G etc., same limit),
    catch_up_contributions, designated_roth (included in deferrals and catch-up), age_at_year_end,
    other_se_income (True if the person has SE income from a business without the plan), optional_method_used."""
    c = load_rules(tax_year)
    oos, open_items = [], []
    pt = facts.get("plan_type", "sep")
    who = facts.get("person", "taxpayer")
    if pt not in ("sep", "solo_401k"):
        oos.append({"item": f"self_employed_plan_{pt}", "why": "SIMPLE IRA and defined benefit plan deductions for yourself are not built (Pub. 560 chapters 3-4)."})
    if facts.get("other_se_income"):
        oos.append({"item": "self_employed_plan_multiple_se_sources", "why": "The person has self-employment income from more than one business; Pub. 560's worksheet takes the whole Schedule 1 line 15, and how to split it by business isn't spelled out. Referred out."})
    if facts.get("optional_method_used"):
        oos.append({"item": "self_employed_plan_optional_method", "why": "Schedule SE optional method with a self-employed plan is not built."})
    rate_in = D(str(facts.get("plan_contribution_rate") or 0))
    if rate_in > D(c["max_plan_rate"]["value"]):
        open_items.append({"question": f"{who}: plan contribution rate {rate_in} is over 25%; the deduction is limited to the 25% rate (20% of net earnings).", "item": "plan_rate_over_25"})
        rate_in = D(c["max_plan_rate"]["value"])
    W = {}
    W["1"] = dollars(facts.get("net_profit")) - dollars(facts.get("schedule_se_line_1b"))
    W["2"] = dollars(facts.get("deductible_se_tax"))
    W["3"] = W["1"] - W["2"]
    rate = self_employed_rate(rate_in, c) if rate_in else D(0)
    W["4"] = str(rate)
    W["5"] = max(0, dollars(D(W["3"]) * rate))
    W["6"] = dollars(D(c["compensation_limit"]["value"]) * rate_in)
    W["7"] = min(W["5"], W["6"])
    W["8"] = c["contribution_dollar_limit"]["value"]
    deferrals = dollars(facts.get("elective_deferrals")) if pt == "solo_401k" else 0
    catch = dollars(facts.get("catch_up_contributions")) if pt == "solo_401k" else 0
    if deferrals:
        room = max(0, c["elective_deferral_limit"]["value"] - dollars(facts.get("elective_deferrals_other_plans")))
        W["9"] = min(deferrals, room)
        if deferrals > W["9"]:
            open_items.append({"question": f"{who}: elective deferrals of {deferrals} exceed the {c['elective_deferral_limit']['value']} limit across all plans; the excess ({deferrals - W['9']}) isn't deductible and must be distributed by April 15, {tax_year + 1} (Pub. 560).", "item": "excess_deferrals"})
        W["10"] = W["8"] - W["9"]
        W["11"] = W["3"] - W["9"]
        W["12"] = max(0, dollars(D(W["11"]) / 2))
        W["13"] = max(0, min(W["7"], W["10"], W["12"]))
        W["14"] = W["3"] - W["13"]
        W["15"] = max(0, min(W["9"], W["14"]))
        if catch:
            age = facts.get("age_at_year_end")
            lim = c["catch_up_limit_age_60_63"]["value"] if age in (60, 61, 62, 63) else c["catch_up_limit"]["value"]
            if age is None or age < 50:
                open_items.append({"question": f"{who}: catch-up contributions need age 50 or over at the end of {tax_year}; age not given or under 50.", "item": "catch_up_age"})
                catch = 0
            W["16"] = W["14"] - W["15"]
            W["17"] = min(catch, lim)
            W["18"] = max(0, min(W["16"], W["17"]))
        else:
            W["18"] = 0
        W["19"] = W["13"] + W["15"] + W["18"]
        W["20"] = dollars(facts.get("designated_roth"))
        W["21"] = max(0, W["19"] - W["20"])
    else:
        W["21"] = min(W["7"], W["8"])
    actual = dollars(facts.get("employer_contribution")) + (deferrals + catch - dollars(facts.get("designated_roth")) if pt == "solo_401k" else 0)
    line_16 = 0 if oos else max(0, min(actual, W["21"]))
    if actual > W["21"] and not oos:
        open_items.append({"question": f"{who}: contributions of {actual} are more than the {W['21']} maximum deductible; the {actual - W['21']} excess carries over to later years and may owe the 10% excise tax (Form 5330), which is not built.", "item": "nondeductible_contributions"})
    return {"skill": "self-employed-retirement", "tax_year": tax_year, "rules_status": c["status"], "person": who, "required": line_16 > 0,
            "worksheet": W, "lines": {"16": line_16},
            "gives_lines": {"schedule_1.line_16": line_16, "form_7206.retirement_contributions": line_16,
                            "form_8995.retirement_contributions": line_16, "ira_deduction.covered_by_workplace_plan": bool(actual)},
            "out_of_scope": oos, "open_items": open_items, "ready": not oos}
