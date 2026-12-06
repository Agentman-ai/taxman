"""Earned income credit (Form 1040 line 27a, Schedule EIC). Uses the IRS EIC Table method:
the credit is figured at the midpoint of each $50 band. Rules per year in rules/{year}/."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    c = json.load(open(p))
    c["table"]["rows"] = [dict(zip(c["table"]["row_format"], r)) for r in c["table"]["rows"]]
    return c

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def table_credit(amount, kids, mfj, c):
    """EIC Table value for an amount (earned income or AGI): figured at the midpoint of its
    $50 band; the band reaching the earned income amount shows the maximum credit.
    Reproduces the printed 2025 EIC Table rows checked in tests."""
    if amount <= 0:
        return 0
    r = c["table"]["rows"][min(kids, 3)]
    end = r["phaseout_end_mfj" if mfj else "phaseout_end"]
    if amount >= end:
        return 0
    band = c["table_band"]["value"]
    mid = Decimal((int(amount) // band) * band) + Decimal(band) / 2
    if amount < band:
        mid = Decimal(band) / 2
    rin, rout = Decimal(c["rates"]["phase_in"][min(kids, 3)]), Decimal(c["rates"]["phase_out"][min(kids, 3)])
    low = (int(amount) // band) * band
    # the band that reaches the earned income amount shows the maximum credit (IRS EIC Table)
    credit = Decimal(r["max_credit"]) if low + band > r["earned_income_amount"] else min(rin * mid, Decimal(r["max_credit"]))
    start = r["phaseout_start_mfj" if mfj else "phaseout_start"]
    if mid > start:
        credit = min(credit, Decimal(r["max_credit"]) - rout * (mid - start))
    return max(0, dollars(credit))

def age_at_year_end(dob, year):
    d = date.fromisoformat(dob)
    return year - d.year - ((12, 31) < (d.month, d.day))

def run(facts, tax_year):
    """facts: filing_status, agi, earned_income, investment_income, qualifying_children_with_ssn, qualifying_children_any,
    taxpayer_dob, spouse_dob, taxpayer_has_valid_ssn, spouse_has_valid_ssn, mfs_lived_apart_last_6_months,
    claimable_as_qualifying_child_of_another, lived_in_us_over_half_year, prior_disallowance, form_8862_allowed / form_8862_reason (from form-8862), form_2555."""
    c = load_rules(tax_year)
    st = facts["filing_status"]; mfj = st == "mfj"
    out = lambda credit, why=None, oos=(): {"skill": "earned-income-credit", "tax_year": tax_year, "rules_status": c["status"],
        "eligible": credit > 0, "not_eligible_because": why, "gives_lines": {"form_1040.earned_income_credit": credit},
        "out_of_scope": list(oos), "open_items": [], "ready": not oos}
    if facts.get("prior_disallowance"):
        ok = facts.get("form_8862_allowed")
        if ok is None:
            return out(0, oos=[{"item": "form_8862", "why": "The credit was reduced or disallowed in an earlier year: run form-8862 first."}])
        if not ok:
            return out(0, facts.get("form_8862_reason") or "Form 8862 answers show you can't claim the credit this year.")
    if facts.get("form_2555"):
        return out(0, "Can't claim the credit when excluding foreign earned income.")
    if not facts.get("taxpayer_has_valid_ssn", True) or (mfj and not facts.get("spouse_has_valid_ssn", True)):
        return out(0, "A valid Social Security number is required for you (and your spouse if filing jointly).")
    if dollars(facts.get("investment_income")) > c["investment_income_limit"]["value"]:
        return out(0, f"Investment income is over ${c['investment_income_limit']['value']:,}.")
    if facts.get("claimable_as_qualifying_child_of_another"):
        return out(0, "You can be claimed as someone else's qualifying child.")
    kids = int(facts.get("qualifying_children_with_ssn", 0))
    if st == "mfs" and not (kids and facts.get("mfs_lived_apart_last_6_months")):
        return out(0, "Married filing separately qualifies only with a qualifying child and living apart from your spouse for the last 6 months of the year.")
    if kids == 0:
        ages = [age_at_year_end(d, tax_year) for d in (facts.get("taxpayer_dob"), facts.get("spouse_dob") if mfj else None) if d]
        if not any(c["childless_age"]["min"] <= a <= c["childless_age"]["max"] for a in ages):
            return out(0, "Without a qualifying child, you (or your spouse) must be 25 to 64 at the end of the year.")
        if not facts.get("lived_in_us_over_half_year", True):
            return out(0, "Without a qualifying child, your main home must be in the U.S. for more than half the year.")
    earned, agi = dollars(facts.get("earned_income")), dollars(facts.get("agi"))
    credit = table_credit(earned, kids, mfj, c)
    r = c["table"]["rows"][min(kids, 3)]
    if agi != earned and agi >= r["phaseout_start_mfj" if mfj else "phaseout_start"]:
        credit = min(credit, table_credit(agi, kids, mfj, c))
    res = out(credit, None if credit else "Income is too high (or zero) for the credit.")
    res["children_used"] = min(kids, 3)
    return res
