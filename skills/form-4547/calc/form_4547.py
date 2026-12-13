"""Form 4547 (Rev. 12-2025): election to open a Trump account for a child and to request the $1,000 pilot program
contribution. An election only: it changes no line of Form 1040. Decides, for each child, whether a Trump account can be
opened and whether the child qualifies for the pilot contribution, and lists what Part I-III need."""
import json, os
from datetime import date
_HERE = os.path.dirname(os.path.abspath(__file__))


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def run(facts, tax_year):
    """facts: children [{name, date_of_birth, us_citizen (bool), has_valid_ssn (bool), qualifying_child (bool),
    authorized (bool: you may open the account for the child), want_account (bool, default True), already_has_account}],
    responsible_party (Part I name, filled from the return when blank)."""
    c = load_rules(tax_year)
    years = c["pilot_birth_years"]["value"]
    rows, gaps = [], []
    for ch in facts.get("children") or []:
        name = ch.get("name") or "the child"
        dob = ch.get("date_of_birth")
        if not dob:
            gaps.append({"gap_id": f"4547_{name}_dob", "question": f"What is {name}'s date of birth?"})
            continue
        born = date.fromisoformat(dob)
        age_end = tax_year - born.year
        r = {"name": name, "date_of_birth": dob, "account_eligible": age_end < c["account_age_limit"]["value"]}
        why = []
        if born.year not in years:
            why.append(f"born in {born.year}, not {years[0]}-{years[-1]}")
        for k, txt in (("us_citizen", "a U.S. citizen"), ("has_valid_ssn", "a valid social security number"), ("qualifying_child", "your qualifying child")):
            if ch.get(k) is None and born.year in years:
                gaps.append({"gap_id": f"4547_{name}_{k}", "question": f"Is {name} {txt}? (Needed for the $1,000 pilot contribution.)"})
            elif ch.get(k) is False:
                why.append(f"not {txt}")
        r["pilot_contribution_eligible"] = not why and all(ch.get(k) for k in ("us_citizen", "has_valid_ssn", "qualifying_child"))
        r["pilot_not_eligible_because"] = "; ".join(why) or None
        r["part_iii_line_7"] = r["pilot_contribution_eligible"]
        if ch.get("authorized") is False:
            r["account_eligible"] = False
            r["note"] = "Only a parent, guardian or other authorized individual can make the election (Part II line 6)."
        rows.append(r)
    pilot = [r for r in rows if r["pilot_contribution_eligible"]]
    forms = (len([r for r in rows if r["account_eligible"]]) + c["children_per_form"]["value"] - 1) // c["children_per_form"]["value"]
    notes = []
    if pilot:
        notes.append(f"Trump account: {', '.join(r['name'] for r in pilot)} can get the ${c['pilot_contribution']['value']:,} pilot contribution. "
                     "File Form 4547 (with the return or on its own) and check Part III line 7. It doesn't change your tax. "
                     + c["account_activation"]["value"] + ".")
    return {"skill": "form-4547", "tax_year": tax_year, "rules_status": c["status"], "required": bool(pilot),
            "children": rows, "forms_needed": forms, "notes": notes, "gives_lines": {},
            "out_of_scope": [], "open_items": gaps, "ready": not [g for g in gaps if "question" in g]}
