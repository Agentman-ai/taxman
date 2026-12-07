"""Standard deduction for the household. Rules per year in rules/{year}/.

Filing status and dependents are taken as stated by the taxpayer in this
version; the qualifying tests are not built yet (see contract.json).
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def load_rules(tax_year):
    path = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(path):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(path) as f:
        return json.load(f)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _c(c, name, status=None):
    item = c[name]
    return item["by_filing_status"][status] if "by_filing_status" in item else item["value"]


def is_65_or_older(date_of_birth, c):
    """True when born before the cutoff printed on the return for the year."""
    return date.fromisoformat(date_of_birth) < date.fromisoformat(_c(c, "age_65_born_before"))


def count_boxes(taxpayer_65, taxpayer_blind, spouse_65=False, spouse_blind=False):
    return sum(bool(x) for x in (taxpayer_65, taxpayer_blind, spouse_65, spouse_blind))


def standard_deduction(status, boxes, c, claimed_as_dependent=False, earned_income=0,
                       spouse_itemizes_separately=False, dual_status=False):
    """Returns (amount, how). boxes = count of age 65+ and blind boxes. For
    single and head of household only the taxpayer's own boxes count."""
    if spouse_itemizes_separately:
        return 0, "Spouse itemizes on a separate return, so the standard deduction is zero"
    if dual_status:
        return 0, "Dual-status year, so the standard deduction is zero"
    basic = _c(c, "basic_standard_deduction", status)
    extra = boxes * _c(c, "additional_amount", status)
    if claimed_as_dependent:                                   # worksheet for dependents
        earned = dollars(earned_income)
        line2 = earned + _c(c, "dependent_earned_income_add_on") if earned > _c(c, "dependent_earned_income_test") else _c(c, "dependent_minimum")
        return min(line2, basic) + extra, "Limited because someone else can claim this person as a dependent"
    return basic + extra, "Basic amount plus extra for age 65 or blindness" if boxes else "Basic amount"


def run(facts, tax_year):
    c = load_rules(tax_year)
    status = facts["filing_status"]
    if status not in STATUSES:
        raise ValueError(f"filing_status must be one of {STATUSES}")
    oos = []
    t65 = is_65_or_older(facts["taxpayer_date_of_birth"], c) if facts.get("taxpayer_date_of_birth") else bool(facts.get("taxpayer_65_or_older"))
    s65 = is_65_or_older(facts["spouse_date_of_birth"], c) if facts.get("spouse_date_of_birth") else bool(facts.get("spouse_65_or_older"))
    spouse_counts = status in ("mfj", "qss") or (status == "mfs" and facts.get("mfs_spouse_no_income_not_filing_not_dependent"))
    if status == "qss":
        s65 = False
    boxes = count_boxes(t65, facts.get("taxpayer_blind"), spouse_counts and s65, spouse_counts and status != "qss" and facts.get("spouse_blind"))
    if facts.get("net_qualified_disaster_loss"):
        oos.append({"item": "net_qualified_disaster_loss", "why": "A disaster loss can increase the standard deduction. That calculation is not built yet."})
    amount, how = standard_deduction(status, boxes, c, bool(facts.get("claimed_as_dependent")), facts.get("earned_income", 0),
                                     bool(facts.get("spouse_itemizes_separately")), bool(facts.get("dual_status")))
    return {
        "skill": "filing-status-dependents", "tax_year": tax_year, "rules_status": c["status"],
        "values": {"filing_status": status, "boxes_checked": boxes, "standard_deduction": amount, "how": how,
                   "must_itemize": bool(facts.get("spouse_itemizes_separately") or facts.get("dual_status"))},
        "gives_lines": {"household.filing_status": status, "household.standard_deduction": amount,
                        "household.must_itemize": bool(facts.get("spouse_itemizes_separately") or facts.get("dual_status"))},
        "out_of_scope": oos, "open_items": [], "ready": not oos,
    }
