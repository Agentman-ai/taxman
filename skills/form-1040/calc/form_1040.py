"""Main return: adds up what the schedule skills hand over. Line layout per
year in rules/{year}/lines.json. Holds no limits or rates of its own.

Three stages, because later schedules need earlier totals:
  income()         -> adjusted gross income
  taxable_income() -> after the deduction choice
  totals()         -> total tax, payments, refund or amount owed
"""
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
WAGE_KEYS = ("wages_w2", "household_wages", "unreported_tips", "medicaid_waiver", "dependent_care_benefits",
             "adoption_benefits", "wages_8919", "other_earned_income")


def load_rules(tax_year):
    path = os.path.join(_HERE, "..", "rules", str(tax_year), "lines.json")
    if not os.path.exists(path):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(path) as f:
        d = json.load(f)
    d["lines"] = [dict(zip(d["row_format"], r)) for r in d["lines"]]
    return d


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _take(facts, keys):
    return {k: dollars(facts.get(k, 0)) for k in keys}


def income(facts):
    v = _take(facts, WAGE_KEYS + ("tax_exempt_interest", "taxable_interest", "qualified_dividends", "ordinary_dividends",
                                  "ira_distributions", "ira_taxable", "pensions", "pensions_taxable", "social_security",
                                  "social_security_taxable", "capital_gain", "schedule_1_additional_income", "schedule_1_adjustments"))
    v["wages_total"] = sum(v[k] for k in WAGE_KEYS)
    v["total_income"] = (v["wages_total"] + v["taxable_interest"] + v["ordinary_dividends"] + v["ira_taxable"] + v["pensions_taxable"]
                         + v["social_security_taxable"] + v["capital_gain"] + v["schedule_1_additional_income"])
    v["agi"] = v["total_income"] - v["schedule_1_adjustments"]
    return v


def choose_deduction(standard_deduction, itemized_total=None, must_itemize=False, elect_to_itemize=False):
    """Larger of the two, unless itemizing is required or chosen."""
    std, item = dollars(standard_deduction), None if itemized_total is None else dollars(itemized_total)
    if item is not None and (must_itemize or elect_to_itemize or item > std):
        return item, "itemized"
    return std, "standard"


def taxable_income(agi, deduction, business_income_deduction=0, additional_deductions_schedule_1a=0, charitable_nonitemizer=0):
    """Line 14 = 12e + 12f (2026 on) + 13a + 13b; line 15 = 11b - 14."""
    v = {"deduction": dollars(deduction), "business_income_deduction": dollars(business_income_deduction),
         "additional_deductions_schedule_1a": dollars(additional_deductions_schedule_1a)}
    if charitable_nonitemizer:
        v["charitable_nonitemizer"] = dollars(charitable_nonitemizer)
    v["deductions_total"] = v["deduction"] + v["business_income_deduction"] + v["additional_deductions_schedule_1a"] + v.get("charitable_nonitemizer", 0)
    v["taxable_income"] = max(0, dollars(agi) - v["deductions_total"])
    return v


def totals(facts):
    v = _take(facts, ("tax", "schedule_2_additional_tax", "child_credits", "schedule_3_credits", "other_taxes",
                      "withholding_w2", "withholding_1099", "withholding_other", "estimated_payments", "earned_income_credit",
                      "additional_child_credit", "american_opportunity_credit", "refundable_adoption_credit",
                      "schedule_3_payments", "applied_to_next_year", "estimated_tax_penalty"))
    v["tax_plus_additional"] = v["tax"] + v["schedule_2_additional_tax"]
    v["credits_total"] = v["child_credits"] + v["schedule_3_credits"]
    v["tax_after_credits"] = max(0, v["tax_plus_additional"] - v["credits_total"])
    v["total_tax"] = v["tax_after_credits"] + v["other_taxes"]
    v["withholding_total"] = v["withholding_w2"] + v["withholding_1099"] + v["withholding_other"]
    v["other_payments_total"] = (v["earned_income_credit"] + v["additional_child_credit"] + v["american_opportunity_credit"]
                                 + v["refundable_adoption_credit"] + v["schedule_3_payments"])
    # 2026 line 32b: Schedule 3-A federal public benefit not allowed (line 8); line 32c = 32a - 32b
    fpb = dollars(facts.get("schedule_3a_line_32b"))
    if fpb:
        v["schedule_3a_line_32b"] = fpb
        v["other_payments_after_3a"] = v["other_payments_total"] - fpb
    v["payments_total"] = v["withholding_total"] + v["estimated_payments"] + v["other_payments_total"] - fpb
    # 2026 Form 1040 line 24b: the first section 1062 installment (Form 1062 line 15); line 24c = 24a + 24b is what
    # payments are measured against. The whole deferred liability (Form 1062 line 14) is a Schedule 3 line 13e payment.
    owed_against = v["total_tax"]
    inst = dollars(facts.get("form_1062_installment"))
    if inst:
        v["form_1062_installment"] = inst
        v["total_tax_24c"] = owed_against = v["total_tax"] + inst
    v["overpaid"] = max(0, v["payments_total"] - owed_against)
    # Line 38 (2025 Instructions for Form 1040): add the penalty to the amount owed; with an overpayment, take it out of
    # lines 35a and 36 (35a + 36 + 38 = line 34), and if it's more than the overpayment, line 37 = line 38 - line 34.
    left = max(0, v["overpaid"] - v["estimated_tax_penalty"])
    v["applied_to_next_year"] = min(v["applied_to_next_year"], left)
    v["refund"] = left - v["applied_to_next_year"]
    v["amount_owed"] = max(0, owed_against - v["payments_total"]) + v["estimated_tax_penalty"] - (v["overpaid"] - left)
    return v


def to_lines(values, tax_year):
    """Map plain names to that year's official line numbers."""
    out = {}
    for d in load_rules(tax_year)["lines"]:
        k = next((k for k in d["key"].split("|") if k in values), None)   # "a|b": the first key present
        if k is not None:
            out[d["line"]] = values[k]
    return out
