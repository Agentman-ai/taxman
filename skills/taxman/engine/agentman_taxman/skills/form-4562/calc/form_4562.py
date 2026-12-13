"""Form 4562 (2025): Depreciation and Amortization, for a sole proprietor's equipment.

Built: Part I section 179 (lines 1-13) for non-listed tangible personal property, Part II special
depreciation allowance (line 14), Part III MACRS GDS for 3-, 5-, 7-, 10-, 15- and 20-year property
(line 17 for earlier years' assets, lines 19a-19f for 2025 assets, half-year or mid-quarter
convention from the Pub. 946 Appendix A tables) and the line 22 total.

Part V (listed property): vehicles used more than 50% for business, placed in service in 2025, with
the Rev. Proc. 2025-16 passenger automobile limits (times the business-use share) and the $31,300
section 179 cap for SUVs over 6,000 pounds; earlier years' vehicles take the limit for their recovery
year as given. Vehicles placed in service in 2025 used 50% or less for business go on line 27: ADS straight
line over 5 years (Pub. 946 Tables A-8 to A-12), no section 179 or special allowance, and the passenger
automobile limit without the special allowance. Not built (refer out): a prior-year vehicle whose business use
fell to 50% or less (ADS recapture), other listed property,
real property (27.5/39-year,
mid-month), ADS, the 150% declining balance election, amortization (Part VI), qualified production
property, section 179 for real property, and line 10 carryovers from 2024 is taken as given.

Facts:
  assets_2025: [{description, cls (3|5|7|10|15|20), cost, business_use (default 1.0), month_placed
                 (1-12), acquired_after_2025_01_19 (bool), section_179 (amount elected),
                 listed (bool), real_property (bool); vehicles: vehicle (bool), gvw_pounds, suv (bool),
                 business_miles, total_miles (business_use is figured from these), written_evidence (bool)}]
  prior_assets: [{description, cls, year_placed, convention ("HY"|"MQ1".."MQ4"),
                  depreciable_basis (basis after section 179 and special allowance), vehicle, business_use,
                  limit_this_year (the passenger automobile limit for this recovery year, from the
                  revenue procedure for the year it was placed in service)}]
  section_179_carryover_from_2024 (line 10), business_income_limit (line 11: taxable income
  from trades or businesses you actively conduct, including wages, figured without the 179
  deduction), elect_out_special_allowance_classes [cls], elect_40_percent (bool).
"""
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rules(tax_year):
    return json.load(open(os.path.join(HERE, "rules", str(tax_year), "constants.json")))

def dollars(x):
    return int(round(float(x or 0)))

def required(facts):
    return bool(facts.get("assets_2025") or facts.get("prior_assets") or facts.get("section_179_carryover_from_2024"))

def pct(c, cls, conv, year_index):
    col = c["macrs_percent_tables"][conv][str(cls)]
    return float(col[year_index]) / 100 if 0 <= year_index < len(col) else 0.0

def amt_150db(cls, conv):
    """MACRS 150% declining balance percentages (switch to straight line), the AMT method for property placed in service after
    1998 (i6251 line 2l). Each year rounded to 2 decimals and the last year takes the rest, as in Pub. 946 Tables A-14 to A-18."""
    from fractions import Fraction as F
    n = int(cls); first = {"HY": F(1, 2), "MQ1": F(7, 8), "MQ2": F(5, 8), "MQ3": F(3, 8), "MQ4": F(1, 8)}[conv]
    rate, rem, used, out = F(3, 2) / n, F(1), F(0), []
    while rem > 0 and used < n:
        frac = first if not out else F(1)
        left = n - used
        d = min(rem, max(rem * rate * frac, rem * min(frac, left) / left))
        out.append(d); rem -= d; used += frac
    pcts = [round(float(x) * 100, 2) for x in out]
    pcts[-1] = round(100 - sum(pcts[:-1]), 2)
    return pcts

def run(facts, tax_year=2025):
    c = rules(tax_year)
    oos, gaps, L, rows = [], [], {}, []
    assets, qpp = [], []
    for a in facts.get("assets_2025") or []:
        if a.get("vehicle") and a.get("business_miles") is not None and a.get("total_miles"):
            a = {**a, "business_use": float(a["business_miles"]) / float(a["total_miles"])}   # i4562 lines 30-36: business miles / total miles
        if a.get("listed") and not a.get("vehicle"):
            oos.append({"item": "listed_property", "why": f"{a.get('description')}: listed property other than vehicles is not built."}); continue
        if a.get("vehicle"):
            if a.get("business_use") is None:
                gaps.append({"item": f"{a.get('description')}.miles", "question": f"How many miles was {a.get('description')} driven in {tax_year} in total, and how many for the business?"}); continue
            if float(a["business_use"]) <= 0.5:   # Pub. 946 ch. 5: not predominantly business use: ADS straight line, no 179 or special allowance (line 27)
                a = {**a, "ads": True}
            if a.get("written_evidence") is None:
                gaps.append({"item": f"{a.get('description')}.evidence", "question": f"Do you have written records (a mileage log) backing the business use of {a.get('description')}? Form 4562 line 24 asks."})
            if a.get("gvw_pounds") is None and not a.get("suv"):
                gaps.append({"item": f"{a.get('description')}.gvw", "question": f"What is the gross vehicle weight rating of {a.get('description')}? Over 6,000 pounds isn't limited as a passenger automobile."})
        if a.get("qualified_production_property"):
            qpp.append(a); continue
        if a.get("real_property") or str(a.get("cls")) not in c["methods"]:
            oos.append({"item": "real_property", "why": f"{a.get('description')}: real property or a class other than 3-20 year is not built."}); continue
        bu = float(a.get("business_use", 1.0))
        if bu <= 0.5 and not a.get("ads"):
            oos.append({"item": "business_use_50_or_less", "why": f"{a.get('description')}: 50% or less business use needs ADS; not built."}); continue
        if a.get("month_placed") is None:
            gaps.append({"item": f"{a.get('description')}.month_placed", "question": f"What month was {a.get('description')} placed in service?"}); continue
        assets.append({**a, "basis": dollars(dollars(a.get("cost")) * bu)})
    # Part I: section 179
    s179 = c["section_179"]
    def cap179(a):
        if a.get("ads"):
            return 0
        e = min(dollars(a.get("section_179")), a["basis"])
        if a.get("vehicle") and (a.get("suv") or dollars(a.get("gvw_pounds")) > c["passenger_auto_max_gvw"]["value"]):
            e = min(e, c["suv_section_179_limit"]["value"])
        return e
    elected = [cap179(a) for a in assets]
    L["1"] = s179["dollar_limit"]
    L["2"] = sum(a["basis"] for a in assets if not a.get("ads"))   # section 179 property only
    L["3"] = s179["threshold"]
    L["4"] = max(0, L["2"] - L["3"])
    L["5"] = max(0, L["1"] - L["4"])
    L["8"] = sum(elected)
    L["9"] = min(L["5"], L["8"])
    L["10"] = dollars(facts.get("section_179_carryover_from_2024"))
    if (L["8"] or L["10"]) and facts.get("business_income_limit") is None:
        gaps.append({"item": "business_income_limit", "question": "What is your taxable income from businesses you actively run, including wages, before the section 179 deduction (Form 4562 line 11)?"})
    bil = dollars(facts.get("business_income_limit")) if facts.get("business_income_limit") is not None else L["9"] + L["10"]
    L["11"] = min(max(0, bil), L["5"])
    L["12"] = min(L["9"] + L["10"], L["11"])
    L["13"] = L["9"] + L["10"] - L["12"]
    # 179 taken on each asset this year, in proportion when line 9 or 12 limits it
    allowed_now = min(L["9"], L["12"])
    scale = allowed_now / L["8"] if L["8"] else 0
    taken = [int(round(e * scale)) for e in elected]
    if taken:
        taken[-1] += allowed_now - sum(taken)
    # the elected (not just allowed) 179 reduces basis: disallowed amount carries over, basis stays reduced
    # Part II: special depreciation allowance
    out_cls = {str(x) for x in facts.get("elect_out_special_allowance_classes") or []}
    L["14"] = 0
    after = []
    for a, e in zip(assets, elected):
        b = a["basis"] - e
        if a.get("ads"):
            rate = 0.0
        elif str(a["cls"]) in out_cls:
            rate = 0.0
        elif a.get("acquired_after_2025_01_19") is None:
            gaps.append({"item": f"{a.get('description')}.acquired_after_2025_01_19", "question": f"Did you acquire {a.get('description')} (sign the binding contract) after January 19, 2025?"}); rate = 0.0
        elif a["acquired_after_2025_01_19"] and facts.get("elect_40_percent") and c["special_allowance"]["elect_40_percent_rate"] is None:
            gaps.append({"item": "elect_40_percent", "question": "The 40% special allowance election applied only to the first tax year ending after January 19, 2025. It isn't available this year; remove it to use 100%."}); rate = 0.0
        elif a["acquired_after_2025_01_19"] and not facts.get("elect_40_percent"):
            rate = c["special_allowance"]["acquired_after_2025_01_19"]
        else:
            rate = c["special_allowance"]["acquired_before_2025_01_20"]
        sda = dollars(b * rate)
        L["14"] += sda
        after.append((a, b, sda, b - sda))
    # Part III: convention for 2025 assets (test on basis after 179, before special allowance)
    tot = sum(b for _, b, _, _ in after)
    q4 = sum(b for a, b, _, _ in after if int(a["month_placed"]) >= 10)
    mq = tot > 0 and q4 > c["mid_quarter_test_share"] * tot
    L["19"] = {}
    L["26"], L["27"] = [], []
    for (a, b, sda, base), e in zip(after, elected):
        conv = f"MQ{(int(a['month_placed']) - 1) // 3 + 1}" if mq else "HY"
        d = dollars(base * pct(c, a["cls"], conv, 0))
        if a.get("ads"):   # Part V line 27: ADS straight line, 5 years for cars and light trucks (Pub. 946 Table B-1)
            d = dollars(base * c["ads_straight_line"]["5"][conv][0] / 100)
            bu = float(a.get("business_use"))
            passenger = not a.get("suv") and dollars(a.get("gvw_pounds")) <= c["passenger_auto_max_gvw"]["value"]
            lim = dollars(c["passenger_auto_limits"]["without_special_allowance"][0] * bu) if passenger else None
            d_used = min(d, lim) if lim is not None else d
            L["27"].append({"description": a.get("description"), "business_use": round(bu, 4), "basis": base, "recovery_period": 5,
                            "method": "S/L - " + conv, "depreciation": d_used, "limit": lim})
            rows.append({"description": a.get("description"), "basis": a["basis"], "section_179_elected": 0, "special_allowance": 0,
                         "macrs_basis": base, "convention": conv, "method": "ADS straight line", "depreciation": d_used, "limit": lim})
            if dollars(a.get("section_179")):
                gaps.append({"item": f"{a.get('description')}.section_179_not_allowed", "note": f"{a.get('description')}: used 50% or less for business, so no section 179 deduction is allowed (Pub. 946 ch. 5)."})
            continue
        if a.get("vehicle"):     # Part V line 26: depreciation (special allowance + MACRS) and section 179 within the passenger auto limit
            bu = float(a.get("business_use", 1.0))
            passenger = not a.get("suv") and dollars(a.get("gvw_pounds")) <= c["passenger_auto_max_gvw"]["value"]
            if passenger:
                tbl = c["passenger_auto_limits"]["with_special_allowance" if sda else "without_special_allowance"]
                lim = dollars(tbl[0] * bu)
                over = max(0, e + sda + d - lim)
                cut_sda = min(sda, over); sda_used = sda - cut_sda; over -= cut_sda
                d_used = max(0, d - over)
            else:
                lim, sda_used, d_used = None, sda, d
            L["14"] -= sda           # a vehicle's special allowance goes on line 26 with its depreciation, not line 14
            L["26"].append({"description": a.get("description"), "business_use": round(bu, 4), "basis": base + sda, "convention": conv,
                            "depreciation": sda_used + d_used, "section_179": e, "limit": lim})
            rows.append({"description": a.get("description"), "basis": a["basis"], "section_179_elected": e, "special_allowance": sda_used,
                         "macrs_basis": base, "convention": conv, "depreciation": d_used, "limit": lim})
            continue
        key = {"3": "19a", "5": "19b", "7": "19c", "10": "19d", "15": "19e", "20": "19f"}[str(a["cls"])]
        L["19"].setdefault(key, {"basis": 0, "deduction": 0, "convention": conv})
        L["19"][key]["basis"] += base; L["19"][key]["deduction"] += d
        rows.append({"description": a.get("description"), "basis": a["basis"], "section_179_elected": next(e for x, e in zip(assets, elected) if x is a),
                     "special_allowance": sda, "macrs_basis": base, "convention": conv, "depreciation": d})
    L["17"] = 0
    for p in facts.get("prior_assets") or []:
        if str(p.get("cls")) not in c["methods"]:
            oos.append({"item": "real_property", "why": f"{p.get('description')}: class not built."}); continue
        conv = p.get("convention") or "HY"
        yi = tax_year - int(p["year_placed"])
        d = dollars(dollars(p.get("depreciable_basis")) * pct(c, p["cls"], conv, yi))
        # Form 6251 line 2l: 200% declining balance property placed in service after 1998 that wasn't special allowance property
        # (or was elected out before 2016) is refigured at 150% declining balance (i6251, line 2l)
        amt_d = d
        yp = int(p["year_placed"])
        if str(p["cls"]) in ("3", "5", "7", "10") and d:
            if yp < 1999:
                oos.append({"item": "amt_pre_1999_property", "why": f"{p.get('description')}: AMT depreciation for property placed in service before 1999 (ADS class lives) isn't built."})
            elif yp < 2018:
                sa = p.get("special_allowance")   # "claimed", "elected_out", "not_qualified"
                if sa is None:
                    gaps.append({"item": f"{p.get('description')}.special_allowance", "question": f"When {p.get('description')} was placed in service in {yp}, did you claim the special depreciation allowance (bonus depreciation), elect out of it, or did it not qualify (for example, used property bought before September 28, 2017)?"})
                elif sa == "not_qualified" or (sa == "elected_out" and yp < 2016):
                    tbl = amt_150db(p["cls"], conv)
                    amt_d = dollars(dollars(p.get("depreciable_basis")) * (tbl[yi] / 100 if yi < len(tbl) else 0))
        if p.get("vehicle"):
            bu = float(p.get("business_use", 1.0))
            if bu <= 0.5:
                oos.append({"item": "listed_50_percent_or_less", "why": f"{p.get('description')}: business use fell to 50% or less; ADS and recapture aren't built."}); continue
            if p.get("limit_this_year") is None and not p.get("heavy"):
                gaps.append({"item": f"{p.get('description')}.limit", "question": f"What is the passenger automobile depreciation limit for {p.get('description')}'s recovery year {yi + 1} (from the revenue procedure for the year it was placed in service)?"})
            elif p.get("limit_this_year") is not None:
                d = min(d, dollars(float(p["limit_this_year"]) * bu)); amt_d = min(amt_d, dollars(float(p["limit_this_year"]) * bu))
            L["26"].append({"description": p.get("description"), "business_use": bu, "basis": dollars(p.get("depreciable_basis")), "convention": conv, "depreciation": d, "section_179": 0})
            L["amt_2l"] = L.get("amt_2l", 0) + d - amt_d
            rows.append({"description": p.get("description"), "macrs_basis": dollars(p.get("depreciable_basis")), "convention": conv, "recovery_year": yi + 1, "depreciation": d})
            continue
        L["17"] += d
        L["amt_2l"] = L.get("amt_2l", 0) + d - amt_d
        rows.append({"description": p.get("description"), "macrs_basis": dollars(p.get("depreciable_basis")), "convention": conv, "recovery_year": yi + 1, "depreciation": d})
    # Section 168(n) qualified production property: 100% of the production part of the building on line 14, with a "QPP" statement
    L["qpp"], notes = [], []
    q = c.get("qualified_production_property")
    for a in qpp:
        name = a.get("description") or "the building"
        if not q:
            oos.append({"item": "qualified_production_property", "why": f"{name}: qualified production property isn't available for {tax_year}."}); continue
        asks = [("construction_began_after_2025_01_19", f"Did construction of {name} begin (or did you acquire it, unused) after January 19, 2025?"),
                ("original_use", f"Did you put {name} into use first (no one used it before, or it was never used in production before you bought it)?"),
                ("used_by_taxpayer", f"Do you use {name} in your own production activity (not leased to someone else)?"),
                ("production_share", f"What share of {name} is used for manufacturing, production or refining (not offices, sales, parking, research or engineering)? A fraction such as 0.8.")]
        if tax_year == 2025:
            asks.append(("placed_in_service_after_2025_07_04", f"Was {name} placed in service after July 4, 2025?"))
        missing = [k for k, _ in asks if a.get(k) is None]
        for k, qn in asks:
            if a.get(k) is None:
                gaps.append({"item": f"{name}.{k}", "question": qn})
        if missing:
            continue
        no = [k for k, _ in asks if k != "production_share" and a.get(k) is False]
        if no or tax_year >= 2031:
            oos.append({"item": "qualified_production_property", "why": f"{name}: not qualified production property ({', '.join(no) or 'placed in service after 2030'}): depreciate it as 39-year nonresidential real property, which isn't built."}); continue
        if a.get("elect_qpp") is False:
            oos.append({"item": "real_property", "why": f"{name}: you chose not to elect the section 168(n) allowance; 39-year nonresidential real property isn't built."}); continue
        cost = dollars(a.get("cost"))
        share = min(1.0, max(0.0, float(a["production_share"])))
        allow = dollars(cost * share * q["rate"])
        L["14"] += allow
        L["qpp"].append({"description": name, "cost": cost, "production_share": share, "allowance": allow})
        notes.append(f"{name}: {allow:,} of section 168(n) special depreciation (qualified production property) is on line 14. Attach a statement "
                     "marked \"QPP\" identifying the property; follow the IRS guidance on making the election. If within 10 years the building stops being "
                     "used for production, part of the allowance is recaptured as ordinary income.")
        if cost - allow > 0:
            oos.append({"item": "real_property", "why": f"{name}: the {cost - allow:,} non-production part of the building is 39-year nonresidential real property, which isn't built."})
    if not L["qpp"]:
        del L["qpp"]
    L["28"] = sum(v["depreciation"] for v in L["26"]) + sum(v["depreciation"] for v in L["27"])
    L["29"] = sum(v["section_179"] for v in L["26"])
    L["7"] = L["29"]
    L["21"] = L["28"]
    L["22"] = L["12"] + L["14"] + L["17"] + sum(v["deduction"] for v in L["19"].values()) + L["21"]
    return {"skill": "form-4562", "tax_year": tax_year, "rules_status": "final",
            "required": required(facts), "lines": L, "assets": rows, "mid_quarter": mq,
            "gives_lines": {"schedule_c.13": L["22"], "carryforward.section_179_to_2026": L["13"],
                            "form_6251.line_2l": L.get("amt_2l", 0)},
            "out_of_scope": oos, "open_items": gaps, **({"notes": notes} if notes else {}),
            "ready": not oos and not [g for g in gaps if "question" in g]}
