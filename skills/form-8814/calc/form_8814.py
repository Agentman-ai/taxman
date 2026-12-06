"""Form 8814 (2025): parents' election to report a child's interest and dividends on the parent's return. One form per child.
Gives the parent's Form 1040 lines 2b, 3a and 3b, Schedule D line 13 (or Form 1040 line 7a), Schedule 1 line 8z and the tax
added to Form 1040 line 16. Standard library only."""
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


def three(x):
    return D(x).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def age_at_end(dob, tax_year):
    """Age at the end of the year; someone born on January 1 is treated as a year older (2025 Instructions for Form 8814)."""
    b = date.fromisoformat(dob)
    age = tax_year - b.year
    return age + 1 if (b.month, b.day) == (1, 1) else age


def eligible(ch, tax_year, c):
    """The child's conditions in the 2025 Instructions for Form 8814. Returns (ok, reasons)."""
    why = []
    if ch.get("date_of_birth"):
        a = age_at_end(ch["date_of_birth"], tax_year)
        limit = c["age_limit"]["student_value"] if ch.get("full_time_student") else c["age_limit"]["value"]
        if a >= limit:
            why.append(f"the child was {a} at the end of {tax_year} (must be under {limit})")
    for k, msg in (("other_income", "the child had income other than interest and dividends"),
                   ("estimated_payments", "estimated tax was paid for the child"), ("withholding", "tax was withheld from the child's income"),
                   ("files_joint_return", "the child files a joint return")):
        if ch.get(k):
            why.append(msg)
    return not why, why


def run(facts, tax_year):
    """facts: child {name, date_of_birth, full_time_student, taxable_interest (line 1a), tax_exempt_interest (1b),
    ordinary_dividends (2a, including Alaska Permanent Fund dividends), qualified_dividends (2b), capital_gain_distributions (3),
    private_activity_bond_interest, special_rate_distributions (28%, unrecaptured 1250 or 1202 gain in box 2b-2d),
    other_income, estimated_payments, withholding, files_joint_return}, parent_qualifies (bool: the instructions' parent tests)."""
    c = load_rules(tax_year)
    ch = facts.get("child") or {}
    base = {"skill": "form-8814", "tax_year": tax_year, "rules_status": c["status"], "child": ch.get("name")}
    oos, gaps = [], []
    L = {"1a": dollars(ch.get("taxable_interest")), "1b": dollars(ch.get("tax_exempt_interest")),
         "2a": dollars(ch.get("ordinary_dividends")), "2b": dollars(ch.get("qualified_dividends")), "3": dollars(ch.get("capital_gain_distributions"))}
    L["4"] = L["1a"] + L["2a"] + L["3"]
    ok, why = eligible(ch, tax_year, c)
    if facts.get("parent_qualifies") is False:
        ok, why = False, why + ["the parent doesn't qualify to make the election"]
    if L["4"] >= c["gross_income_limit"]["value"]:
        ok, why = False, why + [f"line 4 is {L['4']}, at least $13,500"]
    if not ok:
        return {**base, "required": False, "allowed": False, "why_not": why, "lines": L,
                "note": "The child must file their own return (with Form 8615 if unearned income is over $2,700).",
                "gives_lines": {"form_1040.qualified_dividends": 0, "form_1040.ordinary_dividends": 0, "schedule_d.line_13": 0,
                                "schedule_1.line_8z": 0, "form_1040.line_16_form_8814": 0},
                "out_of_scope": [], "open_items": [], "ready": True}
    for k, why_ in (("private_activity_bond_interest", "The child's private activity bond interest goes into the parent's AMT (Form 6251); not wired."),
                    ("special_rate_distributions", "The child's capital gain distributions include 28%, unrecaptured section 1250 or section 1202 gain; those worksheets aren't wired.")):
        if ch.get(k):
            oos.append({"item": f"8814_{k}", "why": why_})
    if L["4"] > c["base_amount"]["value"]:
        L["5"] = c["base_amount"]["value"]
        L["6"] = L["4"] - L["5"]
        if not L["2b"] and not L["3"]:
            L["11"] = 0
        else:
            L["7"], L["8"] = three(D(L["2b"]) / L["4"]), three(D(L["3"]) / L["4"])
            L["9"], L["10"] = dollars(D(L["6"]) * L["7"]), dollars(D(L["6"]) * L["8"])
            L["11"] = L["9"] + L["10"]
        L["12"] = L["6"] - L["11"]
    L["13"] = c["not_taxed"]["value"]
    L["14"] = max(0, L["4"] - L["13"])
    L["15"] = c["rate"]["max_tax"] if L["14"] >= L["13"] else dollars(D(L["14"]) * D(c["rate"]["value"]))
    for k in ("7", "8"):
        if k in L:
            L[k] = str(L[k])
    return {**base, "required": True, "allowed": True, "lines": L, "notes": [
                "Check box 1 on Form 1040 line 16 and enter 'Form 8814' next to lines 3a and 3b and Schedule D line 13.",
                "Line 12 counts as net investment income for the parent's Form 8960 (except Alaska Permanent Fund dividends)."],
            "gives_lines": {"form_1040.qualified_dividends": L.get("9", 0), "form_1040.ordinary_dividends": L.get("9", 0),
                            "schedule_d.line_13": L.get("10", 0), "schedule_1.line_8z": L.get("12", 0),
                            "form_1040.line_16_form_8814": L["15"], "form_8960.line_12_net_investment_income": L.get("12", 0)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos}
