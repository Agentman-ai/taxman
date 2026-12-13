"""Form 8863 (2025): American opportunity credit (40% refundable, to 1040 line 29) and
lifetime learning credit (nonrefundable, to Schedule 3 line 3)."""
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

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def adjusted_expenses(s, credit):
    """Adjusted Qualified Education Expenses Worksheet. Course materials count for the AOTC
    wherever bought; for the LLC only if they had to be paid to the institution."""
    paid = dollars(s.get("tuition_and_fees_paid"))
    mats = dollars(s.get("course_materials_paid"))
    if credit == "aotc" or s.get("course_materials_paid_to_institution_required"):
        paid += mats
    less = dollars(s.get("tax_free_assistance")) + dollars(s.get("tax_free_assistance_received_2026_before_filing")) + dollars(s.get("refunds"))
    return max(0, paid - less)

def aotc_eligible(s, c):
    """Part III lines 23-26 plus TIN, 1098-T and institution EIN. Returns (eligible, reason, gaps)."""
    gaps = []
    if s.get("aotc_claimed_prior_years", 0) > c["aotc"]["max_prior_years_claimed"]:
        return False, "AOTC already claimed for this student for 4 prior years (line 23).", gaps
    if not s.get("half_time_in_degree_program"):
        return False, f"Not enrolled at least half-time in a degree, certificate or credential program for an academic period beginning in {c['tax_year']} (line 24).", gaps
    if s.get("completed_first_4_years"):
        return False, f"Completed the first 4 years of postsecondary education before {c['tax_year']} (line 25).", gaps
    if s.get("felony_drug_conviction"):
        return False, f"Felony drug conviction before the end of {c['tax_year']} (line 26).", gaps
    if s.get("has_tin") is False:
        return False, "Student had no TIN by the return due date.", gaps
    if not (s.get("institution") or {}).get("ein"):
        gaps.append({"gap_id": "institution_ein", "question": f"What is the school's EIN for {s.get('name', 'this student')}? It's on Form 1098-T and is required for the American opportunity credit."})
    return True, None, gaps

def phase(magi, st, c):
    k = "mfj" if st == "mfj" else "other"
    room = c["phaseout"]["upper"][k] - magi
    if room <= 0:
        return Decimal("0"), room
    r = c["phaseout"]["range"][k]
    return (Decimal("1.000") if room >= r else (Decimal(room) / Decimal(r)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)), room

def _age_end_of_year(dob, year):
    """Age on December 31 of the tax year."""
    return year - date.fromisoformat(dob).year

def refundable_restricted(facts, tax_year, c):
    """Line 7 check box. Returns (restricted, gaps). Missing answers are asked, and the
    refundable part is withheld until they are answered (the safe side)."""
    st = facts["filing_status"]
    dob = facts.get("taxpayer_date_of_birth")
    if st == "mfj" or not dob:
        return False, ([] if dob or st == "mfj" else [{"gap_id": "taxpayer_dob", "question": "What is your date of birth? Filers under 24 may not get the refundable part of the American opportunity credit."}])
    age = _age_end_of_year(dob, tax_year)
    if age >= c["refundable_restriction_age"]["under"]:
        return False, []
    gaps = []
    if dob[5:] == "01-01" and age == c["refundable_restriction_age"]["under"] - 1:
        gaps.append({"gap_id": "age_24_jan_1", "question": f"You were born on January 1. Confirm whether you count as under 24 at the end of {tax_year} (see the line 7 instructions)."})
    parent = facts.get("parent_alive_end_of_year")
    if parent is None:
        gaps.append({"gap_id": "parent_alive", "question": f"Was at least one of your parents alive at the end of {tax_year}?"})
        return True, gaps
    if not parent:
        return False, gaps
    if age < 18:
        return True, gaps
    half = facts.get("earned_income_less_than_half_of_support")
    if half is None:
        gaps.append({"gap_id": "earned_vs_support", "question": f"Was your {tax_year} earned income less than half of your own support (food, housing, clothing, medical, education)?"})
        return True, gaps
    if age == 18:
        return bool(half), gaps
    ft = facts.get("taxpayer_full_time_student")
    if ft is None:
        gaps.append({"gap_id": "taxpayer_full_time_student", "question": f"Were you a full-time student for at least 5 months of {tax_year}?"})
        return True, gaps
    return bool(ft and half), gaps

def run(facts, tax_year):
    """facts: filing_status, magi (Form 1040 line 11b plus Form 2555/4563/Puerto Rico exclusions),
    students: [{name, relationship (self|spouse|dependent), credit (aotc|llc, optional), tuition_and_fees_paid,
    course_materials_paid, course_materials_paid_to_institution_required, tax_free_assistance,
    tax_free_assistance_received_2026_before_filing, refunds, aotc_claimed_prior_years, half_time_in_degree_program,
    completed_first_4_years, felony_drug_conviction, has_tin, received_1098t, form_1098t_exception, institution {name, ein}}],
    tax_line_18, schedule_3_lines_1_2_6d_6l, taxpayer_has_valid_ssn, spouse_has_valid_ssn (2026 on; students[].has_valid_ssn), taxpayer_claimed_as_dependent, nonresident_alien, foreign_income_exclusion,
    taxpayer_date_of_birth, parent_alive_end_of_year, earned_income_less_than_half_of_support, taxpayer_full_time_student,
    aotc_prior_disallowance, form_8862_allowed, form_8862_blocked_students, education_savings_distributions."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    oos, gaps, why = [], [], None
    students = facts.get("students") or []
    if st == "mfs":
        why = "Married filing separately can't claim an education credit."
    elif facts.get("taxpayer_claimed_as_dependent"):
        why = "You can be claimed as a dependent on someone else's return, so only that person can claim the credit for your expenses."
    if facts.get("nonresident_alien"):
        oos.append({"item": "nonresident_alien", "why": f"Nonresident alien for part of {tax_year} (no education credit unless treated as a resident): refer out."})
    if facts.get("foreign_income_exclusion"):
        oos.append({"item": "magi_with_exclusions", "why": "MAGI with Form 2555 / 4563 or Puerto Rico exclusions (Pub. 970 worksheet) is not built."})
    if (c.get("valid_ssn_required") or {}).get("value"):
        tp, sp = facts.get("taxpayer_has_valid_ssn"), facts.get("spouse_has_valid_ssn")
        ok_filer = tp is not False or (st == "mfj" and sp is not False)
        if not ok_filer and not why:
            why = "From 2026 an education credit needs a valid social security number (valid for work, issued by the return's due date); on a joint return one spouse is enough."
        if tp is None and (st != "mfj" or sp is None):
            gaps.append({"gap_id": "education_valid_ssn", "note": "From 2026 the education credits need a valid SSN (valid for work, issued by the return's due date) for you or your spouse, and for each dependent student. Assumed yes."})
        no_ssn = [s.get("name") for s in students if s.get("relationship") == "dependent" and s.get("has_valid_ssn") is False]
        if no_ssn:
            students = [s for s in students if s.get("name") not in no_ssn]
            gaps.append({"gap_id": "education_student_ssn", "note": f"No education credit for {', '.join(map(str, no_ssn))}: from 2026 a dependent student needs a valid SSN."})
    blocked = set(facts.get("form_8862_blocked_students") or [])
    if facts.get("aotc_prior_disallowance"):
        ok = facts.get("form_8862_allowed")
        if ok is None:
            oos.append({"item": "form_8862_aotc", "why": "AOTC was denied or reduced in a prior year: run form-8862 first."})
        elif not ok:
            blocked |= {s.get("name") for s in students}
    if facts.get("education_savings_distributions"):
        oos.append({"item": "coordination_529_coverdell", "why": "Coordinating the credit with 529 / Coverdell distributions (Pub. 970) is not built."})
    parts = []
    for s in students:
        p = {"name": s.get("name"), "relationship": s.get("relationship")}
        if not s.get("received_1098t") and not s.get("form_1098t_exception"):
            gaps.append({"gap_id": "form_1098t", "question": f"Did {s.get('name', 'the student')} get a {tax_year} Form 1098-T from the school? If not, did you request it after January 31, {tax_year + 1}, or is the school not required to send one?"})
        ok, reason, g = aotc_eligible(s, c)
        if ok and s.get("name") in blocked:
            ok, reason, g = False, "Form 8862: AOTC can't be claimed for this student this year (ban, or line 19a/19b).", []
        want = s.get("credit") or ("aotc" if ok else "llc")
        if want == "aotc" and not ok:
            want = "llc"
        p["aotc_not_allowed_because"] = reason
        if want == "aotc":
            gaps += g
            e = min(adjusted_expenses(s, "aotc"), c["aotc"]["expense_cap_per_student"])
            l28 = max(0, e - c["aotc"]["full_rate_portion"])
            l29 = dollars(Decimal(l28) * Decimal(c["aotc"]["second_tier_rate"]))
            p.update({"27": e, "28": l28, "29": l29, "30": e if l28 == 0 else l29 + c["aotc"]["full_rate_portion"]})
        else:
            p["31"] = adjusted_expenses(s, "llc")
        parts.append(p)
    L = {"part_iii": parts}
    magi = dollars(facts.get("magi"))
    restricted, g = refundable_restricted(facts, tax_year, c) if any("30" in p for p in parts) else (False, [])
    gaps += g
    L["1"] = sum(p.get("30", 0) for p in parts)
    k = "mfj" if st == "mfj" else "other"
    L["2"] = c["phaseout"]["upper"][k]; L["3"] = magi; L["4"] = L["2"] - L["3"]; L["5"] = c["phaseout"]["range"][k]
    d, _ = phase(magi, st, c)
    L["6"] = str(d)
    L["7"] = dollars(Decimal(L["1"]) * d) if L["4"] > 0 else 0
    L["7_box_checked"] = restricted
    L["8"] = 0 if restricted else dollars(Decimal(L["7"]) * Decimal(c["aotc"]["refundable_rate"]))
    L["9"] = L["7"] - L["8"]
    L["10"] = sum(p.get("31", 0) for p in parts)
    L["11"] = min(L["10"], c["llc"]["expense_cap_per_return"])
    L["12"] = dollars(Decimal(L["11"]) * Decimal(c["llc"]["rate"]))
    L["13"] = L["2"]; L["14"] = magi; L["15"] = L["13"] - L["14"]; L["16"] = L["5"]
    L["17"] = str(d) if L["10"] else "0"
    L["18"] = dollars(Decimal(L["12"]) * d) if L["10"] and L["15"] > 0 else 0
    W = {"1": L["18"], "2": L["9"]}
    W["3"] = W["1"] + W["2"]; W["4"] = dollars(facts.get("tax_line_18")); W["5"] = dollars(facts.get("schedule_3_lines_1_2_6d_6l"))
    W["6"] = max(0, W["4"] - W["5"]); W["7"] = min(W["3"], W["6"])
    L["credit_limit_worksheet"] = W
    L["19"] = W["7"]
    refundable, nonref = L["8"], L["19"]
    if why:
        refundable, nonref = 0, 0
    return {"skill": "form-8863", "tax_year": tax_year, "rules_status": c["status"], "required": bool(students) and not why,
            "lines": L, "not_eligible_because": why,
            "gives_lines": {"form_1040.american_opportunity_credit": refundable, "schedule_3.education_credits": nonref},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not [x for x in gaps if "question" in x]}
