"""Form 8615 (2025): tax for certain children who have unearned income (the child's return). Lines 1-18 with the
Child's Unearned Income Worksheet and Line 5 Worksheets #1-#3, and the Qualified Dividends and Capital Gain Tax Worksheet
for lines 9, 15 and 17.

The tax itself comes from the caller: `tax(taxable_income, qualified_dividends, net_capital_gain, filing_status)` must return
the whole-dollar tax from the Tax Table / Tax Computation Worksheet, or the Qualified Dividends and Capital Gain Tax
Worksheet when there are qualified dividends or net capital gain (in the pipeline, tax-computation supplies it).

Not built (refers out): the Schedule D Tax Worksheet (28% rate or unrecaptured section 1250 gain), Schedule J, Form 2555,
the Alternate Worksheet for line 1 (net SE loss or NOL), parents with a different tax year."""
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
    b = date.fromisoformat(dob)
    age = tax_year - b.year
    return age + 1 if (b.month, b.day) == (1, 1) else age


def must_file(ch, tax_year, c):
    """Who Must File conditions 3-5 (conditions 1 and 2 are checked by the caller: unearned income over $2,700 and a return
    required). Returns (applies, reason)."""
    if ch.get("files_joint_return"):
        return False, "the child files a joint return"
    if ch.get("no_parent_alive"):
        return False, "neither parent was alive at the end of the year"
    a = age_at_end(ch["date_of_birth"], tax_year)
    if a < c["age"]["under"]:
        return True, f"under {c['age']['under']}"
    if ch.get("earned_income_over_half_support"):
        return False, "earned income was more than half of the child's support"
    if a == c["age"]["eighteen"]:
        return True, "18, and earned income wasn't more than half of support"
    if ch.get("full_time_student") and c["age"]["student_from"] <= a < c["age"]["student_under"]:
        return True, "a full-time student 19 to 23, and earned income wasn't more than half of support"
    return False, f"age {a}"


def line_5_worksheet(L, qd, ncg, ch, c):
    """Returns (qualified dividends on line 5, net capital gain on line 5, worksheet lines)."""
    W = {"1": dollars(qd), "2": max(0, dollars(ncg))}
    if not W["1"] and not W["2"]:
        return 0, 0, {}
    if L["3"] == L["5"] and L["2"] == c["threshold"]["value"]:                 # Worksheet #1
        W["#"] = 1
        W["3"] = L["1"]
        W["4"] = min(three(D(W["1"]) / W["3"]), D(1))
        W["5"] = min(three(D(W["2"]) / W["3"]), D(1))
        W["6"] = dollars(c["threshold"]["value"] * W["4"])
        W["7"] = dollars(c["threshold"]["value"] * W["5"])
        W["8"] = max(0, min(W["1"] - W["6"], L["5"]))
        W["9"] = max(0, min(W["2"] - W["7"], L["5"] - W["8"]))
        q, g = W["8"], W["9"]
    elif L["3"] == L["5"]:                                                      # Worksheet #2
        W["#"] = 2
        W["3"] = W["1"] + W["2"]
        W["4"] = three(D(W["1"]) / W["3"])
        W["5"] = dollars(ch.get("itemized_directly_connected_gains"))
        W["6"] = dollars(W["4"] * W["5"])
        W["7"] = W["5"] - W["6"]
        W["8"] = W["2"] - W["7"]
        W["9"] = W["1"] - W["6"]
        W["10"] = L["1"]
        W["11"] = min(three(D(W["1"]) / W["10"]), D(1))
        W["12"] = min(three(D(W["2"]) / W["10"]), D(1) - W["11"])
        W["13"] = dollars(c["itemizer_base"]["value"] * W["11"])
        W["14"] = dollars(c["itemizer_base"]["value"] * W["12"])
        W["15"] = max(0, min(W["9"] - W["13"], L["5"]))
        W["16"] = max(0, min(W["8"] - W["14"], L["5"] - W["15"]))
        q, g = W["15"], W["16"]
    else:                                                                       # Worksheet #3
        W["#"] = 3
        W["3"] = W["1"] + W["2"]
        W["4"] = three(D(W["1"]) / W["3"])
        W["5"] = dollars(ch.get("itemized_directly_connected_gains")) if ch.get("itemizes") else 0
        W["6"] = dollars(W["4"] * W["5"])
        W["7"] = W["5"] - W["6"]
        W["8"] = W["2"] - W["7"]
        W["9"] = W["1"] - W["6"]
        W["10"] = 0
        W["11"] = dollars(ch.get("itemized_not_directly_connected")) if ch.get("itemizes") else dollars(ch.get("standard_deduction"))
        W["12"] = W["10"] + W["11"]
        W["13"] = dollars(ch.get("agi"))
        W["14"] = min(three(D(W["3"]) / W["13"]), D(1)) if W["13"] else D(0)
        W["15"] = dollars(W["12"] * W["14"])
        W["16"] = dollars(W["15"] * W["4"])
        W["17"] = W["15"] - W["16"]
        W["18"] = max(0, min(W["9"] - W["16"], L["5"]))
        W["19"] = max(0, min(W["8"] - W["17"], L["5"] - W["18"]))
        q, g = W["18"], W["19"]
    return q, g, {k: (str(v) if isinstance(v, Decimal) else v) for k, v in W.items()}


def run(facts, tax_year, tax):
    """facts: child {date_of_birth, full_time_student, earned_income_over_half_support, files_joint_return, no_parent_alive,
      filing_status (usually single), agi (Form 1040 line 11b), total_income (line 9), earned_income (wages, tips, and SE
      earned income as the instructions define it), early_withdrawal_penalty (Schedule 1 line 18), taxable_income (line 15),
      qualified_dividends, net_capital_gain, itemizes, itemized_directly_connected (all directly connected itemized deductions),
      itemized_directly_connected_gains, itemized_not_directly_connected, standard_deduction, has_28_or_1250_gain, net_se_loss_or_nol,
      foreign_earned_income_exclusion, schedule_j},
    parent {filing_status, taxable_income (line 15), tax (line 16 less AMT and Form 4972/8814 tax), qualified_dividends, net_capital_gain,
      has_28_or_1250_gain, foreign_earned_income_exclusion, schedule_j},
    other_children_line_5 (total of the other children's line 5), other_children_qualified_dividends, other_children_net_capital_gain."""
    c = load_rules(tax_year)
    ch, pa = facts.get("child") or {}, facts.get("parent") or {}
    base = {"skill": "form-8615", "tax_year": tax_year, "rules_status": c["status"]}
    oos, gaps = [], []
    for who, d in (("child", ch), ("parent", pa)):
        for k, why in (("has_28_or_1250_gain", "28% rate or unrecaptured section 1250 gain needs the Schedule D Tax Worksheet for Form 8615; not built."),
                       ("foreign_earned_income_exclusion", "Form 2555 (Foreign Earned Income Tax Worksheet) with Form 8615 isn't built."),
                       ("schedule_j", "Schedule J (farm or fishing income averaging) with Form 8615 isn't built.")):
            if d.get(k):
                oos.append({"item": f"8615_{who}_{k}", "why": why})
    if ch.get("net_se_loss_or_nol"):
        oos.append({"item": "8615_alternate_worksheet", "why": "The Alternate Worksheet for line 1 (net SE loss, NOL or foreign exclusion) isn't built."})
    # Line 1: AGI with no earned income, otherwise the Child's Unearned Income Worksheet (line 9 less earned income and the penalty)
    earned = dollars(ch.get("earned_income"))
    L = {"1": (dollars(ch.get("total_income")) - earned - dollars(ch.get("early_withdrawal_penalty"))) if earned else dollars(ch.get("agi"))}
    thr = c["threshold"]["value"]
    applies, why = must_file(ch, tax_year, c) if ch.get("date_of_birth") else (None, "date of birth needed")
    if applies is None:
        gaps.append({"gap_id": "8615_dob", "question": f"What is the child's date of birth? Form 8615 depends on the child's age at the end of {tax_year}."})
    none = lambda reason: {**base, "required": False, "applies": False, "reason": reason, "lines": L,
                           "gives_lines": {"form_1040.tax": None}, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
    if L["1"] <= thr:
        return none(f"unearned income {L['1']} isn't more than ${thr}")
    if applies is False:
        return none(f"Form 8615 doesn't apply: {why}")
    L["2"] = max(thr, c["itemizer_base"]["value"] + dollars(ch.get("itemized_directly_connected"))) if ch.get("itemizes") else thr
    L["3"] = L["1"] - L["2"]
    L["4"] = max(0, dollars(ch.get("taxable_income")))
    L["5"] = min(L["3"], L["4"])
    cst = ch.get("filing_status", "single")
    if L["3"] <= 0 or L["5"] <= 0:
        return {**none("line 3 or line 5 is zero or less: figure the child's tax in the normal manner (attach Form 8615)"), "required": True}
    if applies is None:
        return {**base, "required": True, "applies": None, "lines": L, "gives_lines": {"form_1040.tax": None},
                "out_of_scope": oos, "open_items": gaps, "ready": False}
    q5, g5, W = line_5_worksheet(L, ch.get("qualified_dividends"), ch.get("net_capital_gain"), ch, c)
    pst = pa["filing_status"]
    L["6"] = max(0, dollars(pa.get("taxable_income")))
    L["7"] = dollars(facts.get("other_children_line_5"))
    L["8"] = L["5"] + L["6"] + L["7"]
    q8 = q5 + dollars(pa.get("qualified_dividends")) + dollars(facts.get("other_children_qualified_dividends"))
    g8 = g5 + max(0, dollars(pa.get("net_capital_gain"))) + dollars(facts.get("other_children_net_capital_gain"))
    L["9"] = tax(L["8"], q8, g8, pst)
    L["10"] = dollars(pa.get("tax"))
    L["11"] = L["9"] - L["10"]
    if L["7"]:
        L["12a"] = L["5"] + L["7"]
        L["12b"] = three(D(L["5"]) / L["12a"])
        L["13"] = dollars(D(L["11"]) * L["12b"])
        L["12b"] = str(L["12b"])
    else:
        L["13"] = L["11"]
    if L["4"] == L["5"]:
        L["14"], L["15"] = 0, 0
    else:
        L["14"] = L["4"] - L["5"]
        q14 = dollars(ch.get("qualified_dividends")) - q5
        g14 = max(0, dollars(ch.get("net_capital_gain"))) - g5
        L["15"] = tax(L["14"], q14, g14, cst)
    L["16"] = L["13"] + L["15"]
    L["17"] = tax(L["4"], dollars(ch.get("qualified_dividends")), max(0, dollars(ch.get("net_capital_gain"))), cst)
    L["18"] = max(L["16"], L["17"])
    return {**base, "required": True, "applies": True, "reason": why, "lines": L, "line_5_worksheet": W,
            "line_8_split": {"qualified_dividends": q8, "net_capital_gain": g8},
            "gives_lines": {"form_1040.tax": L["18"]}, "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
