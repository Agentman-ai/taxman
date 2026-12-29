"""Who is a dependent, and for which benefits: qualifying child, qualifying relative,
child tax credit, credit for other dependents, earned income credit child, child care
qualifying person, and head of household qualifying person. Rules per year in rules/{year}/."""
from datetime import date
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def age_at(dob, on):
    d, o = date.fromisoformat(dob), date.fromisoformat(on)
    return o.year - d.year - ((o.month, o.day) < (d.month, d.day))

def lived_over_half(p):
    return bool(p.get("born_or_died_in_year")) or (p.get("months_lived_with_you") or 0) > 6 or bool(p.get("temporary_absence_only"))

SAME = {"grandson": "grandchild", "granddaughter": "grandchild", "great_grandchild": "descendant_of_above", "stepson": "stepchild", "stepdaughter": "stepchild",
        "step_son": "stepchild", "step_daughter": "stepchild", "step_child": "stepchild", "step_brother": "stepbrother", "step_sister": "stepsister",
        "foster_son": "foster_child", "foster_daughter": "foster_child", "adopted_son": "adopted_child", "adopted_daughter": "adopted_child",
        "child": "son", "grandmother": "grandparent", "grandfather": "grandparent", "parent": "mother"}


def relation(s):
    """The rules' word for a relationship however it was typed: "Foster child", "grandson" and "step-daughter" all count."""
    k = "_".join(str(s or "other").strip().lower().replace("-", " ").split())
    return SAME.get(k, k)


def one(p, hh, c, i):
    """p: name, relationship, date_of_birth, months_lived_with_you, born_or_died_in_year, lived_in_us_over_half_year,
    full_time_student, permanently_disabled, provided_over_half_own_support, you_provided_over_half_support,
    gross_income, files_joint_return, joint_return_only_for_refund, id_type ("ssn_valid_for_work"|"ssn_not_valid_for_work"|"itin"|"atin"|"none"),
    citizenship (us_citizen|us_national|us_resident_alien|canada_resident|mexico_resident|other),
    claimable_by_another_taxpayer (bool), released_to_you_8332 (bool: you are the noncustodial parent with Form 8332)."""
    name = p.get("name", f"dependent {i + 1}")
    gaps, oos = [], []
    ye = c["year_end"]
    age = age_at(p["date_of_birth"], ye)
    rel = relation(p.get("relationship"))
    younger = all(age < age_at(d, ye) for d in hh.get("filer_dobs", []) if d) or p.get("permanently_disabled")
    qc_age = p.get("permanently_disabled") or (younger and (age < c["qc_age_limit"]["value"] or (p.get("full_time_student") and age < c["qc_age_limit"]["student"])))
    joint_ok = not p.get("files_joint_return") or p.get("joint_return_only_for_refund")
    citizen_ok = p.get("citizenship", "us_citizen") in c["residency_countries_ok"]["value"]
    noncustodial = bool(p.get("released_to_you_8332"))
    qc = (rel in c["qc_relationships"]["value"] and qc_age and (lived_over_half(p) or noncustodial)
          and not p.get("provided_over_half_own_support") and joint_ok)
    if p.get("claimable_by_another_taxpayer") and qc:
        oos.append({"item": f"{name}_tiebreaker", "why": f"{name} may be the qualifying child of more than one person. The tiebreaker rules are not built yet."})
    qr = False
    if not qc:
        member_all_year = (p.get("months_lived_with_you") or 0) >= 12 or p.get("born_or_died_in_year")
        related = rel in c["qr_relatives_not_living_with"]["value"]
        if p.get("gross_income") is None and (related or member_all_year):
            gaps.append({"gap_id": f"{name}_income", "question": f"What was {name}'s gross income in {c['tax_year']} (not counting tax-free Social Security)?", "why": f"A relative who isn't a qualifying child can be a dependent only with gross income under ${c['qr_gross_income_limit']['value']:,}."})
        if p.get("you_provided_over_half_support") is None and (related or member_all_year):
            gaps.append({"gap_id": f"{name}_support", "question": f"Did you provide more than half of {name}'s total support in {c['tax_year']}?"})
        qr = ((related or member_all_year) and (p.get("gross_income") or 0) < c["qr_gross_income_limit"]["value"]
              and bool(p.get("you_provided_over_half_support")) and not p.get("claimable_by_another_taxpayer") and joint_ok)
    dep = (qc or qr) and citizen_ok
    has_id = p.get("id_type", "ssn_valid_for_work") in ("ssn_valid_for_work", "ssn_not_valid_for_work", "itin", "atin")
    valid_ssn = p.get("id_type", "ssn_valid_for_work") == "ssn_valid_for_work"
    ctc = dep and qc and age < c["ctc_age_limit"]["value"] and valid_ssn and hh.get("filer_has_valid_ssn", True)
    odc = dep and not ctc and has_id and p.get("citizenship", "us_citizen") in ("us_citizen", "us_national", "us_resident_alien") and hh.get("filer_has_ssn_or_itin", True)
    eic_qc = (rel in c["qc_relationships"]["value"] and qc_age and lived_over_half(p) and p.get("lived_in_us_over_half_year", True)
              and joint_ok and not noncustodial)
    care = bool(dep and not noncustodial and lived_over_half(p) and (
        (qc and age < c["care_age_limit"]["value"]) or p.get("permanently_disabled")))
    hoh = bool((qc and not noncustodial and lived_over_half(p)) or (qr and rel in ("father", "mother")) or (qr and lived_over_half(p) and rel != "other"))
    ctc, odc, eic_qc, dep = bool(ctc), bool(odc), bool(eic_qc), bool(dep)
    return {"name": name, "age_at_year_end": age, "dependent": dep, "type": "qualifying_child" if qc else ("qualifying_relative" if qr else None),
            "child_tax_credit": ctc, "credit_for_other_dependents": odc, "eic_qualifying_child": eic_qc, "eic_child_has_valid_ssn": valid_ssn,
            "child_care_qualifying_person": care, "hoh_qualifying_person": hoh}, gaps, oos

def run(facts, tax_year):
    """facts: filing_status, taxpayer_date_of_birth, spouse_date_of_birth, taxpayer_has_valid_ssn, spouse_has_valid_ssn,
    dependents: [see one()]."""
    c = load_rules(tax_year)
    mfj = facts.get("filing_status") == "mfj"
    t_ssn, s_ssn = facts.get("taxpayer_has_valid_ssn", True), facts.get("spouse_has_valid_ssn", True)
    hh = {"filer_dobs": [facts.get("taxpayer_date_of_birth")] + ([facts.get("spouse_date_of_birth")] if mfj else []),
          "filer_has_valid_ssn": t_ssn or (mfj and s_ssn), "filer_has_ssn_or_itin": True}
    rows, gaps, oos = [], [], []
    for i, p in enumerate(facts.get("dependents", [])):
        r, g, o = one(p, hh, c, i); rows.append(r); gaps += g; oos += o
    return {"skill": "dependents", "tax_year": tax_year, "rules_status": c["status"], "people": rows,
            "gives_lines": {"schedule_8812.ctc_children": sum(r["child_tax_credit"] for r in rows),
                            "schedule_8812.other_dependents": sum(r["credit_for_other_dependents"] for r in rows),
                            "eic.qualifying_children_with_ssn": sum(r["eic_qualifying_child"] and r["eic_child_has_valid_ssn"] for r in rows),
                            "eic.qualifying_children_any": sum(r["eic_qualifying_child"] for r in rows),
                            "form_2441.qualifying_persons": sum(r["child_care_qualifying_person"] for r in rows),
                            "household.has_hoh_qualifying_person": any(r["hoh_qualifying_person"] for r in rows),
                            "form_1040.dependents": [r for r in rows if r["dependent"]]},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
