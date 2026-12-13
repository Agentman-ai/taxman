"""Form 5695 (2025): residential clean energy credit (Part I, Schedule 3 line 5a) and
energy efficient home improvement credit (Part II, Schedule 3 line 5b).
2026 (draft): both credits ended after 2025; the form keeps only lines 1-4, the 2025 carryforward."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR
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

def pct(x, rate):
    return dollars(Decimal(dollars(x)) * Decimal(rate))

def _items(facts, key, c, gaps):
    """Costs of items that need a QMID; items without one are left out and asked about."""
    total = 0
    for i, it in enumerate(facts.get(key) or []):
        cost = dollars(it.get("cost")) - dollars(it.get("subsidy"))
        if key in c["part_ii"]["qmid_required"] and not str(it.get("qmid") or "").strip():
            gaps.append({"gap_id": f"qmid_{key}_{i}", "question": f"What is the 4-character Qualified Manufacturer Identification Number (QMID) for {it.get('description') or key.replace('_', ' ')} costing ${dollars(it.get('cost')):,}? It's on the manufacturer's certification or invoice; without it there's no credit for that item."})
            continue
        if key in c["part_ii"]["qmid_required"] and len(str(it["qmid"]).strip()) != 4:
            gaps.append({"gap_id": f"qmid_{key}_{i}", "question": f"The QMID '{it['qmid']}' for {it.get('description') or key} isn't 4 characters. Please check it."})
            continue
        total += max(0, cost)
    return total

def part_ii(facts, c, gaps, oos):
    p, r = c["part_ii"]["caps"], c["rate"]
    L = {}
    home = facts.get("home_improvements") or {}
    if not home:
        return L, 0
    if home.get("joint_occupants") or home.get("condo_or_coop_share"):
        oos.append({"item": "form_5695_part_ii_allocation", "why": "Joint occupants or a condo / co-op share (lines 32a-32b): the allocation is not built."})
    if home.get("business_use_over_20_percent"):
        oos.append({"item": "form_5695_business_use", "why": "Home used more than 20% for business: the cost allocation is not built."})
    sec_a_items = any(home.get(x) for x in ("insulation", "doors", "windows"))
    any_items = sec_a_items or any(home.get(x) for x in ("central_ac", "water_heaters", "furnaces_boilers", "enabling_property", "audit", "heat_pumps", "heat_pump_water_heaters", "biomass"))
    for k in ("main_home", "original_user", "lasts_5_years"):
        if home.get(k) is None and (sec_a_items if k == "lasts_5_years" else any_items):
            gaps.append({"gap_id": f"5695_17_{k}", "question": {"main_home": "Is this your main home, in the United States?", "original_user": "Were you the first person to use (place in service) these items?", "lasts_5_years": "Are they expected to last at least 5 years?"}[k]})
    sec_a_ok = all(home.get(k) for k in ("main_home", "original_user", "lasts_5_years")) and not home.get("new_construction")
    L["18a"] = dollars(home.get("insulation")) if sec_a_ok else 0
    L["18b"] = min(pct(L["18a"], r), p["insulation"])
    doors = sorted([d for d in (home.get("doors") or [])], key=lambda d: -dollars(d.get("cost"))) if sec_a_ok else []
    top = _items({"doors": doors[:1]}, "doors", c, gaps)
    rest = _items({"doors": doors[1:]}, "doors", c, gaps)
    L["19a"], L["19c"] = top, min(pct(top, r), p["door_each"])
    L["19f"] = rest; L["19g"] = pct(rest, r)
    L["19h"] = min(L["19c"] + L["19g"], p["doors_total"])
    L["20c"] = _items({"windows": home.get("windows") if sec_a_ok else []}, "windows", c, gaps)
    L["20d"] = min(pct(L["20c"], r), p["windows"])
    sec_b_ok = bool(home.get("main_home") and home.get("original_user"))   # 25C: main home in the U.S., originally placed in service by you
    def line(key, cap):
        cost = _items(home, key, c, gaps) if sec_b_ok else 0
        return cost, min(pct(cost, r), cap)
    L["22c"], L["22d"] = line("central_ac", p["central_ac"])
    L["23c"], L["23d"] = line("water_heaters", p["water_heaters"])
    L["24c"], L["24d"] = line("furnaces_boilers", p["furnaces_boilers"])
    en = home.get("enabling_property") or {}
    L["25c"] = 0
    if en:
        if not en.get("enabled_property_installed_2025"):
            pass
        elif en.get("code") not in c["part_ii"]["enabling_codes"]:
            gaps.append({"gap_id": "5695_25b_code", "question": "Which property does the panelboard or circuit enable (code A-G on Form 5695 line 25b)?"})
        else:
            L["25c"] = _items({"enabling_property": [en]}, "enabling_property", c, gaps) if sec_b_ok else 0
    L["25e"] = min(pct(L["25c"], r), p["enabling_property"])
    au = home.get("audit") or {}
    L["26b"] = dollars(au.get("cost")) if au.get("certified_auditor_written_report") else 0
    if au.get("cost") and au.get("certified_auditor_written_report") is None:
        gaps.append({"gap_id": "5695_26a", "question": "Was the home energy audit done by a certified Qualified Home Energy Auditor, with an inspection and a written report?"})
    L["26c"] = min(pct(L["26b"], r), p["audit"])
    L["27"] = sum(L[k] for k in ("18b", "19h", "20d", "22d", "23d", "24d", "25e", "26c"))
    L["28"] = min(L["27"], p["line_28_total"])
    hp = sum(_items(home, k, c, gaps) for k in ("heat_pumps", "heat_pump_water_heaters", "biomass")) if sec_b_ok else 0
    L["29g"] = hp; L["29h"] = min(pct(hp, r), p["heat_pumps_biomass"])
    L["30"] = L["28"] + L["29h"]
    lim = max(0, dollars(facts.get("tax_line_18")) - dollars(facts.get("schedule_3_lines_1_4_6d_6l")))
    L["31"] = lim
    L["32"] = min(L["30"], lim)
    return L, L["32"]

def part_i(facts, c, line_32, gaps, oos):
    r = c["rate"]
    ce = facts.get("clean_energy") or {}
    L = {}
    for n, k in zip(("1", "2", "3", "4"), c["part_i"]["elements"][:4]):
        L[n] = max(0, dollars(ce.get(k)) - dollars(ce.get(k + "_subsidy")))
    bat = dollars(ce.get("battery_storage"))
    if bat and ce.get("battery_kwh") is None:
        gaps.append({"gap_id": "5695_5a", "question": "What is the battery's capacity in kWh? It must be at least 3 kWh to qualify."})
    L["5a"] = bool(bat) and Decimal(str(ce.get("battery_kwh") or 0)) >= c["part_i"]["battery_min_kwh"]
    L["5b"] = max(0, bat - dollars(ce.get("battery_storage_subsidy"))) if L["5a"] else 0
    L["6a"] = sum(L[k] for k in ("1", "2", "3", "4", "5b"))
    L["6b"] = pct(L["6a"], r)
    fc = ce.get("fuel_cell") or {}
    L["8"] = L["9"] = L["10"] = L["11"] = 0
    if fc:
        if fc.get("joint_occupants"):
            oos.append({"item": "form_5695_7c", "why": "Fuel cell with joint occupants (line 7c, $1,667 per half kW allocation) is not built."})
        if fc.get("main_home"):
            L["8"] = dollars(fc.get("cost")); L["9"] = pct(L["8"], r)
            kw = Decimal(str(fc.get("kw") or 0))
            inc = Decimal(c["part_i"]["fuel_cell_increment_kw"])
            kw = (kw / inc).to_integral_value(rounding=ROUND_FLOOR) * inc if kw >= Decimal(c["part_i"]["fuel_cell_min_kw"]) else Decimal(0)
            L["10"] = dollars(kw * c["part_i"]["fuel_cell_per_kw"])
            L["11"] = min(L["9"], L["10"])
    if ce.get("business_use_over_20_percent"):
        oos.append({"item": "form_5695_business_use", "why": "Home used more than 20% for business: the cost allocation is not built."})
    L["12"] = dollars(facts.get("carryforward_from_2024"))
    L["13"] = L["6b"] + L["11"] + L["12"]
    subtract = dollars(facts.get("schedule_3_lines_1_4_6d_6l")) + line_32 + dollars(facts.get("form_1040_line_19")) + dollars(facts.get("schedule_3_lines_6c_6f_6g_6h_6m"))
    L["14"] = max(0, dollars(facts.get("tax_line_18")) - subtract)
    L["15"] = min(L["13"], L["14"])
    L["16"] = L["13"] - L["15"]
    return L

def carryforward_only(facts, c, tax_year):
    """Form 5695 (2026 draft) lines 1-4: last year's unused residential clean energy credit (2025 Form 5695 line 16),
    limited by the Residential Clean Energy Credit Limit Worksheet; the rest carries to the next year."""
    oos = []
    if facts.get("clean_energy") or facts.get("home_improvements"):
        oos.append({"item": "form_5695_new_expenditures", "why": c["terminated"] + " Only a carryforward from 2025 can be used."})
    L = {"1": dollars(facts.get("carryforward_from_prior_year", facts.get("carryforward_from_2024")))}
    subtract = dollars(facts.get("schedule_3_lines_1_4_6d_6l")) + dollars(facts.get("form_1040_line_19")) + dollars(facts.get("schedule_3_lines_6c_6f_6g_6h_6m"))
    L["2"] = max(0, dollars(facts.get("tax_line_18")) - subtract)
    L["3"] = min(L["1"], L["2"])
    L["4"] = L["1"] - L["3"]
    L["13"] = L["1"]   # the total available, under its 2025 line number for callers
    notes = [f"Unused residential clean energy credit {L['4']:,} (line 4) carries to {tax_year + 1}."] if L["4"] else []
    return {"skill": "form-5695", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["1"]),
            "lines": L, "carryforward_to_2026": L["4"], "carryforward_to_next_year": L["4"], "notes": notes,
            "gives_lines": {"schedule_3.residential_clean_energy_credit": L["3"], "schedule_3.energy_efficient_home_improvement_credit": 0},
            "out_of_scope": oos, "open_items": [], "ready": not oos}

def run(facts, tax_year):
    """facts: tax_line_18 (Form 1040 line 18), schedule_3_lines_1_4_6d_6l, form_1040_line_19 (child tax credit; 0 on the first pass),
    schedule_3_lines_6c_6f_6g_6h_6m, carryforward_from_2024,
    clean_energy {solar_electric, solar_water_heating, small_wind, geothermal_heat_pump, battery_storage, battery_kwh, <element>_subsidy,
                  fuel_cell {main_home, cost, kw, joint_occupants}, business_use_over_20_percent},
    home_improvements {main_home, original_user, lasts_5_years, new_construction, joint_occupants, condo_or_coop_share,
                       insulation, doors/windows/central_ac/water_heaters/furnaces_boilers/heat_pumps/heat_pump_water_heaters/biomass: [{cost, qmid, subsidy, description}],
                       enabling_property {cost, qmid, code, enabled_property_installed_2025}, audit {cost, certified_auditor_written_report}}.
    Costs are after utility subsidies not included in income."""
    c = load_rules(tax_year)
    gaps, oos = [], []
    if c.get("carryforward_only"):
        return carryforward_only(facts, c, tax_year)
    L2, b5 = part_ii(facts, c, gaps, oos)
    L1 = part_i(facts, c, b5, gaps, oos)
    required = bool(L1["13"] or L2.get("30"))
    notes = []
    if L1["16"]:
        notes.append(f"Unused residential clean energy credit {L1['16']:,} (line 16): the 2025 instructions say it can be carried to 2026. File Form 5695 even if none is used this year.")
    return {"skill": "form-5695", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "lines": {**L1, **L2}, "carryforward_to_2026": L1["16"], "notes": notes,
            "gives_lines": {"schedule_3.residential_clean_energy_credit": 0 if oos else L1["15"],
                            "schedule_3.energy_efficient_home_improvement_credit": 0 if oos else L2.get("32", 0)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
