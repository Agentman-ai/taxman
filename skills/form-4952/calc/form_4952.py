"""Form 4952 (2025): investment interest expense deduction. Gives Schedule A line 9, the carryforward to 2026, and lines 4e
and 4g for the Schedule D Tax Worksheet when the line 4g election is made. Standard library only; whole dollars."""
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


def required(interest_paid, prior_carryover, interest_and_ordinary_dividends_nonqualified, other_investment_expenses=0):
    """Who must file: not required if investment income from interest and ordinary dividends (minus qualified dividends) is more
    than the investment interest expense, there are no other deductible investment expenses, and there's no 2024 carryover."""
    return not (dollars(interest_and_ordinary_dividends_nonqualified) > dollars(interest_paid)
                and not dollars(other_investment_expenses) and not dollars(prior_carryover))


def run(facts, tax_year):
    """facts: investment_interest_paid (line 1; interest on loans to buy investments; not home mortgage, passive or personal
    interest), prior_carryover (2024 Form 4952 line 7), investment_income (line 4a: taxable interest, ordinary dividends,
    annuities and royalties not from a trade or business; not net gains), qualified_dividends (line 4b),
    net_gain_investment_property (line 4d: gains less losses from selling investment property, including capital gain
    distributions), net_capital_gain_investment_property (net long-term gain less net short-term loss from those sales),
    election_4g ("none" | "needed" | amount: qualified dividends and net capital gain treated as investment income, which then
    lose the lower tax rates), investment_expenses (line 5, other than interest; miscellaneous itemized deductions aren't allowed),
    royalty_or_business_interest (interest that belongs on Schedule E or a business schedule instead)."""
    c = load_rules(tax_year)
    oos, gaps, notes = [], [], []
    for k, why in (("royalty_or_business_interest", "Investment interest allocable to royalties (Schedule E) or a nonpassive business isn't split out here."),
                   ("not_at_risk", "Interest on an activity you aren't at risk in also needs Form 6198; not built.")):
        if facts.get(k):
            oos.append({"item": f"form_4952_{k}", "why": why})
    L = {"1": dollars(facts.get("investment_interest_paid")), "2": dollars(facts.get("prior_carryover"))}
    L["3"] = L["1"] + L["2"]
    L["4a"] = dollars(facts.get("investment_income"))
    L["4b"] = min(L["4a"], dollars(facts.get("qualified_dividends")))
    L["4c"] = L["4a"] - L["4b"]
    L["4d"] = dollars(facts.get("net_gain_investment_property"))
    ncg = facts.get("net_capital_gain_investment_property")
    L["4e"] = max(0, min(L["4d"], dollars(L["4d"] if ncg is None else ncg)))
    L["4f"] = L["4d"] - L["4e"]
    L["5"] = dollars(facts.get("investment_expenses"))
    room = L["4b"] + L["4e"]
    el = facts.get("election_4g", "none")
    if el == "needed":     # elect only what's needed to deduct the whole line 3
        short = max(0, L["3"] - max(0, L["4c"] + L["4f"] - L["5"]))
        L["4g"] = min(room, short)
    elif el in (None, "none"):
        L["4g"] = 0
    else:
        L["4g"] = dollars(el)
        if L["4g"] > room:
            raise ValueError(f"line 4g can't be more than lines 4b + 4e ({room})")
    if L["4g"]:
        notes.append(f"Line 4g election of {L['4g']}: that much of the qualified dividends and net capital gain is taxed at ordinary rates "
                     "(the Schedule D Tax Worksheet uses lines 4g and 4e). Once made, the election can be revoked only with IRS consent.")
    elif room and L["3"] > max(0, L["4c"] + L["4f"] - L["5"]):
        notes.append(f"Up to {room} of qualified dividends and net capital gain could be elected on line 4g to deduct more interest now, "
                     "at the cost of losing the lower tax rates on that amount; the rest carries forward.")
    L["4h"] = L["4c"] + L["4f"] + L["4g"]
    L["6"] = max(0, L["4h"] - L["5"])
    L["7"] = max(0, L["3"] - L["6"])
    L["8"] = min(L["3"], L["6"])
    ok = not oos
    return {"skill": "form-4952", "tax_year": tax_year, "rules_status": c["status"],
            "required": required(L["1"], L["2"], L["4c"], L["5"]) if L["3"] else False,
            "lines": L, "notes": notes,
            "gives_lines": {"schedule_a.investment_interest": L["8"] if ok else 0, "carryforward_to_2026": L["7"],
                            "tax_computation.form_4952": {"4g": L["4g"], "4e": L["4e"]}},
            "out_of_scope": oos, "open_items": gaps, "ready": ok}
