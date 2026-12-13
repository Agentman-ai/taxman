"""Form 8889 (2025), one per person with an HSA: Part I contributions and deduction (Schedule 1 line 13),
Part II distributions (taxable part to Schedule 1 line 8f, 20% to Schedule 2 line 17c).
Rules per year in rules/{year}/constants.json."""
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

def prorate(amount, months):
    return dollars(Decimal(amount) * months / 12)

def run(facts, tax_year):
    """facts (one person): person, date_of_birth, married (bool), coverage ('self'|'family'; family if either spouse has family coverage),
    months_eligible (0-12: months an eligible individual on the 1st and not on Medicare; 12 if eligible on December 1 under the last-month rule),
    spouse_hsa_eligible (bool: spouse also an eligible individual with family coverage), family_share (this spouse's share of the
    family limit, default 0.5), contributions (line 2: made by you or on your behalf, not employer/cafeteria), employer_contributions
    (line 9: W-2 box 12 code W), funding_distribution (line 10), archer_msa (line 4), distributions (14a: 1099-SA box 1),
    rolled_or_excess_withdrawn (14b), qualified_medical (15), disabled (bool), died (bool), taxable_after_65 (if 65 during 2025), testing_period_failure (bool)."""
    c = load_rules(tax_year)
    who = facts.get("person", "taxpayer")
    oos, gaps, L = [], [], {}
    g = lambda k: dollars(facts.get(k))
    if g("archer_msa"):
        oos.append({"item": f"{who}_archer_msa", "why": "Archer MSA contributions (Form 8853) reduce the HSA limit; Form 8853 isn't built."})
    if facts.get("testing_period_failure"):
        oos.append({"item": f"{who}_8889_part_iii", "why": "Losing HDHP coverage during the testing period (last-month rule or funding distribution) needs Part III, which isn't built."})
    dob = facts.get("date_of_birth")
    contributing = g("contributions") or g("employer_contributions") or g("funding_distribution")
    if contributing:
        if not dob:
            gaps.append({"gap_id": f"{who}_dob", "question": "What is your date of birth? At 55 or older the HSA limit is $1,000 higher."})
        if facts.get("coverage") not in ("self", "family") or facts.get("months_eligible") is None:
            gaps.append({"gap_id": f"{who}_hdhp", "question": "Were you covered by a high-deductible health plan (self-only or family), for how many months, and were you enrolled in Medicare any month? Eligible on December 1 counts as all 12 under the last-month rule."})
    m = max(0, min(12, int(facts.get("months_eligible") or 0)))
    age55 = bool(dob and dob <= c["age_55_born_on_or_before"]["value"])
    cov, married = facts.get("coverage", "self"), bool(facts.get("married"))
    if contributing or g("distributions"):
        L["1"] = facts.get("coverage")
    if contributing:
        base = c["limit"]["value"][cov] + (c["catch_up"]["value"] if age55 and (not married or cov == "self") else 0)
        L["2"] = g("contributions")
        L["3"] = prorate(base, m)
        L["4"] = g("archer_msa")
        L["5"] = max(0, L["3"] - L["4"])
        if married and cov == "family" and facts.get("spouse_hsa_eligible"):
            share = Decimal(str(facts.get("family_share", "0.5")))
            L["6"] = dollars(Decimal(L["5"]) * share)
        else:
            L["6"] = L["5"]
        L["7"] = prorate(c["catch_up"]["value"], m) if (age55 and married and cov == "family") else 0
        L["8"] = L["6"] + L["7"]
        L["9"] = g("employer_contributions")
        L["10"] = g("funding_distribution")
        L["11"] = L["9"] + L["10"]
        L["12"] = max(0, L["8"] - L["11"])
        L["13"] = min(L["2"], L["12"])
        if L["11"] > L["8"]:
            oos.append({"item": f"{who}_employer_hsa_excess", "why": "Employer HSA contributions exceed your limit; the excess is wages and the employer may need to correct the W-2. Not built."})
    excess = L.get("2", 0) - L.get("13", 0)
    if g("distributions"):
        L["14a"] = g("distributions")
        L["14b"] = g("rolled_or_excess_withdrawn")
        L["14c"] = max(0, L["14a"] - L["14b"])
        L["15"] = min(L["14c"], g("qualified_medical"))
        L["16"] = L["14c"] - L["15"]
        cut = c["age_65_all_year_born_on_or_before"]["value"]
        age65 = bool(dob and dob <= cut)
        turned_65 = bool(dob and not age65 and dob[:4] == str(int(cut[:4])))
        if L["16"] and turned_65 and not (facts.get("disabled") or facts.get("died")) and facts.get("taxable_after_65") is None:
            gaps.append({"gap_id": f"{who}_hsa_65_date", "question": f"You turned 65 in {tax_year}. How much of the taxable HSA distribution was taken after your 65th birthday? That part has no 20% tax."})
        exempt = age65 or facts.get("disabled") or facts.get("died")
        subject = 0 if exempt else max(0, L["16"] - (g("taxable_after_65") if turned_65 else 0))
        L["17a"] = bool(L["16"] and subject < L["16"])
        L["17b"] = dollars(Decimal(subject) * Decimal(c["additional_tax_rate"]["value"]))
    return {"skill": "form-8889", "tax_year": tax_year, "rules_status": c["status"], "person": who, "required": bool(L), "lines": L,
            "excess_contribution": excess,
            "gives_lines": {"schedule_1.hsa_deduction": L.get("13", 0), "schedule_1.line_8f": L.get("16", 0),
                            "schedule_2.line_17c": L.get("17b", 0), "form_5329.hsa_excess_2025": excess},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
