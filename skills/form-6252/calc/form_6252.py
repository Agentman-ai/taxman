"""Form 6252 (2025): installment sale income, one form per sale. Parts I-III for the year of sale and later years.
Gives the gain to Schedule D (capital assets, short or long term), Form 4797 line 4 (section 1231 property held more than
1 year) or line 10 (held 1 year or less), and the year-of-sale depreciation recapture (line 12) to Form 4797 line 13.
Standard library only.

Not built (refers out): contingent payment sales (line 4 "No"), section 1250 property with depreciation (unrecaptured
section 1250 gain on installment payments), sales of depreciable property to a related person (section 453(g)), interest on
deferred tax (section 453A), the pledge rule, dispositions of installment obligations, repossessions, like-kind exchanges,
reduced selling prices (Pub. 537 Worksheet B), sections 1252/1254/1255 recapture (line 25)."""
from datetime import date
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


def held_more_than_one_year(acquired, sold):
    a, s = date.fromisoformat(acquired), date.fromisoformat(sold)
    try:
        anniv = a.replace(year=a.year + 1)
    except ValueError:
        anniv = a.replace(year=a.year + 1, day=28)
    return s > anniv


def run(facts, tax_year):
    """facts: description, code (line 1: 1 timeshare/residential lot, 2 personal-use property, 3 farm property, 4 other),
    date_acquired, date_sold, related_party (bool), price_determinable (line 4, default True),
    kind: "capital" | "1231" (business or rental property) | "ordinary" (noncapital asset), section ("1245" | "1250" | None),
    selling_price (line 5, without interest), liabilities_assumed (line 6), cost_basis (8), depreciation (9), selling_expenses (11),
    recapture (line 12; for section 1245 property in the year of sale it defaults to the smaller of the depreciation and the gain),
    excluded_gain (line 15, main home: figured under Pub. 523), payments_this_year (line 21, without interest),
    payments_prior_years (line 23), gross_profit_percentage (later years: the year-of-sale line 19), pledged, aggregate_over_5_million,
    related_second_disposition {amount_realized (line 30), exception (29a-29e)}, contract_price_first_year (line 31, later years)."""
    c = load_rules(tax_year)
    name = facts.get("description", "installment sale")
    base = {"skill": "form-6252", "tax_year": tax_year, "rules_status": c["status"], "description": name}
    oos, gaps = [], []
    sold = facts["date_sold"]
    year_of_sale = int(sold[:4]) == tax_year
    kind, sec = facts.get("kind", "capital"), facts.get("section")
    if facts.get("price_determinable") is False:
        oos.append({"item": "6252_contingent_payment_sale", "why": "A contingent payment sale (line 4 'No') isn't built."})
    if sec == "1250" and dollars(facts.get("depreciation")) and kind == "1231":
        oos.append({"item": "6252_unrecaptured_1250", "why": "Unrecaptured section 1250 gain on installment payments (depreciated real property) isn't built."})
    if facts.get("related_party") and dollars(facts.get("depreciation")):
        oos.append({"item": "6252_related_depreciable", "why": "A sale of depreciable property to a related person generally can't use the installment method (section 453(g)); not built."})
    if facts.get("pledged"):
        oos.append({"item": "6252_pledge_rule", "why": "The pledge rule (section 453A(d)) isn't built."})
    ic = c["interest_on_deferred_tax"]
    if facts.get("aggregate_over_5_million") and dollars(facts.get("selling_price")) > ic["sales_price_over"]:
        oos.append({"item": "6252_interest_on_deferred_tax", "why": "Interest on deferred tax (section 453A) isn't built."})
    L = {"1": facts.get("code", 4), "2a": facts.get("date_acquired"), "2b": sold, "3": bool(facts.get("related_party")),
         "4": facts.get("price_determinable", True)}
    L["5"] = dollars(facts.get("selling_price"))
    L["6"] = dollars(facts.get("liabilities_assumed"))
    L["7"] = L["5"] - L["6"]
    L["8"] = dollars(facts.get("cost_basis"))
    L["9"] = dollars(facts.get("depreciation"))
    L["10"] = L["8"] - L["9"]
    L["11"] = dollars(facts.get("selling_expenses"))
    if facts.get("recapture") is not None:
        L["12"] = dollars(facts["recapture"])
    elif sec == "1245" and year_of_sale:
        L["12"] = max(0, min(L["9"], L["5"] - L["10"] - L["11"]))     # Form 4797 Part III line 25b: smaller of depreciation and gain
    else:
        L["12"] = 0
    L["13"] = L["10"] + L["11"] + L["12"]
    L["14"] = L["5"] - L["13"]
    none = {**base, "required": False, "lines": L, "gives_lines": {}, "out_of_scope": oos, "open_items": gaps, "ready": not oos}
    if L["14"] <= 0:
        return {**none, "note": "No gain (line 14 zero or less): don't file Form 6252; report the whole sale on Form 4797, Form 8949 or Schedule D."}
    L["15"] = dollars(facts.get("excluded_gain"))
    L["16"] = L["14"] - L["15"]
    L["17"] = max(0, L["6"] - L["13"])
    L["18"] = L["7"] + L["17"]
    places = Decimal(1).scaleb(-c["gross_profit_percentage_places"]["value"])
    if facts.get("gross_profit_percentage") is not None and not year_of_sale:
        gp = D(facts["gross_profit_percentage"]).quantize(places, rounding=ROUND_HALF_UP)
    else:
        gp = (D(L["16"]) / L["18"]).quantize(places, rounding=ROUND_HALF_UP) if L["18"] else D(0)
    L["19"] = str(gp)
    L["20"] = L["17"] if year_of_sale else 0
    L["21"] = dollars(facts.get("payments_this_year"))
    L["22"] = L["20"] + L["21"]
    L["23"] = dollars(facts.get("payments_prior_years"))
    L["24"] = max(0, dollars(D(L["22"]) * gp))
    L["25"] = 0
    L["26"] = L["24"] - L["25"]
    total = L["26"]
    rp = facts.get("related_second_disposition")
    within = int(sold[:4]) + c["related_party_years"]["value"] >= tax_year
    if facts.get("related_party") and within and rp:
        L["28"] = True
        if rp.get("exception"):
            L["29"] = rp["exception"]
        else:
            L["30"] = dollars(rp.get("amount_realized"))
            L["31"] = dollars(facts.get("contract_price_first_year")) if facts.get("contract_price_first_year") is not None else L["18"]
            L["32"] = min(L["30"], L["31"])
            L["33"] = L["22"] + L["23"]
            L["34"] = max(0, L["32"] - L["33"])
            L["35"] = dollars(D(L["34"]) * gp)
            L["36"] = 0
            L["37"] = L["35"] - L["36"]
            total += L["37"]
    long = held_more_than_one_year(facts["date_acquired"], sold) if facts.get("date_acquired") else None
    gives = {"schedule_d.short_term_form_6252": 0, "schedule_d.long_term_form_6252": 0, "form_4797.line_4": 0,
             "form_4797.line_10": 0, "form_4797.line_13_recapture": L["12"] if year_of_sale else 0}
    if kind == "capital":
        if long is None:
            gaps.append({"gap_id": f"6252_{name}_acquired", "question": f"{name}: when did you acquire the property? It decides short- or long-term gain."})
        else:
            gives["schedule_d.long_term_form_6252" if long else "schedule_d.short_term_form_6252"] = total
    elif kind == "1231" and long:
        gives["form_4797.line_4"] = total
    else:
        gives["form_4797.line_10"] = total
    return {**base, "required": True, "lines": L, "gross_profit_percentage": str(gp), "installment_income": total,
            "gives_lines": gives, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
