"""Form 8835 (2025): renewable electricity production credit (section 45), one Part II per qualified facility owned by the
filer. Gives Form 3800 Part III line 4e (production in the 4-year period beginning on the placed-in-service date, a specified
credit allowed against tentative minimum tax) and line 1f (other production). Standard library only."""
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


def _years_later(d, n):
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return d.replace(year=d.year + n, day=28)


def facility(f, tax_year, c, oos, gaps):
    """f: name, type (wind, closed_loop_biomass, geothermal, solar, offshore_wind, open_loop_biomass, landfill_gas, trash,
    hydropower, marine_hydrokinetic), placed_in_service, construction_began (YYYY-MM-DD), kwh_sold (produced and sold to an
    unrelated person in 2025), kwh_in_4_year_period (only when the 4-year period ends during 2025), kwh_in_credit_period (only when
    the 10-year period ends during 2025), qualified_facility (line 8: 'a' under 1 MW ac, 'b' construction before 1/29/2023,
    'c' prevailing wage and apprenticeship, 'd' none), domestic_content, energy_community (bool), tax_exempt_bond_ratio (line 5a),
    elective_payment or transfer_election (refer out), materially_participates (bool)."""
    name = f.get("name") or "facility"
    typ = f.get("type")
    F = {"name": name, "2a": typ, "4": f.get("construction_began"), "5": f.get("placed_in_service")}
    if f.get("elective_payment") or f.get("transfer_election"):
        oos.append({"item": f"8835_{name}_election", "why": f"{name}: elective payment and transfer elections (registration number, Form 3800 columns (f)-(j)) aren't built."})
    if f.get("materially_participates") is None:
        gaps.append({"gap_id": f"8835_{name}_participation", "question": f"{name}: did you materially participate in running it in {tax_year} (for example, more than 500 hours)? If not, the credit is a passive activity credit."})
    if not F["5"] or not F["4"]:
        gaps.append({"gap_id": f"8835_{name}_dates", "question": f"{name}: when did construction begin and when was it placed in service?"})
        return F, 0, 0
    pis, began = date.fromisoformat(F["5"]), date.fromisoformat(F["4"])
    start, end = date(tax_year, 1, 1), date(tax_year + 1, 1, 1)
    if F["4"] >= c["construction_began_before"]["value"]:
        F["not_allowed"] = "Construction began after 2024: the section 45 credit isn't available (the clean electricity production credit, Form 7211, may be)."
        oos.append({"item": f"8835_{name}_45y", "why": f"{name}: construction began after 2024; the clean electricity production credit (Form 7211) isn't built."})
        return F, 0, 0
    if typ == "solar" and pis.year < 2022:
        oos.append({"item": f"8835_{name}_old_solar", "why": f"{name}: a solar facility placed in service before 2022 isn't a section 45 facility on the {tax_year} form."})
        return F, 0, 0
    credit_end = _years_later(pis, c["credit_period_years"]["value"])
    kwh = Decimal(str(f.get("kwh_sold") or 0))
    if credit_end <= start:
        F["not_allowed"] = f"The 10-year credit period ended {credit_end.isoformat()}."
        return F, 0, 0
    if credit_end < end:
        if f.get("kwh_in_credit_period") is None:
            gaps.append({"gap_id": f"8835_{name}_10yr", "question": f"{name}: the 10-year credit period ends {credit_end.isoformat()}. How many kWh were produced and sold before then?"})
            return F, 0, 0
        kwh = Decimal(str(f["kwh_in_credit_period"]))
    after_2021 = pis.year >= 2022
    if after_2021:
        rate = Decimal(c["rates_hydro_marine_after_2022"]["value"]) if typ in ("hydropower", "marine_hydrokinetic") and pis.year >= 2023 else Decimal(c["rates_after_2021"]["value"][typ])
    else:
        rate = Decimal(c["rates_before_2022"]["value"][typ])
    F["1"] = {"kwh": str(kwh), "rate": str(rate), "c": dollars(kwh * rate)}
    F["2"] = F["1"]["c"]
    F["3"] = c["phaseout_line_3"]["value"]
    F["4_credit"] = F["2"] - F["3"]
    if f.get("tax_exempt_bond_ratio"):
        F["5a"] = Decimal(str(f["tax_exempt_bond_ratio"]))
        F["5b"] = dollars(F["4_credit"] * F["5a"])
        F["5c"] = dollars(F["4_credit"] * Decimal(c["bond_reduction_cap"]["value"]))
        F["5d"] = min(F["5b"], F["5c"])
        F["5a"] = str(F["5a"])
    else:
        F["5d"] = 0
    F["6"] = F["4_credit"] - F["5d"]
    F["7g"] = 0
    if typ in ("wind", "offshore_wind") and not after_2021 and str(began.year) in c["wind_phasedown"]["value"]:
        F["7g"] = dollars(F["6"] * Decimal(c["wind_phasedown"]["value"][str(began.year)]))
    F["8"] = F["6"] - F["7g"]
    q8 = f.get("qualified_facility")
    if after_2021 and q8 is None:
        gaps.append({"gap_id": f"8835_{name}_line8", "question": f"{name}: is its maximum net output under 1 megawatt (ac), did construction begin before January 29, 2023, or does it meet the prevailing wage and apprenticeship requirements? (Part I line 8)"})
    F["line_8"] = q8
    F["9"] = F["8"] * c["increased_credit_multiplier"]["value"] if after_2021 and q8 in ("a", "b", "c") else F["8"]
    if q8 == "c":
        oos.append({"item": f"8835_{name}_7220", "why": f"{name}: claiming the increased credit through prevailing wage and apprenticeship needs Form 7220, which isn't built."})
    bonus = Decimal(c["bonus_rate"]["value"])
    F["10"] = dollars(F["9"] * bonus) if f.get("domestic_content") and pis.year >= 2023 else 0
    F["11"] = dollars(F["9"] * bonus) if f.get("energy_community") and pis.year >= 2023 else 0
    F["12"] = F["9"] + F["10"] + F["11"]
    F["13"] = F["12"]
    # Form 3800 split: production in the 4-year period beginning on the placed-in-service date is a specified credit (line 4e)
    four_end = _years_later(pis, c["specified_credit_years"]["value"])
    if four_end >= end:
        spec = F["13"]
    elif four_end <= start:
        spec = 0
    else:
        k4 = f.get("kwh_in_4_year_period")
        if k4 is None:
            gaps.append({"gap_id": f"8835_{name}_4yr", "question": f"{name}: the 4-year period after it was placed in service ends {four_end.isoformat()}. How many of the kWh sold in {tax_year} were produced before then?"})
            spec = 0
        else:
            spec = dollars(Decimal(F["13"]) * Decimal(str(k4)) / kwh) if kwh else 0
    return F, spec, F["13"] - spec


def run(facts, tax_year):
    """facts: facilities [see facility()], k1_credit_4e, k1_credit_1f (line 14, from partnerships, S corporations, estates and trusts)."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    rows, spec, other = [], 0, 0
    passive = []   # a facility you don't materially participate in: a passive activity credit, limited by form-8582-cr first
    for f in facts.get("facilities") or []:
        F, s, o = facility(f, tax_year, c, oos, gaps)
        rows.append(F)
        if f.get("materially_participates") is False:
            nm = f.get("name") or "facility"
            passive += [x for x in ({"activity": nm, "form_3800_line": "4e", "kind": "other", "current": s},
                                    {"activity": nm, "form_3800_line": "1f", "kind": "other", "current": o}) if x["current"]]
        else:
            spec += s; other += o
    k4e, k1f = dollars(facts.get("k1_credit_4e")), dollars(facts.get("k1_credit_1f"))
    L = {"13": sum(F.get("13", 0) for F in rows), "14": k4e + k1f}
    L["15"] = L["13"] + L["14"]
    return {"skill": "form-8835", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["15"]), "lines": L, "facilities": rows,
            "gives_lines": {"form_3800.line_4e": spec + k4e, "form_3800.line_1f": other + k1f, "form_8582_cr.credits": passive},
            "out_of_scope": oos, "open_items": gaps, "ready": not (oos or gaps)}
