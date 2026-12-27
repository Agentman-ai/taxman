"""Runs the built schedule skills in the order return-prep-core will use.
Lines handed over by schedules that are not built yet come from the fixture's
`handed_over` block; everything else is computed."""
import importlib.util, os
_HERE = os.path.dirname(os.path.abspath(__file__))
# The form skills sit two levels up (this folder's layout and the packaged engine) or under skills/ (the GitHub repo).
ROOT = next(r for r in (os.path.join(_HERE, "..", ".."), os.path.join(_HERE, "..", "..", "..", "skills"))
            if os.path.isdir(os.path.join(r, "form-1040")))

def _load(skill, mod):
    spec = importlib.util.spec_from_file_location(mod, os.path.join(ROOT, skill, "calc", mod + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

main = _load("form-1040", "form_1040")
fsd = _load("filing-status-dependents", "filing_status_dependents")
sa = _load("schedule-a", "schedule_a")
tc = _load("tax-computation", "tax_computation")
sb = _load("schedule-b", "schedule_b")
sdm = _load("schedule-d", "schedule_d")
scm = _load("schedule-c", "schedule_c")
sem = _load("schedule-se", "schedule_se")
f7206 = _load("form-7206", "form_7206")
serm = _load("self-employed-retirement", "self_employed_retirement")
f8995 = _load("form-8995", "form_8995")
f8995a = _load("form-8995-a", "form_8995_a")
s1m = _load("schedule-1", "schedule_1")
s2m = _load("schedule-2", "schedule_2")
rdm = _load("retirement-distributions", "retirement_distributions")
ssb = _load("social-security-benefits", "social_security_benefits")
s1a = _load("schedule-1a", "schedule_1a")
f6251 = _load("form-6251", "form_6251")
dpm = _load("dependents", "dependents")
s8812 = _load("schedule-8812", "schedule_8812")
eicm = _load("earned-income-credit", "earned_income_credit")
f2441 = _load("form-2441", "form_2441")
s3m = _load("schedule-3", "schedule_3")
f8863 = _load("form-8863", "form_8863")
f8880 = _load("form-8880", "form_8880")
ftcm = _load("foreign-tax-credit", "foreign_tax_credit")
f8862 = _load("form-8862", "form_8862")
f1116 = _load("form-1116", "form_1116")
f5695 = _load("form-5695", "form_5695")
f4547 = _load("form-4547", "form_4547")
f1062 = _load("form-1062", "form_1062")
f8962 = _load("form-8962", "form_8962")
f8959 = _load("form-8959", "form_8959")
f8960 = _load("form-8960", "form_8960")
irad = _load("ira-deduction", "ira_deduction")
f8606 = _load("form-8606", "form_8606")
f5329 = _load("form-5329", "form_5329")
srm = _load("schedule-r", "schedule_r")
f8839 = _load("form-8839", "form_8839")
f8889 = _load("form-8889", "form_8889")
edum = _load("education-adjustments", "education_adjustments")
schm = _load("schedule-e", "schedule_e")
f8582 = _load("form-8582", "form_8582")
f4797 = _load("form-4797", "form_4797")
shm = _load("schedule-h", "schedule_h")
f8911 = _load("form-8911", "form_8911")
f8829 = _load("form-8829", "form_8829")
f8283 = _load("form-8283", "form_8283")
f4952 = _load("form-4952", "form_4952")
f8938 = _load("form-8938", "form_8938")
f114 = _load("fincen-114", "fincen_114")
f4562 = _load("form-4562", "form_4562")
f4684 = _load("form-4684", "form_4684")
f7203 = _load("form-7203", "form_7203")
f6198 = _load("form-6198", "form_6198")
f2210 = _load("form-2210", "form_2210")
f8936 = _load("form-8936", "form_8936")
f8814 = _load("form-8814", "form_8814")
f8615 = _load("form-8615", "form_8615")
f6252 = _load("form-6252", "form_6252")
f2555 = _load("form-2555", "form_2555")
f6781 = _load("form-6781", "form_6781")
f4137 = _load("form-4137", "form_4137")
f8919 = _load("form-8919", "form_8919")
f8915f = _load("form-8915-f", "form_8915_f")
sfm = _load("schedule-f", "schedule_f")
f3800 = _load("form-3800", "form_3800")
f4835 = _load("form-4835", "form_4835")
f8835 = _load("form-8835", "form_8835")
sjm = _load("schedule-j", "schedule_j")
f8582cr = _load("form-8582-cr", "form_8582_cr")


def _se_optional(f, person, biz, farms):
    """Schedule SE Part II election for one person: facts se_optional_method {person: {farm, nonfarm, regularly_self_employed,
    nonfarm_prior_years_used}}; gross farm income = Schedule F line 9 (+ K-1 box 14 code B), gross nonfarm = Schedule C line 7 (+ code C)."""
    om = (f.get("se_optional_method") or {}).get(person)
    if not om:
        return {}
    k1 = [e for e in f.get("partnerships") or [] if e.get("owner", "taxpayer") == person]
    return {"optional_method": {**om,
            "gross_farm_income": sum(x["gross"] for x in farms if x["owner"] == person) + sum(main.dollars(e.get("se_gross_farm_income")) for e in k1),
            "gross_nonfarm_income": sum(x["gross"] for x in biz if x["owner"] == person) + sum(main.dollars(e.get("se_gross_nonfarm_income")) for e in k1)}}


def run(fx):
    Y, f, h = fx["tax_year"], fx["facts"], fx.get("handed_over", {})
    early_notes = []
    status = f["filing_status"]
    trace, refer, forms = [], [], {}
    inv = {}
    fa = f.get("foreign_accounts") or []
    if any(not a.get("in_us") and (a.get("kind", "deposit") in ("deposit", "custodial") or a.get("financial_account")) for a in fa):
        f = {**f, "foreign_account": True}   # Schedule B line 7a
    if "interest" in f or "dividends" in f or f.get("foreign_account"):
        b = sb.run(f, Y); refer += b["out_of_scope"]; g = b["gives_lines"]; forms["schedule_b"] = b["lines"]
        inv.update({"taxable_interest": g["form_1040.taxable_interest"], "tax_exempt_interest": g["form_1040.tax_exempt_interest"],
                    "ordinary_dividends": g["form_1040.ordinary_dividends"], "qualified_dividends": g["form_1040.qualified_dividends"]})
        f = {**f, "capital_gain_distributions": g["schedule_d.capital_gain_distributions"],
             "distributions_need_rate_worksheets": g["schedule_d.distributions_need_rate_worksheets"]}
        inv["withholding_1099"] = g["form_1040.withholding_1099"]
        trace.append("schedule-b")
    r8814s = []
    for kid in f.get("form_8814_children") or []:   # parents' election: the child's interest and dividends on this return
        r = f8814.run({"child": kid, "parent_qualifies": f.get("form_8814_parent_qualifies")}, Y)
        refer += r["out_of_scope"]
        if not r["allowed"]:
            refer.append({"gap_id": f"8814_{kid.get('name')}", "question": f"Form 8814 can't be used for {kid.get('name')}: {'; '.join(r['why_not'])}. The child files their own return instead."})
            continue
        r8814s.append(r); g = r["gives_lines"]
        inv["qualified_dividends"] = inv.get("qualified_dividends", 0) + g["form_1040.qualified_dividends"]
        inv["ordinary_dividends"] = inv.get("ordinary_dividends", 0) + g["form_1040.ordinary_dividends"]
        f = {**f, "capital_gain_distributions": main.dollars(f.get("capital_gain_distributions")) + g["schedule_d.line_13"]}
    if r8814s: trace.append("form-8814")
    r4137, r8919 = {}, {}
    ssw = f.get("social_security_wages") or {}
    for o, v in (f.get("form_4137") or {}).items():   # unreported tips: Form 1040 line 1c, Schedule 2 line 5, Form 8959 line 2
        r = f4137.run({"person": o, "social_security_wages_and_tips": v.get("social_security_wages_and_tips", ssw.get(o, 0)), **v}, Y)
        if r["required"] or r["lines"]["4"]: r4137[o] = r
    for o, v in (f.get("form_8919") or {}).items():   # wages from a firm that treated you as a contractor: line 1g, Schedule 2 line 6
        r = f8919.run({"person": o, "social_security_wages_and_tips": v.get("social_security_wages_and_tips", ssw.get(o, 0)),
                       "form_4137_line_10": r4137[o]["lines"]["10"] if o in r4137 else 0, **v}, Y)
        refer += [x for x in r["open_items"] if "question" in x]
        if r["required"]: r8919[o] = r
    if r4137:
        trace.append("form-4137")
        inv["unreported_tips"] = main.dollars(f.get("unreported_tips")) + sum(r["gives_lines"]["form_1040.line_1c"] for r in r4137.values())
    if r8919:
        trace.append("form-8919")
        inv["wages_8919"] = main.dollars(f.get("wages_8919")) + sum(r["gives_lines"]["form_1040.line_1g"] for r in r8919.values())
    r2555 = {}
    for v in f.get("form_2555_people") or []:   # foreign earned income exclusion: Schedule 1 lines 8d and 24j, and the tax worksheets
        r = f2555.run(v, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        if not r["allowed"]:
            refer.append({"gap_id": f"2555_{r['person']}", "question": f"Form 2555 can't be used for {r['person']}: {'; '.join(r['why_not'])}."})
            continue
        r2555[r["person"]] = r
    if r2555:
        trace.append("form-2555")
        if any(ira.get(k) for ira in (f.get("ira") or {}).values() if ira for k in ("traditional_contributions", "roth_contributions")):
            refer.append({"item": "ira_with_form_2555", "why": "IRA contribution limits and MAGI with excluded foreign income (Pub. 590-A) aren't built."})
        f = {**f, "foreign_exclusions": {**(f.get("foreign_exclusions") or {}), **{f"form_2555_{o}": r["lines"]["45"] for o, r in r2555.items()}}}
    feitw = {"2a": sum(r["gives_lines"]["feitw.line_2a"] for r in r2555.values()), "2b": sum(r["gives_lines"]["feitw.line_2b"] for r in r2555.values())} if r2555 else None
    r6781 = None
    if f.get("section_1256"):   # Form 6781 before Schedule D (lines 4 and 11)
        r6781 = f6781.run(f["section_1256"], Y)
        refer += r6781["out_of_scope"]
        if r6781["required"]:
            trace.append("form-6781")
            f = {**f, "form_6781_short": r6781["gives_lines"]["schedule_d.line_4_form_6781"], "form_6781_long": r6781["gives_lines"]["schedule_d.line_11_form_6781"]}
    r6252s = []
    for sale in f.get("installment_sales") or []:   # Form 6252 before Form 4797 and Schedule D
        r = f6252.run(sale, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        if r["required"]: r6252s.append(r)
    if r6252s:
        trace.append("form-6252")
        tot6 = lambda k: sum(r["gives_lines"].get(k, 0) for r in r6252s)
        f = {**f, "form_6252_short": tot6("schedule_d.short_term_form_6252"), "form_6252_long": tot6("schedule_d.long_term_form_6252"),
             "form_6252_4797": {"form_6252_line_4": tot6("form_4797.line_4"), "form_6252_line_10": tot6("form_4797.line_10"),
                                "form_6252_recapture": tot6("form_4797.line_13_recapture")}}
    if any(e.get("kind") == "S" and e.get("form_7203") for e in f.get("partnerships") or []):   # Form 7203 limits the K-1 losses by stock and debt basis
        pts, extra_sales, extra_disps = [], [], []
        for e in f["partnerships"]:
            if e.get("kind") == "S" and e.get("form_7203"):
                b7 = dict(e["form_7203"]); inc7 = dict(b7.get("income") or {}); los7 = dict(b7.get("losses") or {})
                for item, iline, lline in (("ordinary", "3a", "35"), ("rental_real_estate", "3b", "36"), ("other_rental", "3c", "37")):
                    v = main.dollars(e.get(item))
                    if v > 0: inc7.setdefault(iline, v)
                    elif v < 0: los7.setdefault(lline, -v)
                if main.dollars(e.get("section_179")): los7.setdefault("41", main.dollars(e.get("section_179")))
                b7.setdefault("distributions", e.get("distributions", 0))
                r7 = f7203.run({**b7, "income": inc7, "losses": los7}, Y)
                refer += r7["out_of_scope"]
                if "form-7203" not in trace: trace.append("form-7203")
                forms.setdefault("form_7203", []).append({"owner": e.get("owner", "taxpayer"), "name": e.get("name"), "lines": r7["lines"], "part_iii": r7["part_iii"]})
                g7 = r7["gives_lines"]
                nm = e.get("name", "S corporation")
                if g7["form_8949.distribution_gain"]:   # i7203 line 6: capital gain on Form 8949 (box C or F by how long the stock was held; i8949)
                    if not b7.get("stock_acquired"):
                        refer.append({"gap_id": f"{nm}_stock_acquired", "question": f"{nm}: a distribution was more than your stock basis, so the excess is a capital gain. When did you acquire the stock?"})
                    else:
                        extra_sales.append({"description": f"{nm} nondividend distribution", "date_acquired": b7["stock_acquired"],
                                            "date_sold": b7.get("distribution_date", f"{Y}-12-31"), "proceeds": g7["form_8949.distribution_gain"], "basis": 0, "reported_on": "none"})
                lr = g7["loan_repayment_gain"]
                if lr["amount"]:
                    ln7 = b7.get("loan") or {}
                    if not ln7.get("date_made"):
                        refer.append({"gap_id": f"{nm}_loan_date", "question": f"{nm}: a loan repayment is partly taxable. When did you make the loan?"})
                    elif ln7.get("kind") == "open_account":   # ordinary gain on Form 4797 (i7203 line 34)
                        extra_disps.append({"description": f"{nm} open account repayment", "kind": "open_account_repayment", "date_acquired": ln7["date_made"],
                                            "date_sold": ln7.get("repayment_date", f"{Y}-12-31"), "sales_price": lr["amount"], "cost_basis": 0})
                    else:                                   # formal note: capital gain on Form 8949 (i7203 line 34)
                        extra_sales.append({"description": f"{nm} note repayment", "date_acquired": ln7["date_made"],
                                            "date_sold": ln7.get("repayment_date", f"{Y}-12-31"), "proceeds": lr["amount"], "basis": 0, "reported_on": "none"})
                al = g7["schedule_e.allowed_losses"]
                e = {**e, **{k: -al[k] for k in ("ordinary", "rental_real_estate", "other_rental") if main.dollars(e.get(k)) < 0},
                     **({"section_179": al["section_179"]} if main.dollars(e.get("section_179")) else {}),
                     "basis_and_at_risk_cover_loss": True if e.get("amounts_at_risk_equal_basis") else e.get("basis_and_at_risk_cover_loss")}
            pts.append(e)
        f = {**f, "partnerships": pts}
        if extra_sales: f = {**f, "sales": list(f.get("sales") or []) + extra_sales}
        if extra_disps: f = {**f, "dispositions": list(f.get("dispositions") or []) + extra_disps}
    r4797 = None
    if f.get("dispositions") or any((f.get("form_6252_4797") or {}).values()):   # Form 4797 before Schedule D (line 11, line 19) and Schedule E
        bldg = {p.get("name"): p.get("building") for p in f.get("properties") or [] if p.get("building")}
        disps = []
        for x in f.get("dispositions") or []:
            b = bldg.get(x.get("activity"))
            if x.get("kind") == "1250" and x.get("depreciation") is None and b and b.get("date_sold"):
                cur, _ = schm.depreciation(b, Y, schm.load_rules(Y))   # allowed or allowable through the sale: prior years plus 2025
                x = {**x, "depreciation": main.dollars(b.get("prior_depreciation")) + cur}
            disps.append(x)
        r4797 = f4797.run({"dispositions": disps, "prior_1231_losses": f.get("prior_1231_losses"), "k1_1231": f.get("k1_1231"),
                           **(f.get("form_6252_4797") or {})}, Y)
        refer += r4797["out_of_scope"] + [x for x in r4797["open_items"] if "question" in x]
        if r4797["required"]: trace.append("form-4797")
        f = {**f, "form_4797_gain": r4797["gives_lines"]["schedule_d.line_11"],
             "unrecaptured_1250_ws_line_9": r4797["gives_lines"]["schedule_d.unrecaptured_1250_worksheet_line_9"]}
    d = None
    if "capital_gain" not in h and (f.get("form_4797_gain") or f.get("sales") or f.get("capital_gain_distributions") or f.get("short_term_carryover") or f.get("long_term_carryover")
                                    or f.get("form_6252_short") or f.get("form_6252_long") or f.get("form_6781_short") or f.get("form_6781_long")):
        d = sdm.run(f, Y); refer += d["out_of_scope"] + [x for x in d["open_items"] if "question" in x]; forms["schedule_d"] = d
        if d["gives_lines"].get("schedule_b.market_discount_interest"):   # Form 8949 code D: the ordinary part is interest (Schedule B line 1)
            inv["taxable_interest"] = inv.get("taxable_interest", 0) + d["gives_lines"]["schedule_b.market_discount_interest"]
        inv.update({"capital_gain": d["gives_lines"]["form_1040.capital_gain"]})
        h = {**h, "net_capital_gain": d["gives_lines"]["schedule_d.net_capital_gain_for_tax"]}
        trace.append("schedule-d")
    sep_by_biz, sep_covered = {}, set()
    if f.get("w2gs"):   # Form W-2G: box 1 to Schedule 1 line 8b, box 4 to Form 1040 line 25c; the winnings also cap Schedule A gambling losses
        wg = sum(main.dollars(x.get("box1")) for x in f["w2gs"]) + main.dollars(f.get("gambling_winnings"))
        f = {**f, "gambling_winnings": wg, "withholding_other": main.dollars(f.get("withholding_other")) + sum(main.dollars(x.get("box4")) for x in f["w2gs"])}
        if f.get("itemized_facts") and "gambling_winnings" not in f["itemized_facts"]:
            f = {**f, "itemized_facts": {**f["itemized_facts"], "gambling_winnings": wg}}
    biz, se_runs, sehi_by_biz, s1_facts = [], [], {}, {"other_lines": f.get("schedule_1_other_lines"), "gambling_winnings": f.get("gambling_winnings"),
                                                      "form_8814": [r["gives_lines"]["schedule_1.line_8z"] for r in r8814s],
                                                      "foreign_earned_income_exclusion": [r["lines"]["45"] for r in r2555.values()],
                                                      "housing_deduction": [r["lines"]["50"] for r in r2555.values()]}
    jobless = f.get("unemployment") or []   # Form 1099-G: box 1 to Schedule 1 line 7, box 4 to Form 1040 line 25b (2025 instructions for both)
    if jobless:
        s1_facts["unemployment"] = sum(main.dollars(x.get("box1_compensation")) for x in jobless)
    paid_1099 = sum(main.dollars(x.get("box4_withheld")) for x in jobless) + main.dollars(f.get("social_security_withheld"))   # and Form SSA-1099 box 6
    if paid_1099:
        inv["withholding_1099"] = inv.get("withholding_1099", 0) + paid_1099
    farms, amt_2l = [], 0
    for fm in f.get("farms") or []:   # Schedule F: Schedule 1 line 6, Schedule SE line 1a
        r = sfm.run(fm, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        farms.append({"facts": fm, "net": r["gives_lines"]["schedule_1.line_6"], "owner": fm.get("owner", "taxpayer"), "crp": r["gives_lines"]["schedule_se.line_1b"], "lines": r["lines"],
                      "gross": r["gives_lines"]["schedule_se.gross_farm_income"]})
    if farms:
        trace.append("schedule-f")
        s1_facts["farm_income"] = [x["net"] for x in farms]
    w11_assumed = []   # Form 8829 Line 11 Worksheet line 7d answered "yes" on the assumption that MAGI stays under the threshold
    home_sa = {"mortgage_interest_1098": 0, "real_estate_tax": 0}
    if r4797 and r4797["lines"]["18b"]:
        s1_facts["form_4797"] = r4797["lines"]["18b"]
        s1 = s1m.run(s1_facts, Y); trace.append("schedule-1")
        h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
             "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    if (f.get("schedule_1_other_lines") or f.get("gambling_winnings") or any(s1_facts["form_8814"]) or r2555 or farms or jobless) and "schedule-1" not in trace:   # lines no other skill hands over (8r, 8z from Form 8814, or referred out)
        s1 = s1m.run(s1_facts, Y); refer += s1["out_of_scope"]; trace.append("schedule-1")
        h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
             "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    k1_se = {}
    for e in f.get("partnerships") or []:   # K-1 (1065) box 14 code A joins Schedule SE line 2
        if main.dollars(e.get("se_earnings")):
            k1_se[e.get("owner", "taxpayer")] = k1_se.get(e.get("owner", "taxpayer"), 0) + main.dollars(e.get("se_earnings"))
    if f.get("businesses") or k1_se or farms:
        bs = f.get("businesses") or []
        if any(b.get("depreciation") for b in bs):   # Form 4562 line 11: active business income (without the 179 deduction) plus wages
            tentative = sum(scm.run({k: v for k, v in b.items() if k != "home"}, Y)["lines"]["29"] for b in bs)
            wages_all = main.income({**f, **inv, **h})["wages_total"]
            nb = []
            for b in bs:
                if b.get("depreciation"):
                    dep = b["depreciation"]
                    r62 = f4562.run({**dep, "business_income_limit": dep.get("business_income_limit", max(0, tentative + wages_all))}, Y)
                    refer += r62["out_of_scope"] + [x for x in r62["open_items"] if "question" in x]
                    if "form-4562" not in trace: trace.append("form-4562")
                    amt_2l += r62["gives_lines"]["form_6251.line_2l"]
                    early_notes += r62.get("notes", [])
                    if r62["required"]: forms.setdefault("form_4562", []).append({"owner": b.get("owner", "taxpayer"), "name": b.get("name"), "lines": r62["lines"], "assets": r62["assets"]})
                    b = {**b, "expenses": {**(b.get("expenses") or {}), "13": r62["gives_lines"]["schedule_c.13"]}, "form_4562_completed": True}
                nb.append(b)
            bs = nb
        for b in bs:
            r = scm.run(b, Y)
            if b.get("home"):   # Form 8829 or the simplified method takes Schedule C line 29 and gives back line 30
                it0, hm = f.get("itemized_facts") or {}, dict(b["home"])
                hm.setdefault("income_or_sales_tax", it0.get("state_income_or_sales_tax", 0))   # Line 11 Worksheet lines 1, 3 and 4 from Schedule A
                hm.setdefault("personal_property_tax", it0.get("personal_property_tax", 0))
                hm.setdefault("other_real_estate_tax", max(0, main.dollars(it0.get("real_estate_tax", 0)) - main.dollars(hm.get("real_estate_taxes"))))
                r29 = f8829.run({"filing_status": status, "schedule_c_line_29": r["lines"]["29"], "home": hm,
                                 "itemizing": b["home"].get("itemizing", bool(f.get("itemized_facts")))}, Y)
                if (r29.get("line_11_worksheet") or {}).get("path") == "7d_assumed": w11_assumed.append(status)
                refer += r29["out_of_scope"] + [x for x in r29["open_items"] if "question" in x]
                home_sa["mortgage_interest_1098"] += r29["gives_lines"]["schedule_a.mortgage_interest_business_part"]
                home_sa["real_estate_tax"] += r29["gives_lines"]["schedule_a.real_estate_tax_business_part"]
                if "form-8829" not in trace: trace.append("form-8829")
                if r29.get("method") == "form_8829": forms.setdefault("form_8829", []).append({"owner": b.get("owner", "taxpayer"), "name": b.get("name"), "lines": r29["lines"]})
                b = {**b, "line_30_from_form_8829": r29["gives_lines"]["schedule_c.line_30"]}
                r = scm.run(b, Y)
            if b.get("all_investment_at_risk") is False and r["lines"]["31"] < 0 and b.get("at_risk"):   # Form 6198 figures the line 31 loss
                r98 = f6198.run({"activity": b.get("name"), "items": {"1": r["lines"]["31"]}, **b["at_risk"]}, Y)
                refer += r98["out_of_scope"] + [x for x in r98["open_items"] if "question" in x]
                if "form-6198" not in trace: trace.append("form-6198")
                b = {**b, "line_31_from_form_6198": r98["gives_lines"]["deductible_loss"]}
                forms.setdefault("form_6198", []).append({"owner": b.get("owner", "taxpayer"), "name": b.get("name"), "lines": r98["lines"]})
                r = scm.run(b, Y)
            refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
            biz.append({"facts": b, "net": r["gives_lines"]["schedule_1.business_income"], "owner": b.get("owner", "taxpayer"), "gross": r["lines"]["7"],
                        "se_net": r["gives_lines"]["schedule_se.nonfarm_profit"], "statutory": r["lines"]["1"] if b.get("statutory_employee") else None})
            forms.setdefault("schedule_c", []).append({"owner": b.get("owner", "taxpayer"), "name": b.get("name"), "lines": r["lines"]})
        if biz: trace.append("schedule-c")
        for person in sorted({x["owner"] for x in biz} | set(k1_se) | {x["owner"] for x in farms}):
            w = f.get("social_security_wages", {}).get(person, 0); m = f.get("medicare_wages", {}).get(person, 0)
            r = sem.run({"filing_status": status, "person": person, "nonfarm_profit": sum(x["se_net"] for x in biz if x["owner"] == person) + k1_se.get(person, 0),
                         "farm_profit": sum(x["net"] for x in farms if x["owner"] == person), "crp_payments_excluded": sum(x["crp"] for x in farms if x["owner"] == person),
                         "unreported_tips_4137": r4137[person]["lines"]["10"] if person in r4137 else 0,
                         "wages_8919": r8919[person]["lines"]["10"] if person in r8919 else 0,
                         "social_security_wages": w, "medicare_wages": m, **_se_optional(f, person, biz, farms)}, Y)
            refer += r["out_of_scope"] + r["open_items"]; se_runs.append(r)
        trace.append("schedule-se")
        half = {r["person"]: r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs}
        for i, x in enumerate(biz + farms):   # Pub. 560 Deduction Worksheet for Self-Employed: before Form 7206 and Form 8995
            rp = x["facts"].get("retirement_plan")
            if not rp: continue
            o = x["owner"]
            n_se = sum(1 for y in biz + farms if y["owner"] == o) + (1 if k1_se.get(o) else 0)
            om = [r for r in se_runs if r["person"] == o and r["gives_lines"]["optional_method_used"]]
            dob = f.get(f"{o}_date_of_birth")
            rr = serm.run({**rp, "person": o, "net_profit": x["net"], "schedule_se_line_1b": x.get("crp", 0), "deductible_se_tax": half.get(o, 0),
                           "other_se_income": n_se > 1, "optional_method_used": bool(om),
                           "age_at_year_end": rp.get("age_at_year_end", (Y - int(str(dob)[:4])) if dob else None)}, Y)
            refer += rr["out_of_scope"] + [q for q in rr["open_items"] if "question" in q]
            if rr["required"]:
                sep_by_biz[i] = rr["lines"]["16"]; sep_covered.add(o)
                if "self-employed-retirement" not in trace: trace.append("self-employed-retirement")
        for i, x in enumerate(biz):
            hi = x["facts"].get("health_insurance")
            if hi:
                owner_profits = sum(max(0, y["net"]) for y in biz if y["owner"] == x["owner"])
                om = [r for r in se_runs if r["person"] == x["owner"] and r["gives_lines"]["optional_method_used"]]   # Form 7206 lines 4-5 footnote: Schedule SE line 4b
                n_se = sum(1 for y in biz + farms if y["owner"] == x["owner"]) + (1 if k1_se.get(x["owner"]) else 0)
                r = f7206.run({**hi, "net_profit": x["net"], "all_net_profits": owner_profits, "deductible_se_tax": half.get(x["owner"], 0), "retirement_contributions": sep_by_biz.get(i, 0),
                               **({"schedule_se_line_4b": om[0]["lines"]["4b"], "other_se_businesses": n_se > 1} if om else {})}, Y)
                refer += r["out_of_scope"] + [o for o in r["open_items"] if "question" in o]
                sehi_by_biz[i] = r["gives_lines"]["schedule_1.self_employed_health_insurance"]
                forms.setdefault("form_7206", []).append({"owner": x["owner"], "name": x["facts"].get("name"), "lines": r["lines"]})
        if sehi_by_biz: trace.append("form-7206")
        s1_facts = {**s1_facts, "business_income": [x["net"] for x in biz], "deductible_se_tax": list(half.values()),
                    "self_employed_health_insurance": list(sehi_by_biz.values()), "self_employed_retirement": list(sep_by_biz.values()), "other_lines": f.get("schedule_1_other_lines")}
        s1 = s1m.run(s1_facts, Y)
        refer += s1["out_of_scope"]
        if "schedule-1" not in trace: trace.append("schedule-1")
        h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
             "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    r8889, edu_adj = {}, None
    for o, v in (f.get("hsa") or {}).items():   # Form 8889 and educator expenses: before AGI, the IRA deduction and social security
        if not v: continue
        r = f8889.run({"person": o, "date_of_birth": f.get(f"{o}_date_of_birth"), "married": status in ("mfj", "mfs"), **v}, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        if r["required"]: r8889[o] = r
    if r8889: trace.append("form-8889")
    if f.get("educators"):
        edu_adj = edum.run({"filing_status": status, "educators": f["educators"]}, Y)
        if edu_adj["required"]: trace.append("education-adjustments")
        if f.get("itemized_facts"):   # 2026 Schedule A line 17k: what Schedule 1 line 11 didn't take, plus itemized-only expenses
            extra = sum(max(0, main.dollars(v.get("expenses")) - main.dollars((edu_adj.get("educators") or {}).get(o, 0))) + main.dollars(v.get("itemized_only_expenses"))
                        for o, v in f["educators"].items() if v and v.get("eligible_educator"))
            if extra:
                f = {**f, "itemized_facts": {**f["itemized_facts"], "educator_expenses_itemized": extra}}
    if r8889 or (edu_adj and edu_adj["lines"]["11"]):
        s1_facts = {**s1_facts, "hsa_deduction": [r["lines"].get("13", 0) for r in r8889.values()],
                    "hsa_taxable": [r["lines"].get("16", 0) for r in r8889.values()],
                    "educator_expenses": edu_adj["lines"]["11"] if edu_adj else 0}
        s1 = s1m.run(s1_facts, Y); refer += [x for x in s1["out_of_scope"] if x not in refer]
        if "schedule-1" not in trace: trace.append("schedule-1")
        h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
             "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    sche, r8582, magi_8582, acts = None, None, None, []
    if any(e.get("at_risk") for e in f.get("partnerships") or []):   # Form 6198 for a K-1 activity: box 1 on line 1; rental income on line 3;
        pts = []                                                       # section 179 and rental losses (boxes 2 and 3) on line 4 (i6198, lines 1, 3, 4)
        for e in f["partnerships"]:
            o_, s179_ = main.dollars(e.get("ordinary")), main.dollars(e.get("section_179"))
            rr_, or_ = main.dollars(e.get("rental_real_estate")), main.dollars(e.get("other_rental"))
            if e.get("at_risk") and (o_ < 0 or s179_ or rr_ < 0 or or_ < 0):
                r98 = f6198.run({"activity": e.get("name"), "items": {"1": o_, "3": max(0, rr_) + max(0, or_)},
                                 "item_4_parts": {"section_179": s179_, "rental_real_estate": max(0, -rr_), "other_rental": max(0, -or_)}, **e["at_risk"]}, Y)
                refer += r98["out_of_scope"] + [x for x in r98["open_items"] if "question" in x]
                if "form-6198" not in trace: trace.append("form-6198")
                basis_ok = (e.get("kind") == "S" and e.get("form_7203")) or e.get("basis_covers_loss")
                forms.setdefault("form_6198", []).append({"owner": e.get("owner", "taxpayer"), "name": e.get("name"), "lines": r98["lines"]})
                if r98["gives_lines"]["limited"]:   # at-risk limits apply before the passive limits (Form 8582)
                    al, ap = r98["allowed_by_item"], r98["allowed_by_part"]
                    e = {**e, **({"ordinary": -al.get("1", 0)} if o_ < 0 else {}), **({"section_179": ap.get("section_179", 0)} if s179_ else {}),
                         **({"rental_real_estate": -ap.get("rental_real_estate", 0)} if rr_ < 0 else {}),
                         **({"other_rental": -ap.get("other_rental", 0)} if or_ < 0 else {}), "at_risk_carryover_to_2026": r98["gives_lines"]["carryover_to_2026"]}
                e = {**e, "basis_and_at_risk_cover_loss": True if basis_ok else e.get("basis_and_at_risk_cover_loss")}
            pts.append(e)
        f = {**f, "partnerships": pts}
    r4835 = []
    for fr in f.get("farm_rentals") or []:   # Form 4835: crop-share rent, to Schedule E line 40 (a passive rental activity)
        r = f4835.run({"filing_status": status, "lived_apart_all_year": f.get("lived_apart_all_year"), **fr}, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        r4835.append(r)
    if r4835: trace.append("form-4835")
    if f.get("properties") or f.get("partnerships") or f.get("estates_trusts") or r4835:
        ef = {"filing_status": status, "lived_apart_all_year": f.get("lived_apart_all_year", f.get("lived_with_spouse") is False),
              **{k: f[k] for k in ("properties", "partnerships", "estates_trusts", "real_estate_professional") if k in f},
              "farm_rentals": r4835,
              "disposition_gains": r4797["gain_by_activity"] if r4797 else {},
              "itemizing": f.get("itemizing", bool(f.get("itemized_facts")))}
        acts = schm.activities(ef, Y)
        allowed = None
        if any(a["net"] < 0 or a["prior_unallowed"] for a in acts):
            # Form 8582 line 6: AGI from nonpassive items only, before the IRA deduction, taxable social security, the student loan
            # interest deduction and the deductible part of SE tax (none of the first three are figured yet at this point)
            full = schm.run({**ef, "passive_allowed": {a["id"]: max(0, -a["net"]) + a["prior_unallowed"] for a in acts}}, Y)
            # an entire disposition with an overall loss is nonpassive (stays in MAGI); one with an overall gain is passive, and its
            # Form 4797 gain (already in Schedule D or Schedule 1 line 4) comes out of MAGI with the rest of its passive income
            freed = {a["id"] for a in acts if a.get("entire_disposition") and a["net"] + a.get("disposition_gain", 0) - a["prior_unallowed"] < 0}
            nonpassive = full["lines"]["41"] - sum(a["net"] - a["prior_unallowed"] for a in acts if a["id"] not in freed)
            passive_gain = sum(a.get("disposition_gain", 0) for a in acts if a.get("entire_disposition") and a["id"] not in freed)
            s1m6 = s1m.run({**s1_facts, "schedule_e": nonpassive}, Y)
            rd0 = rdm.run(f, Y) if f.get("forms_1099r") else None
            g0 = rd0["gives_lines"] if rd0 else {}
            agi_np = main.income({**f, **inv, **h, "schedule_1_additional_income": s1m6["gives_lines"]["form_1040.schedule_1_additional_income"],
                                  "schedule_1_adjustments": s1m6["gives_lines"]["form_1040.schedule_1_adjustments"],
                                  **{k.split(".", 1)[1]: g0[k] for k in ("form_1040.ira_distributions", "form_1040.ira_taxable", "form_1040.pensions", "form_1040.pensions_taxable") if k in g0}})["agi"]
            magi = f8582.modified_agi(agi_np - passive_gain, deductible_se_tax=s1m6["lines"]["15"])
            magi_8582 = magi
            if any(main.dollars(v.get("basis_prior")) or main.dollars(v.get("traditional_contributions")) for v in (f.get("ira") or {}).values() if v):
                refer.append({"item": "form_8582_magi_8606", "why": "Form 8582 modified AGI with IRA basis (Form 8606) needs the 8606 taxable amounts first; this ordering isn't built."})
            r8582 = f8582.run({"filing_status": status, "lived_apart_all_year": ef["lived_apart_all_year"], "magi": magi, "activities": acts,
                               **{k: f[k] for k in ("passive_credits", "limited_partner_or_beneficiary_rental") if k in f}}, Y)
            refer += r8582["out_of_scope"]
            allowed = r8582["allowed"]
            if r8582["required"]: trace.append("form-8582")
        sche = schm.run({**ef, "passive_allowed": allowed}, Y)
        refer += sche["out_of_scope"] + [x for x in sche["open_items"] if "question" in x]
        home_sa["mortgage_interest_1098"] += sche["gives_lines"]["schedule_a.mortgage_interest_rental_part"]   # Worksheet 5-1 rental share
        home_sa["real_estate_tax"] += sche["gives_lines"]["schedule_a.real_estate_tax_rental_part"]
        trace.append("schedule-e")
        s1_facts = {**s1_facts, "schedule_e": sche["lines"]["41"]}
        s1 = s1m.run(s1_facts, Y)
        if "schedule-1" not in trace: trace.append("schedule-1")
        h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
             "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    ira = {k: v for k, v in (f.get("ira") or {}).items() if v}
    ira_ded, r8606, rd = None, {}, None
    if f.get("forms_1099r") or ira:
        route = sorted(o for o, v in ira.items() if main.dollars(v.get("basis_prior")) or main.dollars(v.get("traditional_contributions")))
        rd = rdm.run({**f, "route_8606": route}, Y) if f.get("forms_1099r") else None
        ins = rd["form_8606_inputs"] if rd else {}
        if ira:   # IRA deduction (Schedule 1 line 20), with MAGI bounded by the IRA amounts Form 8606 hasn't split yet
            g0 = rd["gives_lines"] if rd else {}
            low = main.income({**f, **inv, **h, "ira_distributions": g0.get("form_1040.ira_distributions", 0), "ira_taxable": g0.get("form_1040.ira_taxable", 0),
                               "pensions": g0.get("form_1040.pensions", 0), "pensions_taxable": g0.get("form_1040.pensions_taxable", 0)})["agi"]
            pending = sum(v["distributions"] + v["conversions"] + v["roth_distributions"] for v in ins.values())
            half_by = {r["person"]: r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs}
            wages = {"taxpayer": f.get("wages_taxpayer", f.get("wages_w2", 0)) if status == "mfj" else f.get("wages_w2", 0), "spouse": f.get("wages_spouse", 0)}
            ppl = {}
            for o, v in ira.items():
                comp = v.get("compensation")
                if comp is None:
                    comp = main.dollars(wages.get(o, 0)) + max(0, sum(x["net"] for x in biz if x["owner"] == o) + k1_se.get(o, 0)) - half_by.get(o, 0) \
                           - sum(v_ for i_, v_ in sep_by_biz.items() if (biz + farms)[i_]["owner"] == o)   # Pub. 590-A: less Schedule 1 lines 15 and 16
                ppl[o] = {**({"covered_by_workplace_plan": True} if o in sep_covered else {}),"date_of_birth": v.get("date_of_birth", f.get(f"{o}_date_of_birth")), "compensation": comp,
                          **{k: v[k] for k in ("covered_by_workplace_plan", "traditional_contributions", "roth_contributions", "deduct_less") if k in v},
                          **({"prior_excess": v["prior_excess_traditional"]} if "prior_excess_traditional" in v else {})}
            ira_ded = irad.run({"filing_status": status, "lived_with_spouse": f.get("lived_with_spouse"), "people": ppl, "magi_low": low, "magi_high": low + pending,
                                "magi_addbacks": f.get("ira_magi_addbacks"), "social_security_benefits": bool(f.get("social_security_benefits")),
                                "worksheet_1_1": {o: {"basis_prior": ira.get(o, {}).get("basis_prior"), "value_dec31": ira.get(o, {}).get("traditional_value_dec31"),
                                                      "distributions": i8["distributions"], "conversions": i8["conversions"]} for o, i8 in ins.items() if i8["distributions"] or i8["conversions"]}}, Y)
            refer += ira_ded["out_of_scope"] + [x for x in ira_ded["open_items"] if "question" in x]
            if ira_ded["required"] or any(p["nondeductible"] for p in ira_ded["people"].values()): trace.append("ira-deduction")
        for o in sorted(set(ins) | set(ira)):
            v, i8 = ira.get(o, {}), ins.get(o, {})
            facts8 = {"person": o, "nondeductible_contributions": ira_ded["people"].get(o, {}).get("nondeductible", 0) if ira_ded else 0,
                      **{k: v[k] for k in ("contributions_made_2026", "basis_prior", "traditional_value_dec31", "roth_basis_contributions",
                                           "roth_basis_conversions", "first_home_expenses", "prior_first_home") if k in v}, **i8,
                      **({"worksheet_1_1": ira_ded["worksheet_1_1"][o]} if ira_ded and o in ira_ded["worksheet_1_1"] else {})}
            r = f8606.run(facts8, Y)
            if r["required"]:
                refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]; r8606[o] = r
        if r8606: trace.append("form-8606")
        if rd and ins:
            rd = rdm.run({**f, "route_8606": route, "form_8606": {o: r8606[o]["lines"] if o in r8606 else {"15c": ins[o]["distributions"], "18": ins[o]["conversions"]} for o in ins}}, Y)
        if ira_ded and ira_ded["lines"]["20"]:
            s1_facts = {**s1_facts, "ira_deduction": ira_ded["lines"]["20"]}
            s1 = s1m.run(s1_facts, Y); refer += [x for x in s1["out_of_scope"] if x not in refer]
            if "schedule-1" not in trace: trace.append("schedule-1")
            h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
                 "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    if rd:
        refer += rd["out_of_scope"] + [x for x in rd["open_items"] if "question" in x]
        gl = rd["gives_lines"]
        inv.update({k.split(".", 1)[1]: gl[k] for k in ("form_1040.ira_distributions", "form_1040.ira_taxable", "form_1040.pensions", "form_1040.pensions_taxable")})
        inv["withholding_1099"] = inv.get("withholding_1099", 0) + gl["form_1040.withholding_1099r"]
        trace.append("retirement-distributions")
    r8915 = []
    for v in f.get("disaster_distributions") or []:   # Form 8915-F: 1040 lines 4a/5a get the gross, 4b/5b the spread taxable amount
        r = f8915f.run(v, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        if not r["required"]: continue
        r8915.append(r); g = r["gives_lines"]
        if r["lines"].get("7"):
            refer.append({"item": f"8915f_{r['person']}_line_7", "why": "Part of the distributions isn't a qualified disaster distribution (Form 8915-F line 7); give it as an ordinary 1099-R."})
        L8 = r["lines"]
        inv["ira_distributions"] = inv.get("ira_distributions", 0) + L8.get("3a", 0) + L8.get("4a", 0)
        inv["ira_taxable"] = inv.get("ira_taxable", 0) + g["form_1040.ira_taxable_8915f"]
        inv["pensions"] = inv.get("pensions", 0) + L8.get("2a", 0)
        inv["pensions_taxable"] = inv.get("pensions_taxable", 0) + g["form_1040.pensions_taxable_8915f"]
        inv["withholding_1099"] = inv.get("withholding_1099", 0) + main.dollars(v.get("withholding"))
    if r8915: trace.append("form-8915-f")
    if f.get("social_security_benefits"):
        pre = main.income({**f, **inv, **h})
        ss = ssb.run({"filing_status": status, "lived_with_spouse": f.get("lived_with_spouse"), "net_benefits": f["social_security_benefits"],
                      "other_income": pre["total_income"], "tax_exempt_interest": pre["tax_exempt_interest"],
                      "worksheet_adjustments": h.get("schedule_1_adjustments", 0), "lump_sum_prior_year": f.get("ss_lump_sum_prior_year")}, Y)
        refer += ss["out_of_scope"] + [x for x in ss["open_items"] if "question" in x]
        inv.update({"social_security": ss["gives_lines"]["form_1040.social_security"], "social_security_taxable": ss["gives_lines"]["form_1040.social_security_taxable"]})
        trace.append("social-security-benefits")
    if f.get("student_loan_interest"):   # after social security: the SS worksheet leaves out Schedule 1 line 21
        pre = main.income({**f, **inv, **h})
        edu_adj = edum.run({"filing_status": status, "educators": f.get("educators"), "student_loan_interest": f["student_loan_interest"],
                            "claimed_as_dependent": f.get("taxpayer_claimed_as_dependent"), "foreign_or_pr_exclusion": bool(f.get("foreign_exclusions")),
                            "total_income": pre["total_income"],
                            "schedule_1_other_adjustments": main.dollars(h.get("schedule_1_adjustments", 0)) - (edu_adj["lines"]["11"] if edu_adj else 0)}, Y)
        refer += edu_adj["out_of_scope"]
        if edu_adj["required"] and "education-adjustments" not in trace: trace.append("education-adjustments")
        if edu_adj["lines"]["21"]:
            s1_facts = {**s1_facts, "student_loan_interest": edu_adj["lines"]["21"], "educator_expenses": edu_adj["lines"]["11"]}
            s1 = s1m.run(s1_facts, Y)
            if "schedule-1" not in trace: trace.append("schedule-1")
            h = {**h, "schedule_1_additional_income": s1["gives_lines"]["form_1040.schedule_1_additional_income"],
                 "schedule_1_adjustments": s1["gives_lines"]["form_1040.schedule_1_adjustments"]}
    dep = dpm.run(f, Y); refer += dep["out_of_scope"] + [x for x in dep["open_items"] if "question" in x]
    dg = dep["gives_lines"]
    if f.get("dependents"): trace.append("dependents")
    if status == "hoh" and not dg["household.has_hoh_qualifying_person"] and not f.get("hoh_qualifying_person_confirmed"):
        refer.append({"gap_id": "hoh_qualifying_person", "question": "Head of household needs a qualifying person who lived with you more than half the year (or a dependent parent). Who is it?"})
    _sep = {r["person"] for r in se_runs if r["required"]}
    # EIC Worksheet B line 3: a statutory employee's Schedule C line 1 is earned income (not its net profit)
    stat = sum(x["statutory"] for x in biz if x.get("statutory") is not None)
    se_net = (sum(r["gives_lines"]["earned_income.self_employment"] for r in se_runs if r["required"])
              + sum(x["net"] for x in biz + farms if x["owner"] not in _sep and x.get("statutory") is None) + sum(v for o, v in k1_se.items() if o not in _sep) + stat)
    wages_1z = main.income({**f, **inv, **h})["wages_total"]
    earned = {"taxpayer": f.get("earned_income_taxpayer", f.get("wages_w2", 0) if status != "mfj" else f.get("wages_taxpayer", f.get("wages_w2", 0))),
              "spouse": f.get("earned_income_spouse", f.get("wages_spouse", 0))}
    se_people = {r["person"]: r for r in se_runs if r["required"]}
    for x in biz:
        if x.get("statutory") is not None: earned[x["owner"]] = earned.get(x["owner"], 0) + x["statutory"]
        elif x["owner"] not in se_people: earned[x["owner"]] = earned.get(x["owner"], 0) + x["net"]
    for o, v in k1_se.items():
        if o not in se_people: earned[o] = earned.get(o, 0) + v
    for x in farms:
        if x["owner"] not in se_people: earned[x["owner"]] = earned.get(x["owner"], 0) + x["net"]
    for o, r in se_people.items():   # EIC Worksheet B line 1e: Schedule SE line 3 + line 4b - line 13
        earned[o] = earned.get(o, 0) + r["gives_lines"]["earned_income.self_employment"]
    care_facts = {"filing_status": status, "qualifying_persons": dg["form_2441.qualifying_persons"], **f.get("child_care", {}),
                  "earned_income_taxpayer": earned["taxpayer"], "earned_income_spouse": earned["spouse"],
                  "mfs_lived_apart_last_6_months": f.get("mfs_lived_apart_last_6_months")}
    if f.get("child_care"):
        pre_care = f2441.run({**care_facts, "agi": 0, "tax_line_18": 0}, Y)
        if pre_care["gives_lines"]["form_1040.dependent_care_benefits"]:
            inv["dependent_care_benefits"] = pre_care["gives_lines"]["form_1040.dependent_care_benefits"]
    adopt, magi3 = f.get("adoption"), None
    if adopt and any(main.dollars(ch.get("w2_box12_t")) for ch in adopt.get("children", [])):   # Form 8839 Part III before AGI
        box12t = sum(main.dollars(ch.get("w2_box12_t")) for ch in adopt["children"])
        magi3 = main.income({**f, **inv, **h, "adoption_benefits": box12t})["agi"] + sum(main.dollars(x) for x in (f.get("foreign_exclusions") or {}).values())
        p3 = f8839.run({**adopt, "filing_status": status, "magi_part_iii": magi3, "children": adopt["children"]}, Y)
        inv["adoption_benefits"] = p3["gives_lines"]["form_1040.adoption_benefits"]
    inc = main.income({**f, **inv, **h})
    trace.append("form-1040.income")
    if w11_assumed:   # 7d: MAGI (SALT worksheet line 4: AGI plus excluded foreign income) with $40,000 on line 8 must be at or below the threshold
        thr = f8829.load_rules(Y)["line_11_worksheet"]["magi_threshold"]["by_filing_status"][status]
        if inc["agi"] + main.dollars(f.get("itemized_facts", {}).get("excluded_foreign_income")) > thr:
            refer.append({"item": "form_8829_line_11_iteration", "why": "Form 8829 Line 11 Worksheet: modified AGI is over the SALT threshold, so the Iteration Instructions apply; the pipeline doesn't run them yet (give salt_overall_limit)."})
    senior = 0
    if "additional_deductions_schedule_1a" not in h:
        one_a = s1a.run({"filing_status": status, "agi": inc["agi"], "taxpayer_dob": f.get("taxpayer_date_of_birth"), "spouse_dob": f.get("spouse_date_of_birth"),
                         **{k: f[k] for k in ("qualified_tips", "tips_occupation_listed", "qualified_overtime", "car_loan_interest", "magi_addbacks") if k in f}}, Y)
        refer += one_a["out_of_scope"] + [x for x in one_a["open_items"] if "question" in x]
        h = {**h, "additional_deductions_schedule_1a": one_a["gives_lines"]["form_1040.additional_deductions_schedule_1a"]}
        senior = one_a["lines"]["37"]
        if one_a["required"]: trace.append("schedule-1a")
    dep_facts = {}
    if f.get("claimed_as_dependent", f.get("taxpayer_claimed_as_dependent")):   # Standard Deduction Worksheet for Dependents, line 1: earned income
        se_half = {r["person"]: r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs}
        own = lambda x: x.get("owner", "taxpayer") == "taxpayer"
        dep_facts = {"claimed_as_dependent": True, "earned_income": f["earned_income"] if "earned_income" in f else max(0,
                     inc["wages_total"] + main.dollars(f.get("scholarship_grants")) + sum(x.get("se_net", x["net"]) for x in biz + farms if own(x))
                     + k1_se.get("taxpayer", 0) - se_half.get("taxpayer", 0))}
    sd = fsd.run({**f, "filing_status": status, **dep_facts}, Y)
    refer += sd["out_of_scope"]
    std, must = sd["gives_lines"]["household.standard_deduction"], sd["gives_lines"]["household.must_itemize"]
    if f.get("casualties"):   # Form 4684: line 18 to Schedule A line 15; a net qualified disaster loss to line 16 or onto the standard deduction
        r84 = f4684.run({"casualties": f["casualties"], "agi": inc["agi"]}, Y)
        refer += r84["out_of_scope"] + [x for x in r84["open_items"] if "question" in x]; trace.append("form-4684")
        g84 = r84["gives_lines"]
        forms["form_4684"] = {"lines": r84["lines"], "forms": r84["forms"]}
        std += g84["form_1040.standard_deduction_increase"]
        if g84["schedule_a.line_15"] or g84["schedule_a.line_16_net_qualified_disaster_loss"]:
            f = {**f, "itemized_facts": {**(f.get("itemized_facts") or {}), "casualty_loss_from_form_4684": g84["schedule_a.line_15"],
                                         "net_qualified_disaster_loss": g84["schedule_a.line_16_net_qualified_disaster_loss"]}}
    ftc_items = [{"source": "1099-INT", "payer": i.get("payer"), "foreign_tax": i.get("box6_foreign_tax")} for i in f.get("interest", []) if i.get("box6_foreign_tax")] + \
                [{"source": "1099-DIV", "payer": x.get("payer"), "foreign_tax": x.get("box7_foreign_tax")} for x in f.get("dividends", []) if x.get("box7_foreign_tax")] + \
                list(f.get("other_foreign_taxes", [])) + \
                [{"source": "foreign wages", "country": x.get("country"), "foreign_tax": x.get("foreign_tax"), "passive": False} for x in f.get("foreign_wages", [])] + \
                [{"source": "treaty re-sourced", "country": t.get("country"), "foreign_tax": x.get("foreign_tax"), "passive": False}
                 for t in f.get("treaty_resourced_income", []) for x in t.get("items", [])] + \
                [{"source": "residence country tax on U.S. income", "country": w.get("country"), "foreign_tax": w.get("residence_tax_on_us_income"), "passive": False}
                 for w in f.get("citizen_resident_credit", [])]
    if f.get("deduct_foreign_tax_on_schedule_a") and f.get("itemized_facts"):
        it = dict(f["itemized_facts"]); it["other_taxes"] = main.dollars(it.get("other_taxes", 0)) + sum(main.dollars(i["foreign_tax"]) for i in ftc_items)
        f = {**f, "itemized_facts": it}
    item, sa_taxes, sa_lines = None, 0, {}
    r4952 = None
    if f.get("itemized_facts") and f.get("investment_interest"):   # Form 4952 limits Schedule A line 9 to net investment income
        ii = f["investment_interest"]
        r4952 = f4952.run({"investment_income": ii.get("investment_income", inc["taxable_interest"] + inc["ordinary_dividends"]),
                           "qualified_dividends": ii.get("qualified_dividends", inc["qualified_dividends"]),
                           "net_gain_investment_property": ii.get("net_gain_investment_property", max(0, inc["capital_gain"])),
                           "net_capital_gain_investment_property": ii.get("net_capital_gain_investment_property", max(0, h.get("net_capital_gain", 0))),
                           **{k: ii[k] for k in ("investment_interest_paid", "prior_carryover", "election_4g", "investment_expenses", "royalty_or_business_interest") if k in ii}}, Y)
        refer += r4952["out_of_scope"]
        if r4952["required"]: trace.append("form-4952"); forms["form_4952"] = r4952["lines"]
        f = {**f, "itemized_facts": {**f["itemized_facts"], "investment_interest": r4952["gives_lines"]["schedule_a.investment_interest"], "form_4952_completed": True}}
    if f.get("itemized_facts") and f.get("noncash_gifts"):   # Form 8283 values each noncash gift for Schedule A line 12
        r83 = f8283.run({"noncash_gifts": f["noncash_gifts"]}, Y)
        refer += r83["out_of_scope"] + [x for x in r83["open_items"] if "question" in x]
        if r83["required"]: trace.append("form-8283"); forms["form_8283"] = {"items": r83["items"], "section_a": r83["section_a"], "section_b": r83["section_b"]}
        g83 = r83["gives_lines"]
        it = dict(f["itemized_facts"])
        for k in ("charitable_noncash", "charitable_capital_gain_50", "charitable_noncash_other_orgs", "charitable_capital_gain_other_orgs"):
            if g83[f"schedule_a.{k}"]:
                it[k] = main.dollars(it.get(k, 0)) + g83[f"schedule_a.{k}"]
        f = {**f, "itemized_facts": {**it, "form_8283_completed": g83["schedule_a.form_8283_completed"]}}
    if f.get("itemized_facts") and any(home_sa.values()):   # the business part of home interest and taxes moved to Form 8829
        it = dict(f["itemized_facts"])
        for k, v in home_sa.items():
            it[k] = main.dollars(it.get(k, 0)) - v
        f = {**f, "itemized_facts": it}
    if f.get("itemized_facts"):
        a = sa.run({"filing_status": status, "adjusted_gross_income": inc["agi"],
                    "additional_deductions_schedule_1a": h.get("additional_deductions_schedule_1a", 0),
                    "business_income_deduction": h.get("business_income_deduction", 0), **f["itemized_facts"]}, Y)
        refer += a["out_of_scope"]; item = a["gives_lines"]["schedule_a.total_itemized_deductions"]; sa_taxes = a["lines"].get("7", 0); sa_lines = a["values"]
        trace.append("schedule-a")
    ni_rule, nonitem, from_itemized = fsd.load_rules(Y).get("charitable_nonitemizer"), 0, False
    if ni_rule:   # 2026 on: Form 1040 line 12f, cash gifts to public charities for people who don't itemize
        cash = f.get("nonitemizer_charitable_cash")
        from_itemized = cash is None and (f.get("itemized_facts") or {}).get("charitable_cash") is not None
        if from_itemized:
            cash = f["itemized_facts"]["charitable_cash"]
        nonitem = min(main.dollars(cash), ni_rule["cap"]["mfj" if status == "mfj" else "other"])
    if ni_rule and item is not None and not must and not f.get("elect_to_itemize", False) and item <= std + nonitem:
        ded, which = std, "standard"   # itemizing would lose line 12f, so compare against both together
    else:
        ded, which = main.choose_deduction(std, item, must, f.get("elect_to_itemize", False))
    if which != "standard":
        nonitem = 0
    elif nonitem and from_itemized:
        early_notes.append("Line 12f uses your cash gifts to charity. Gifts to donor-advised funds or supporting organizations (509(a)(3)) don't count; give nonitemizer_charitable_cash if part of the total doesn't qualify.")
    ded_for_qbi = (a["worksheets"]["total_before_overall_limit"] if which == "itemized" and a["worksheets"].get("overall_limit_reduction") else ded)
    qbi_e = sche["gives_lines"]["form_8995.qbi_items"] if sche else []
    if (biz or qbi_e or farms) and "business_income_deduction" not in fx.get("handed_over", {}):
        half_by = {r["person"]: r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs}
        rows = [{"name": x["facts"].get("name", ""), "net_profit": 0 if x["facts"].get("qbi_eligible") is False else x["net"], "self_employed_health_insurance": sehi_by_biz.get(i, 0), "retirement_contributions": sep_by_biz.get(i, 0),
                 "materially_participates": x["facts"].get("materially_participates")} for i, x in enumerate(biz)]
        if farms:   # each farm is a QBI row, carrying its share of the owner's deductible SE tax (by profit)
            from decimal import Decimal as _Df
            base_f = lambda o: sum(max(0, y["net"]) for y in biz + farms if y["owner"] == o)
            for x in farms:
                b_ = base_f(x["owner"])
                rows.append({"name": x["facts"].get("name", "farm"), "net_profit": x["net"], "self_employed_health_insurance": 0, "retirement_contributions": sep_by_biz.get(len(biz) + farms.index(x), 0),
                             "materially_participates": x["facts"].get("materially_participates"),
                             "deductible_se_tax": main.dollars(_Df(half_by.get(x["owner"], 0)) * max(0, x["net"]) / b_) if b_ else 0})
            for x, r in zip(biz, rows):
                b_ = base_f(x["owner"])
                r["deductible_se_tax"] = main.dollars(_Df(half_by.get(x["owner"], 0)) * max(0, x["net"]) / b_) if b_ else 0
        owner = {e.get("name"): e for e in f.get("partnerships") or []}
        if qbi_e:   # each row carries its share of the deductible SE tax: per person, by Schedule C profit and K-1 SE earnings
            base = lambda o: sum(max(0, x["net"]) for x in biz if x["owner"] == o) + k1_se.get(o, 0)
            from decimal import Decimal as _Dq
            share = lambda o, amt: main.dollars(_Dq(half_by.get(o, 0)) * amt / base(o)) if base(o) else 0
            for x, r in zip(biz, rows):
                r["deductible_se_tax"] = share(x["owner"], max(0, x["net"]))
            for q_ in qbi_e:
                e = owner.get(q_["name"], {})
                rows.append({"name": q_["name"], "net_profit": q_["net_profit"], "self_employed_health_insurance": 0, "materially_participates": e.get("materially_participates"),
                             "deductible_se_tax": share(e.get("owner", "taxpayer"), main.dollars(e.get("se_earnings"))) if e else 0})
        qf = {"filing_status": status, "taxable_income_before_qbi": inc["agi"] - ded_for_qbi - nonitem - main.dollars(h.get("additional_deductions_schedule_1a", 0)),
              "net_capital_gain_plus_qualified_dividends": inc["qualified_dividends"] + h.get("net_capital_gain", 0),
              "businesses": rows, "deductible_se_tax": sum(half_by.values()), "reit_dividends": f.get("reit_dividends", 0)}
        if qf["taxable_income_before_qbi"] > f8995.load_rules(Y)["threshold"]["by_filing_status"][status]:   # above the threshold: Form 8995-A
            src = [x["facts"] for x in biz] + [x["facts"] for x in farms] + [owner.get(q_["name"], {}) for q_ in qbi_e] if qbi_e else [x["facts"] for x in biz] + [x["facts"] for x in farms]
            qf["businesses"] = [{**r, **{k: s_[k] for k in ("w2_wages", "ubia", "specified_service", "aggregated", "cooperative_patron") if k in s_}} for r, s_ in zip(rows, src)]
            q = f8995a.run(qf, Y); trace.append("form-8995-a")
            forms["form_8995_a"] = {"lines": q["lines"], "businesses": q["businesses"]}
            refer += q["out_of_scope"] + [x for x in q["open_items"] if "question" in x]
        else:
            patrons = [x["facts"] for x in biz + farms if x["facts"].get("cooperative_patron")]
            if patrons and any(main.dollars(p_.get("w2_wages")) for p_ in patrons):   # Form 8995-A Schedule D patron reduction
                refer.append({"item": "cooperative_patron", "why": "Patron of an agricultural or horticultural cooperative with W-2 wages: the Form 8995-A Schedule D reduction is not built."})
            elif patrons:
                early_notes.append("Cooperative patron: file Form 8995-A with Schedule D. With no W-2 wages the patron reduction is 0 (the lesser of 9% of the qualified business income from cooperative payments or 50% of the W-2 wages), so the deduction is the same as on Form 8995.")
            q = f8995.run(qf, Y); trace.append("form-8995")
            refer += q["out_of_scope"]
            forms["form_8995"] = {"lines": q["lines"], "line_1": q["line_1"]}
        h = {**h, "business_income_deduction": q["gives_lines"]["form_1040.business_income_deduction"]}
        if ded_for_qbi != ded:   # 2026 itemized deduction limit (Schedule A line 18) uses the QBI deduction: run Schedule A again with it
            a = sa.run({"filing_status": status, "adjusted_gross_income": inc["agi"],
                        "additional_deductions_schedule_1a": h.get("additional_deductions_schedule_1a", 0),
                        "business_income_deduction": h["business_income_deduction"], **f["itemized_facts"]}, Y)
            item = ded = a["gives_lines"]["schedule_a.total_itemized_deductions"]; sa_taxes = a["lines"].get("7", 0); sa_lines = a["values"]
    ti = main.taxable_income(inc["agi"], ded, h.get("business_income_deduction", 0), h.get("additional_deductions_schedule_1a", 0), nonitem)
    sdl = ({"15": d["gives_lines"]["schedule_d.line_15"], "16": d["gives_lines"]["schedule_d.line_16"], "18": d["gives_lines"]["schedule_d.line_18"],
            "19": d["gives_lines"]["schedule_d.line_19"]} if d and d["required"] else None)
    t = tc.run({"filing_status": status, "taxable_income": ti["taxable_income"], "schedule_d": sdl,
                **({"form_4952": r4952["gives_lines"]["tax_computation.form_4952"]} if r4952 and which == "itemized" else {}),
                "qualified_dividends": inc["qualified_dividends"], "net_capital_gain": h.get("net_capital_gain", 0), **f.get("tax_flags", {}),
                **({"foreign_earned_income_tax_worksheet": feitw} if feitw else {})}, Y)
    sdtw = (t.get("worksheets") or {}).get("schedule_d_tax_worksheet")
    refer += t["out_of_scope"]
    r8615 = None
    if not f.get("kiddie_tax") and f.get("claimed_as_dependent", f.get("taxpayer_claimed_as_dependent")) and f.get("taxpayer_date_of_birth"):
        # Form 8615 Who Must File: a dependent's unearned income over the threshold may be taxed at the parent's rate
        c8615 = f8615.load_rules(Y)
        unearned = inc["total_income"] - inc["wages_total"] - sum(max(0, x.get("se_net", x["net"])) for x in biz + farms if x.get("owner", "taxpayer") == "taxpayer")
        if unearned > c8615["threshold"]["value"] and status != "mfj":
            age8615 = f8615.age_at_end(f["taxpayer_date_of_birth"], Y)
            screen = {"date_of_birth": f["taxpayer_date_of_birth"], **{k: f[k] for k in ("earned_income_over_half_support", "full_time_student", "no_parent_alive") if k in f}}
            if age8615 >= c8615["age"]["under"] and age8615 < c8615["age"]["student_under"] and "earned_income_over_half_support" not in f:
                refer.append({"gap_id": "8615_support", "question": f"Your unearned income ({unearned:,}) is over {c8615['threshold']['value']:,}. Was your earned income (pay for work) more than half "
                              "of your own support this year? If not, part of it may be taxed at your parent's rate (Form 8615)."})
            else:
                applies, why = f8615.must_file(screen, Y, c8615)
                if applies:
                    refer.append({"gap_id": "8615_parent", "question": f"Form 8615 applies ({why}): unearned income of {unearned:,} is over {c8615['threshold']['value']:,}. "
                                  "What are your parent's filing status and taxable income (Form 1040 line 15)? Taxman figures the tax at the parent's rate (kiddie_tax facts)."})
    if f.get("kiddie_tax"):   # the child's return: Form 8615 taxes net unearned income over $2,700 at the parent's rate
        kt = f["kiddie_tax"]
        tcr = tc.load_rules(Y)
        taxfn = lambda ti_, qd_, g_, st_: tc.gains_worksheet(ti_, qd_, g_, st_, tcr)[25] if (qd_ or g_) else tc.tax_on(ti_, st_, tcr)
        child = {"date_of_birth": f.get("taxpayer_date_of_birth"), "filing_status": status, "agi": inc["agi"], "total_income": inc["total_income"],
                 "earned_income": inc["wages_total"] + sum(max(0, x["net"]) for x in biz), "early_withdrawal_penalty": f.get("early_withdrawal_penalty"),
                 "taxable_income": ti["taxable_income"], "qualified_dividends": inc["qualified_dividends"], "net_capital_gain": h.get("net_capital_gain", 0),
                 "itemizes": which == "itemized", "standard_deduction": std, **(kt.get("child") or {})}
        if d and d["required"] and (d["gives_lines"].get("schedule_d.line_18") or d["gives_lines"].get("schedule_d.line_19")):
            child["has_28_or_1250_gain"] = True
        r8615 = f8615.run({"child": child, "parent": kt["parent"], **{k: kt[k] for k in ("other_children_line_5", "other_children_qualified_dividends",
                                                                                           "other_children_net_capital_gain") if k in kt}}, Y, taxfn)
        refer += r8615["out_of_scope"] + [x for x in r8615["open_items"] if "question" in x]
        if r8615["required"]: trace.append("form-8615")
        if r8615.get("applies"):
            t = {**t, "gives_lines": {**t["gives_lines"], "form_1040.tax": r8615["gives_lines"]["form_1040.tax"]}}
    tax_8814 = sum(r["lines"]["15"] for r in r8814s)
    tax_before_j = t["gives_lines"]["form_1040.tax"]
    rj = None
    if f.get("schedule_j"):   # income averaging: Schedule J line 23 replaces the tax when it is lower
        tcargs = {"filing_status": status, "schedule_d": sdl, "qualified_dividends": inc["qualified_dividends"], "net_capital_gain": h.get("net_capital_gain", 0),
                  **f.get("tax_flags", {}), **({"foreign_earned_income_tax_worksheet": feitw} if feitw else {})}
        def taxfn(ti_, gain_reduction=0, unrecaptured_1250_reduction=0):   # Schedule J line 4: the elected gain comes out of the 2025 gain
            a = dict(tcargs)
            if gain_reduction:
                a["net_capital_gain"] = max(0, main.dollars(a["net_capital_gain"]) - gain_reduction)
                if a["schedule_d"]:
                    a["schedule_d"] = {**a["schedule_d"], "15": main.dollars(a["schedule_d"]["15"]) - gain_reduction, "16": main.dollars(a["schedule_d"]["16"]) - gain_reduction,
                                       "19": max(0, main.dollars(a["schedule_d"]["19"]) - unrecaptured_1250_reduction)}
            return tc.run({**a, "taxable_income": ti_}, Y)["gives_lines"]["form_1040.tax"]
        farm_ti = sum(x["net"] for x in farms) + sum(max(0, r["net"]) for r in r4835)
        rj = sjm.run({"taxable_income": ti["taxable_income"], "regular_tax": tax_before_j, "farm_taxable_income": f["schedule_j"].get("farm_taxable_income", farm_ti),
                      "total_net_capital_gain": max(0, main.dollars(h.get("net_capital_gain", 0))), **f["schedule_j"]}, Y, taxfn)
        refer += rj["out_of_scope"] + [x for x in rj["open_items"] if "question" in x]
        if rj.get("use_schedule_j"):
            trace.append("schedule-j")
            t = {**t, "gives_lines": {**t["gives_lines"], "form_1040.tax": rj["lines"]["23"]}}
    if tax_8814:   # Form 8814 line 15 is included in Form 1040 line 16 (box 1)
        t = {**t, "gives_lines": {**t["gives_lines"], "form_1040.tax": t["gives_lines"]["form_1040.tax"] + tax_8814}}
    amt_ii = None
    if r4952 and which == "itemized":   # Form 6251 line 2c: a second Form 4952 for the AMT (i6251 line 2c)
        ii = f["investment_interest"]
        pab = main.dollars(f.get("private_activity_bond_interest"))
        r4952a = f4952.run({"investment_income": ii.get("investment_income", inc["taxable_interest"] + inc["ordinary_dividends"]) + pab,
                            "qualified_dividends": ii.get("qualified_dividends", inc["qualified_dividends"]),
                            "net_gain_investment_property": ii.get("net_gain_investment_property", max(0, inc["capital_gain"])),
                            "net_capital_gain_investment_property": ii.get("net_capital_gain_investment_property", max(0, h.get("net_capital_gain", 0))),
                            "prior_carryover": ii.get("amt_prior_carryover", ii.get("prior_carryover")),
                            **{k: ii[k] for k in ("investment_interest_paid", "election_4g", "investment_expenses", "royalty_or_business_interest") if k in ii}}, Y)
        amt_ii = {"regular_line_8": r4952["lines"]["8"], "amt_line_8": r4952a["lines"]["8"]}
    amt_items = f.get("amt_items") or {}
    amt = f6251.run({"filing_status": status, "agi": inc["agi"], "total_deductions": ti["deductions_total"],
                     **({"investment_interest": amt_ii} if amt_ii else {}), "depreciation_adjustment_2l": amt_2l,
                     "nol_deduction": -main.dollars((f.get("schedule_1_other_lines") or {}).get("8a")),
                     **{k: amt_items[k] for k in ("depletion", "atnol_carryover", "k1_estate_trust_box12a", "atnol_excepted_losses") if k in amt_items},
                     "senior_deduction": senior, "itemized": which == "itemized",
                     "schedule_a_taxes": sa_taxes, "standard_deduction": std, "taxable_income": ti["taxable_income"],
                     "qdcg_line4": inc["qualified_dividends"] + max(0, h.get("net_capital_gain", 0)),
                     "qdcg_line5": max(0, ti["taxable_income"] - inc["qualified_dividends"] - max(0, h.get("net_capital_gain", 0))),
                     "regular_tax": tax_before_j + tax_8814,   # Form 6251 line 10: tax figured without Schedule J
                     **({"schedule_d_tax_worksheet": {k: sdtw[k] for k in (10, 13, 14, 21)}, "schedule_d_line_19": sdl["19"] if sdl else 0} if sdtw else {}),
                     **{k: f[k] for k in ("iso_bargain_element", "private_activity_bond_interest") if k in f},
                     **({"form_2555": True, "foreign_earned_income_tax_worksheet": {**feitw, **{k: v for k, v in ((t.get("worksheets") or {}).get("foreign_earned_income_tax_worksheet") or {}).items() if k.startswith(("qdcg_", "sdtw_"))}}} if feitw else {})}, Y)
    refer += amt["out_of_scope"]; trace.append("form-6251")
    if amt["required"]: forms["form_6251"] = amt["lines"]
    ptc = None
    if f.get("marketplace"):
        mk = f["marketplace"]
        magi_8962 = inc["agi"] + inc["tax_exempt_interest"] + max(0, inc.get("social_security", 0) - inc.get("social_security_taxable", 0))
        ptc = f8962.run({**mk, "filing_status": status, "magi": magi_8962,
                         "tax_family_size": mk.get("tax_family_size", (2 if status == "mfj" else 1) + len(dg["form_1040.dependents"])),
                         "can_be_claimed_as_dependent": f.get("taxpayer_claimed_as_dependent")}, Y)
        refer += ptc["out_of_scope"] + [x for x in ptc["open_items"] if "question" in x]
        trace.append("form-8962")
    mw = f.get("medicare_wages")
    admt = f8959.run({"filing_status": status, "medicare_wages": sum(mw.values()) if isinstance(mw, dict) else mw,
                      "wages_box1": inc["wages_total"], "w2_earners": 2 if (status == "mfj" and f.get("wages_spouse")) else (1 if inc["wages_total"] else 0),
                      "medicare_tax_withheld": f.get("medicare_tax_withheld"),
                      "se_income": [r["gives_lines"]["schedule_se.net_earnings"] for r in se_runs],
                      "rrta_compensation": f.get("rrta_compensation"),
                      "form_4137_line_6": sum(r["gives_lines"]["form_8959.line_2"] for r in r4137.values()),
                      "form_8919_line_6": sum(r["gives_lines"]["form_8959.line_3"] for r in r8919.values())}, Y)
    refer += admt["out_of_scope"] + [x for x in admt["open_items"] if "question" in x]
    if admt["required"]: trace.append("form-8959")
    sit = 0
    if which == "itemized" and sa_lines.get("salt_total") and not f["itemized_facts"].get("sales_tax_election"):
        from decimal import Decimal as _D
        sit = main.dollars(_D(sa_lines["salt_allowed"]) * _D(sa_lines["salt_income_or_sales"]) / _D(sa_lines["salt_total"]))   # income-tax share of the capped SALT deduction
    niit = f8960.run({"filing_status": status, "agi": inc["agi"], "taxable_interest": inc["taxable_interest"], "ordinary_dividends": inc["ordinary_dividends"],
                      "capital_gain": inc["capital_gain"], "schedule_e": sche["gives_lines"]["form_8960.line_4a_schedule_e"] if sche else 0,
                      "schedule_e_nonpassive_business": sche["gives_lines"]["form_8960.line_4b_nonpassive_business"] if sche else 0, "businesses": [{"name": x["facts"].get("name"), "net": x["net"], "materially_participates": x["facts"].get("materially_participates")} for x in biz + farms],
                      "state_income_tax_deducted": sit, "schedule_1_line_4": r4797["lines"]["18b"] if r4797 else 0,
                      "annuities_subject_to_niit": any(str(r.get("box7_code", r.get("distribution_code", ""))).upper().find("D") >= 0 for r in f.get("forms_1099r", [])),
                      "rental_royalty_farm_k1": f.get("rental_royalty_farm_k1"), "investment_interest_deducted": sa_lines.get("investment_interest", 0) if which == "itemized" else 0,
                      "form_2555": [{"line_42": r["lines"]["42"], "line_44_allocable": main.dollars(r["lines"]["44"] * r["lines"]["42"] / r["lines"]["43"]) if r["lines"]["43"] else 0} for r in r2555.values()] or f.get("form_2555"),
                      "form_8814_line_12": sum(r["gives_lines"]["form_8960.line_12_net_investment_income"] for r in r8814s)}, Y)
    refer += niit["out_of_scope"] + [x for x in niit["open_items"] if "question" in x]
    if niit["required"]: trace.append("form-8960")
    r5329 = {}
    owners = set(ira) | (set(rd["early_distributions"]) if rd else set()) | set(r8889)
    for o in sorted(owners):
        v = ira.get(o, {})
        early = [e for e in (rd["early_distributions"].get(o, []) if rd else [])]
        pf = [x for x in (rd["per_form"] if rd else []) if x["owner"] == o]
        trad = {}
        if ira_ded and (ira_ded["people"].get(o, {}).get("excess") or main.dollars(v.get("prior_excess_traditional"))):
            trad = {"excess_2025": ira_ded["people"].get(o, {}).get("excess", 0), "prior_excess": v.get("prior_excess_traditional"),
                    "unused_limit": max(0, ira_ded["people"].get(o, {}).get("limit", 0) - main.dollars(v.get("traditional_contributions"))),
                    "distributions_included_in_income": sum(x["taxable"] for x in pf if x["kind"] == "ira" and not set(x["codes"]) & set("QTJ")),
                    "prior_excess_withdrawn": v.get("prior_excess_withdrawn"), "value_dec31": v.get("traditional_value_dec31")}
        roth = {}
        if main.dollars(v.get("roth_contributions")) or main.dollars(v.get("prior_excess_roth")):
            conv_income = sum(r["lines"].get("18", 0) for r in r8606.values()) + sum(x["taxable"] for x in (rd["per_form"] if rd else []) if x["kind"] == "pension" and "rollover" in x["exceptions"])
            roth = {"contributions": v.get("roth_contributions"), "base_limit": (ira_ded["people"].get(o, {}).get("limit") if ira_ded else None),
                    "other_ira_contributions": v.get("traditional_contributions"),
                    "magi": inc["agi"] - conv_income + (ira_ded["lines"]["20"] if ira_ded else 0) + sum(main.dollars(x) for x in (f.get("ira_magi_addbacks") or {}).values()),
                    "prior_excess": v.get("prior_excess_roth"), "distributions": sum(x["gross"] for x in pf if set(x["codes"]) & set("QTJ") and "rollover" not in x["exceptions"]),
                    "value_dec31": v.get("roth_value_dec31")}
        hsa = {}
        if o in r8889 and (r8889[o]["excess_contribution"] or main.dollars((f.get("hsa") or {}).get(o, {}).get("prior_excess"))):
            H, hv = r8889[o]["lines"], f["hsa"][o]
            hsa = {"prior_excess": hv.get("prior_excess"), "shortfall": max(0, H.get("12", 0) - H.get("2", 0)), "taxable_distributions": H.get("16", 0),
                   "excess_2025": r8889[o]["excess_contribution"], "value_dec31": hv.get("value_dec31")}
        if not (early or trad or roth or hsa): continue
        r = f5329.run({"person": o, "filing_status": status, "lived_with_spouse": f.get("lived_with_spouse"), "early": early, "traditional": trad, "roth": roth, "hsa": hsa,
                       "other_parts": (f.get("form_5329_other_parts") or {}).get(o)}, Y)
        refer += r["out_of_scope"] + [x for x in r["open_items"] if "question" in x]
        if r["tax"] or r["required"]: r5329[o] = r
    if any(r["required"] for r in r5329.values()): trace.append("form-5329")
    rh = None
    if f.get("household_employees"):
        rh = shm.run({"employees": f["household_employees"], **{k: f[k] for k in ("quarter_2024_over_1000", "all_futa_wages_state_taxable") if k in f},
                      "states": f.get("household_states"), "has_ein": f.get("household_ein", True)}, Y)
        refer += rh["out_of_scope"] + [x for x in rh["open_items"] if "question" in x]
        if rh["required"]: trace.append("schedule-h")
    cv_facts = None
    if f.get("clean_vehicles"):   # Form 8936: a dealer-transferred credit you don't qualify for is repaid on Schedule 2 line 1b or 1c
        cv_facts = {"filing_status": status, "filing_status_2024": f.get("filing_status_2024"), "vehicles": f["clean_vehicles"],
                    "magi_2025": inc["agi"] + sum(main.dollars(x) for x in (f.get("foreign_exclusions") or {}).values()),
                    "magi_2024": f.get("prior_year_magi", (f.get("prior_year") or {}).get("agi")), "claimed_as_dependent": f.get("taxpayer_claimed_as_dependent")}
        cv0 = f8936.run({**cv_facts, "tax_line_18": 0}, Y)
    s2 = s2m.run({"additional_tax_on_iras": [r["tax"] for r in r5329.values()],
                  "clean_vehicle_credit_repayment": cv0["gives_lines"]["schedule_2.line_1b"] if cv_facts else 0,
                  "previously_owned_clean_vehicle_credit_repayment": cv0["gives_lines"]["schedule_2.line_1c"] if cv_facts else 0,
                  "household_employment_taxes": rh["gives_lines"]["schedule_2.household_employment_taxes"] if rh else 0,
                  "unreported_tips_tax": [r["gives_lines"]["schedule_2.line_5"] for r in r4137.values()],
                  "uncollected_wage_tax": [r["gives_lines"]["schedule_2.line_6"] for r in r8919.values()],
                  "hsa_additional_tax": [r["lines"].get("17b", 0) for r in r8889.values()],
                  "form_5329_not_required": bool(r5329) and not any(r["required"] for r in r5329.values()),
                  "self_employment_tax": [r["gives_lines"]["schedule_2.self_employment_tax"] for r in se_runs],
                  "additional_medicare_tax": admt["gives_lines"]["schedule_2.additional_medicare_tax"],
                  "net_investment_income_tax": niit["gives_lines"]["schedule_2.net_investment_income_tax"],
                  "excess_aptc_repayment": ptc["gives_lines"]["schedule_2.excess_aptc_repayment"] if ptc else 0,
                  "alternative_minimum_tax": amt["gives_lines"]["schedule_2.alternative_minimum_tax"], "amt_screened": True}, Y)
    refer += s2["out_of_scope"] + s2["open_items"]
    if s2["required"]: trace.append("schedule-2")
    h = {**h, "schedule_2_additional_tax": s2["gives_lines"]["form_1040.schedule_2_tax"], "other_taxes": s2["gives_lines"]["form_1040.other_taxes"]}
    line18 = t["gives_lines"]["form_1040.tax"] + h["schedule_2_additional_tax"]
    ftc = ftcm.run({"filing_status": status, "items": ftc_items, "all_foreign_income_passive": f.get("all_foreign_income_passive"),
                    "holding_period_met": f.get("foreign_tax_holding_period_met"), "deduct_on_schedule_a": f.get("deduct_foreign_tax_on_schedule_a"),
                    "form_1040_line_16": t["gives_lines"]["form_1040.tax"], "schedule_2_line_1z": 0,
                    "use_form_1116": f.get("use_form_1116"), "carryover_in": bool(f.get("foreign_tax_carryovers"))}, Y)
    refer += ftc["out_of_scope"] + [x for x in ftc["open_items"] if "question" in x]
    if ftc["required"]: trace.append("foreign-tax-credit")
    ftc_credit = ftc["gives_lines"]["schedule_3.foreign_tax_credit"]
    if ftc.get("method") == "form_1116":
        passive = [{"country": "RIC" if x.get("ric", True) else x.get("country"), "gross_income": x.get("foreign_source_income"),
                    "qualified_dividends_and_cgd": x.get("foreign_qualified_dividends_and_cgd", 0), "foreign_tax": x.get("box7_foreign_tax")}
                   for x in f.get("dividends", []) if x.get("box7_foreign_tax")] + \
                  [{"country": x.get("country", "RIC"), "gross_income": x.get("foreign_source_income", x.get("box1_interest")), "foreign_tax": x.get("box6_foreign_tax")}
                   for x in f.get("interest", []) if x.get("box6_foreign_tax")]
        cats = {"passive": {"items": passive}}
        for x in f.get("other_foreign_taxes", []):
            cats.setdefault(x.get("category", "passive"), {"items": []})["items"].append(x)
        if f.get("foreign_wages"):
            cats["general"] = {"employee_compensation": True, "items": f["foreign_wages"]}
        gross_all = (inc["wages_total"] + inc["taxable_interest"] + inc["ordinary_dividends"] + max(0, inc["capital_gain"]) + inc.get("ira_taxable", 0)
                     + inc.get("pensions_taxable", 0) + inc.get("social_security_taxable", 0) + max(0, h.get("schedule_1_additional_income", 0)))
        r16 = f1116.run({"filing_status": status, "categories": cats, "itemized": which == "itemized", "standard_deduction": std,
                         "gross_income_all_sources": gross_all, "form_1040_line_11b": inc["agi"], "form_1040_line_14": ti["deductions_total"],
                         "schedule_1a_line_37": senior, "schedule_1a_other_deductions": main.dollars(h.get("additional_deductions_schedule_1a", 0)) - senior,
                         "qbi_deduction": h.get("business_income_deduction", 0), "form_1040_line_16": t["gives_lines"]["form_1040.tax"],
                         "schedule_2_line_1z": 0, "qdcg_worksheet": (t.get("worksheets") or {}).get("gains_worksheet"),
                         "interest_expense": f.get("interest_expense", 0), "prior_carryover": f.get("foreign_tax_carryover", 0),
                         "carryovers": f.get("foreign_tax_carryovers"), "treaty_resourced": f.get("treaty_resourced_income"), "citizen_resident_credit": f.get("citizen_resident_credit"),
                         "form_2555": {o: r["lines"] | (f.get("form_2555_ftc") or {}).get(o, {}) for o, r in r2555.items()} or None}, Y)
        refer += r16["out_of_scope"] + [x for x in r16["open_items"] if "question" in x]
        trace.append("form-1116")
        ftc_credit = r16["gives_lines"]["schedule_3.foreign_tax_credit"]
    care = f2441.run({**care_facts, "agi": inc["agi"], "tax_line_18": line18, "schedule_3_line_1": ftc_credit}, Y) if f.get("child_care") else None
    if care:
        refer += care["out_of_scope"] + [x for x in care["open_items"] if "question" in x]; trace.append("form-2441")
        forms["form_2441"] = care["lines"]
    care_credit = care["gives_lines"]["schedule_3.child_care_credit"] if care else 0
    sr = srm.run({"filing_status": status, "lived_apart_all_year": f.get("lived_apart_all_year", f.get("lived_with_spouse") is False),
                  "agi": inc["agi"], "tax_line_18": line18, "schedule_3_lines_1_2_6l": ftc_credit + care_credit,
                  "nontaxable_social_security": max(0, inc.get("social_security", 0) - inc.get("social_security_taxable", 0)),
                  "other_nontaxable_pensions": f.get("other_nontaxable_pensions"),
                  "people": {o: {"date_of_birth": f.get(f"{o}_date_of_birth"), **(f.get("schedule_r") or {}).get(o, {})}
                             for o in (("taxpayer", "spouse") if status == "mfj" else ("taxpayer",))}}, Y)
    refer += sr["out_of_scope"] + [x for x in sr["open_items"] if "question" in x]
    if sr["required"]: trace.append("schedule-r")
    elderly = sr["gives_lines"]["schedule_3.elderly_disabled_credit"]
    g8862 = {}
    if f.get("prior_disallowance"):
        r62 = f8862.run({"filing_status": status, "prior_disallowance": f["prior_disallowance"], **f.get("form_8862_answers", {})}, Y)
        refer += r62["out_of_scope"] + [x for x in r62["open_items"] if "question" in x]
        if r62["required"]: trace.append("form-8862"); forms["form_8862"] = r62["lines"]
        for cr in r62["status"]:
            g8862[cr] = {"prior_disallowance": True, "form_8862_allowed": r62["allowed"][cr], "form_8862_reason": r62["not_allowed_because"].get(cr)}
        g8862["_blocked_eic"] = r62["blocked_eic_children"]; g8862["_blocked_ctc"] = r62["blocked_ctc_dependents"]
        g8862["_blocked_students"] = r62["blocked_students"]
    edu = None
    if f.get("students"):
        edu = f8863.run({**{k: f[k] for k in ("students", "taxpayer_claimed_as_dependent", "nonresident_alien", "foreign_income_exclusion", "taxpayer_date_of_birth",
                                               "parent_alive_end_of_year", "earned_income_less_than_half_of_support", "taxpayer_full_time_student",
                                               "aotc_prior_disallowance", "education_savings_distributions", "taxpayer_has_valid_ssn", "spouse_has_valid_ssn") if k in f},
                         "filing_status": status, "magi": inc["agi"], "tax_line_18": line18, "schedule_3_lines_1_2_6d_6l": ftc_credit + care_credit + elderly,
                         **({"aotc_prior_disallowance": True, "form_8862_allowed": g8862["aotc"]["form_8862_allowed"],
                             "form_8862_blocked_students": g8862["_blocked_students"]} if "aotc" in g8862 else {})}, Y)
        refer += edu["out_of_scope"] + [x for x in edu["open_items"] if "question" in x]
        if edu["required"]: trace.append("form-8863")
    edu_credit = edu["gives_lines"]["schedule_3.education_credits"] if edu else 0
    saver = None
    if f.get("retirement_savers"):
        saver = f8880.run({"filing_status": status, "agi": inc["agi"], "tax_line_18": line18, "people": f["retirement_savers"],
                           "schedule_3_lines_1_3_6d_6l": ftc_credit + care_credit + edu_credit + elderly}, Y)
        refer += saver["out_of_scope"] + [x for x in saver["open_items"] if "question" in x]
        if saver["required"]: trace.append("form-8880"); forms["form_8880"] = saver["lines"]
    saver_credit = saver["gives_lines"]["schedule_3.retirement_savings_credit"] if saver else 0
    sch3_1_4 = ftc_credit + care_credit + edu_credit + saver_credit
    energy = None
    e_facts = {k: f[k] for k in ("clean_energy", "home_improvements") if f.get(k)}
    cf_prior = f.get(f"residential_clean_energy_carryforward_{Y - 1}") or 0   # last year's Form 5695 line 16
    if Y >= 2026 and cf_prior:
        e_facts["carryforward_from_prior_year"] = cf_prior
    if e_facts:
        e_facts.update({"tax_line_18": line18, "schedule_3_lines_1_4_6d_6l": sch3_1_4 + elderly, "carryforward_from_2024": f.get("residential_clean_energy_carryforward_2024", 0)})
        energy = f5695.run({**e_facts, "form_1040_line_19": 0}, Y)   # first pass: Part II (line 5b) doesn't depend on the child tax credit
    line_5b = energy["gives_lines"]["schedule_3.energy_efficient_home_improvement_credit"] if energy else 0
    r8936, line_6f, line_6m = None, 0, 0
    if cv_facts:   # after Schedule 3 lines 1-4, 5b and 6d; before the child tax credit (Credit Limit Worksheet A subtracts 6f and 6m)
        r8936 = f8936.run({**cv_facts, "tax_line_18": line18, "schedule_3": {"1": ftc_credit, "2": care_credit, "3": edu_credit, "4": saver_credit,
                                                                           "5b": line_5b, "6d": elderly}}, Y)
        refer += r8936["out_of_scope"] + [x for x in r8936["open_items"] if "question" in x]
        if r8936["required"]: trace.append("form-8936")
        line_6f, line_6m = r8936["gives_lines"]["schedule_3.line_6f"], r8936["gives_lines"]["schedule_3.line_6m"]
    if g8862.get("_blocked_eic") or g8862.get("_blocked_ctc"):
        kid_names = {k.get("name") for k in f.get("form_8862_answers", {}).get("ctc_children", [])}
        ctc_out = sum(1 for n in g8862["_blocked_ctc"] if n in kid_names)
        dg = {**dg, "eic.qualifying_children_with_ssn": max(0, dg["eic.qualifying_children_with_ssn"] - len(g8862["_blocked_eic"])),
              "schedule_8812.ctc_children": max(0, dg["schedule_8812.ctc_children"] - ctc_out),
              "schedule_8812.other_dependents": max(0, dg["schedule_8812.other_dependents"] - (len(g8862["_blocked_ctc"]) - ctc_out))}
    blocked_eic = set(g8862.get("_blocked_eic") or [])
    eic_kids = [{"name": d.get("name") or " ".join(x for x in (d.get("first_name"), d.get("last_name")) if x),
                 "year_of_birth": str(d.get("date_of_birth") or "")[:4], "relationship": d.get("relationship"),
                 "months": d.get("months_lived_with_you"), "student": bool(d.get("full_time_student")),
                 "disabled": bool(d.get("permanently_disabled")), "age": pr["age_at_year_end"]}
                for d, pr in zip(f.get("dependents") or [], dep["people"])
                if pr["eic_qualifying_child"] and pr["eic_child_has_valid_ssn"] and pr["name"] not in blocked_eic]
    earned_total = inc["wages_total"] + se_net
    inv_income = inc["taxable_interest"] + inc["tax_exempt_interest"] + inc["ordinary_dividends"] + max(0, inc["capital_gain"])
    eic = eicm.run({"filing_status": status, "agi": inc["agi"], "earned_income": earned_total, "investment_income": inv_income,
                    "qualifying_children_with_ssn": dg["eic.qualifying_children_with_ssn"], "taxpayer_dob": f.get("taxpayer_date_of_birth"),
                    "spouse_dob": f.get("spouse_date_of_birth"), "taxpayer_has_valid_ssn": f.get("taxpayer_has_valid_ssn", True),
                    "spouse_has_valid_ssn": f.get("spouse_has_valid_ssn", True), "mfs_lived_apart_last_6_months": f.get("mfs_lived_apart_last_6_months"),
                    "prior_disallowance": f.get("prior_eic_disallowance"), "claimable_as_qualifying_child_of_another": f.get("claimable_as_qualifying_child_of_another"),
                    "form_2555": bool(r2555),
                    **g8862.get("eic", {})}, Y)
    refer += eic["out_of_scope"]
    if eic["eligible"]: trace.append("earned-income-credit")
    ctc = s8812.run({"filing_status": status, "agi": inc["agi"], "ctc_children": dg["schedule_8812.ctc_children"],
                     "other_dependents": dg["schedule_8812.other_dependents"], "tax_line_18": line18,
                     "schedule_3_credits_before_ctc": sch3_1_4 + line_5b + elderly + line_6f + line_6m, "earned_income": earned_total,
                     "worksheet_b_credits": bool(energy and energy["lines"]["13"] and (dg["schedule_8812.ctc_children"] or dg["schedule_8812.other_dependents"])),
                     "ss_medicare_withheld": f.get("ss_medicare_withheld", 0), "schedule_1_line_15": sum(r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs),
                     "eic": eic["gives_lines"]["form_1040.earned_income_credit"], "form_2555": bool(r2555), **g8862.get("ctc", {})}, Y)
    refer += ctc["out_of_scope"]
    if ctc["required"]: trace.append("schedule-8812")
    a8839 = None
    if adopt:   # after the child tax credit; before Form 5695 Part I, whose limit subtracts Schedule 3 line 6c
        magi = inc["agi"] + sum(main.dollars(x) for x in (f.get("foreign_exclusions") or {}).values())
        a8839 = f8839.run({**adopt, "filing_status": status, "magi": magi, "magi_part_iii": magi3 or magi,
                           "tax_line_18": line18, "credits_before_adoption": ctc["gives_lines"]["form_1040.child_credits"] + sch3_1_4 + line_5b + elderly + line_6f + line_6m}, Y)
        refer += a8839["out_of_scope"] + [x for x in a8839["open_items"] if "question" in x]
        if a8839["required"]: trace.append("form-8839")
    adoption_credit = a8839["gives_lines"]["schedule_3.adoption_credit"] if a8839 else 0
    line_5a = 0
    if energy:
        energy = f5695.run({**e_facts, "form_1040_line_19": ctc["gives_lines"]["form_1040.child_credits"], "schedule_3_lines_6c_6f_6g_6h_6m": adoption_credit + line_6f + line_6m}, Y)   # Part I limit is after the child tax credit
        refer += energy["out_of_scope"] + [x for x in energy["open_items"] if "question" in x]
        if energy["required"]: trace.append("form-5695")
        line_5a = energy["gives_lines"]["schedule_3.residential_clean_energy_credit"]
        line_5b = energy["gives_lines"]["schedule_3.energy_efficient_home_improvement_credit"]
    r8911 = None
    if f.get("refueling_property"):   # after every Schedule 3 credit it counts (line 6b) and the child tax credit
        r8911 = f8911.run({"properties": f["refueling_property"], "k1_credit": f.get("k1_refueling_credit"),
                           "form_1040_line_16": t["gives_lines"]["form_1040.tax"], "schedule_2_line_1z": s2["lines"]["1z"],
                           "foreign_tax_credit": ftc_credit,
                           "other_credits": ctc["gives_lines"]["form_1040.child_credits"] + care_credit + edu_credit + saver_credit + line_5a + line_5b + adoption_credit + elderly + line_6f + line_6m,
                           "tentative_minimum_tax": amt["lines"].get("9", 0)}, Y)
        refer += r8911["out_of_scope"] + [x for x in r8911["open_items"] if "question" in x]
        if r8911["required"]: trace.append("form-8911")
    r3800, gbc, r8835 = None, 0, None
    c3800 = {"1y": r8936["gives_lines"]["form_3800.line_1y"] if r8936 else 0, "1s": r8911["gives_lines"]["form_3800.line_1s"] if r8911 else 0}
    if f.get("renewable_facilities") or f.get("k1_renewable_credit"):   # Form 8835: Form 3800 lines 1f and 4e
        k1r = f.get("k1_renewable_credit") or {}
        r8835 = f8835.run({"facilities": f.get("renewable_facilities"), "k1_credit_4e": k1r.get("4e"), "k1_credit_1f": k1r.get("1f")}, Y)
        refer += r8835["out_of_scope"] + [x for x in r8835["open_items"] if "question" in x]
        if r8835["required"]: trace.append("form-8835")
        c3800.update({"1f": r8835["gives_lines"]["form_3800.line_1f"], "4e": r8835["gives_lines"]["form_3800.line_4e"]})
    pcr = list(f.get("passive_credits") or []) + (r8835["gives_lines"]["form_8582_cr.credits"] if r8835 else [])
    r8582cr, pas3800 = None, None
    if pcr:   # Form 8582-CR: passive activity credits limited before Form 3800 (lines 2-3 and 32-33)
        tcr_args = {"filing_status": status, "schedule_d": sdl, "qualified_dividends": inc["qualified_dividends"], "net_capital_gain": h.get("net_capital_gain", 0),
                    **f.get("tax_flags", {}), **({"foreign_earned_income_tax_worksheet": feitw} if feitw else {})}
        taxfn_cr = lambda ti_: tc.run({**tcr_args, "taxable_income": ti_}, Y)["gives_lines"]["form_1040.tax"]
        npi = r8582["lines"]["3"] if r8582 else sum(a["net"] for a in acts)
        magi_cr = magi_8582 if magi_8582 is not None else f8582.modified_agi(
            inc["agi"], taxable_social_security=inc.get("social_security_taxable", 0), ira_deduction=ira_ded["lines"]["20"] if ira_ded else 0,
            deductible_se_tax=sum(r["gives_lines"]["schedule_1.deductible_se_tax"] for r in se_runs),
            student_loan_interest=edu_adj["lines"]["21"] if edu_adj else 0)
        r8582cr = f8582cr.run({"filing_status": status, "lived_apart_all_year": f.get("lived_apart_all_year", f.get("lived_with_spouse") is False),
                               "credits": pcr, "net_passive_income": max(0, npi), "taxable_income": ti["taxable_income"], "magi": magi_cr,
                               "form_8582_line_9": (r8582["lines"].get("9", 0) if r8582 else 0),
                               "specified_lines": f3800.load_rules(Y)["specified_lines"]["value"]}, Y, taxfn_cr)
        refer += r8582cr["out_of_scope"]
        trace.append("form-8582-cr")
        g = r8582cr["gives_lines"]
        pas3800 = {"line_2": g["form_3800.line_2"], "line_3": g["form_3800.line_3"], "line_32": g["form_3800.line_32"], "line_33": g["form_3800.line_33"],
                   "allowed_items": g["form_3800.passive_allowed_items"]}
    if any(c3800.values()) or f.get("gbc_carryforwards") or pas3800:   # Form 3800 Part II: after every other nonrefundable credit (line 10b), to Schedule 3 line 6a
        r3800 = f3800.run({"credits": c3800, "passive": pas3800, "carryforwards": f.get("gbc_carryforwards"), "carryback_room_2024": f.get("gbc_carryback_room_2024"), "regular_tax": t["gives_lines"]["form_1040.tax"] + s2["lines"]["1z"],
                           "alternative_minimum_tax": amt["lines"].get("11", 0), "foreign_tax_credit": ftc_credit,
                           "other_credits": ctc["gives_lines"]["form_1040.child_credits"] + care_credit + edu_credit + saver_credit + line_5a + line_5b
                                            + adoption_credit + elderly + line_6f + line_6m + (r8911["gives_lines"]["schedule_3.alternative_fuel_refueling_credit"] if r8911 else 0),
                           "tentative_minimum_tax": amt["lines"].get("9", 0)}, Y)
        refer += r3800["out_of_scope"]
        trace.append("form-3800")
        gbc = r3800["gives_lines"]["schedule_3.line_6a"]
    s3 = s3m.run({"foreign_tax_credit": ftc_credit, "general_business_credit": gbc, "child_care_credit": care_credit, "education_credits": edu_credit,
                  "retirement_savings_credit": saver_credit, "residential_clean_energy_credit": line_5a,
                  "energy_efficient_home_improvement_credit": line_5b, "adoption_credit": adoption_credit, "elderly_disabled_credit": elderly,
                  "clean_vehicle_credit": line_6f, "previously_owned_clean_vehicle_credit": line_6m,
                  "alternative_fuel_refueling_credit": r8911["gives_lines"]["schedule_3.alternative_fuel_refueling_credit"] if r8911 else 0,
                  "net_premium_tax_credit": ptc["gives_lines"]["schedule_3.net_premium_tax_credit"] if ptc else 0,
                  "extension_payment": f.get("extension_payment", 0), "withholding_by_employer": f.get("withholding_by_employer"),
                  "other_lines": f.get("schedule_3_other_lines")}, Y)
    refer += s3["out_of_scope"]
    if s3["required"]: trace.append("schedule-3")
    h = {**h, "child_credits": ctc["gives_lines"]["form_1040.child_credits"], "additional_child_credit": ctc["gives_lines"]["form_1040.additional_child_credit"],
         "schedule_3_credits": s3["gives_lines"]["form_1040.schedule_3_credits"], "schedule_3_payments": s3["gives_lines"]["form_1040.schedule_3_payments"],
         "earned_income_credit": eic["gives_lines"]["form_1040.earned_income_credit"],
         "american_opportunity_credit": edu["gives_lines"]["form_1040.american_opportunity_credit"] if edu else 0,
         "refundable_adoption_credit": a8839["gives_lines"]["form_1040.refundable_adoption_credit"] if a8839 else 0}
    r1062 = None
    if f.get("farmland_sales") and Y >= 2026:   # Form 1062: section 1062 installments on the farmland gain (2026 on)
        targs = {"filing_status": status, "schedule_d": sdl, "qualified_dividends": inc["qualified_dividends"], **f.get("tax_flags", {}),
                 **({"form_4952": r4952["gives_lines"]["tax_computation.form_4952"]} if r4952 and which == "itemized" else {}),
                 **({"foreign_earned_income_tax_worksheet": feitw} if feitw else {})}
        def tax_without(ti_, removed):   # line 9: the gain comes out of taxable income and out of net capital gain
            sd_ = {k: (v - removed if k in ("15", "16") else v) for k, v in (sdl or {}).items()} or None
            return tc.run({**targs, "schedule_d": sd_, "taxable_income": ti_, "net_capital_gain": max(0, h.get("net_capital_gain", 0) - removed)}, Y)["gives_lines"]["form_1040.tax"]
        l1 = s3["lines"]
        r1062 = f1062.run({"farmland_sales": f["farmland_sales"], "taxable_income": ti["taxable_income"], "tax": t["gives_lines"]["form_1040.tax"],
                           "additions": s2["lines"]["1z"],
                           "credits": {"4a": l1.get("1", 0), "4b": max(0, l1.get("8", 0) - l1.get("1", 0) - l1.get("6a", 0) - l1.get("6b", 0)),
                                       "4c": l1.get("6a", 0), "4d": h["child_credits"]}}, Y, tax_without)
        refer += r1062["out_of_scope"] + [x for x in r1062["open_items"] if "question" in x]
        if r1062["required"]:
            trace.append("form-1062"); forms["form_1062"] = {"lines": r1062["lines"], "schedules_a": r1062["schedules_a"]}
            h = {**h, "schedule_3_payments": h["schedule_3_payments"] + r1062["gives_lines"]["schedule_3.line_13e"],
                 "form_1062_installment": r1062["gives_lines"]["form_1040.line_24b"]}
            early_notes += r1062["notes"]
    # Form 1040 line 26: 2025 estimated payments, including a 2024 overpayment applied to 2025
    est_total = main.dollars(f.get("estimated_payments")) if f.get("estimated_payments") is not None else (
        sum(main.dollars(p["amount"]) for p in f.get("estimated_tax_payments") or []) + main.dollars(f.get("prior_year_overpayment_applied")))
    if Y >= 2026:   # Schedule 3-A (2026): federal public benefit = refundable credits (lines 27a-30) over total tax less Schedule 2 line 20
        refundables = h["earned_income_credit"] + h["additional_child_credit"] + h["american_opportunity_credit"] + h["refundable_adoption_credit"]
        if refundables:
            pre = main.totals({**f, **h, "tax": t["gives_lines"]["form_1040.tax"]})
            s3a = {"2": refundables, "3": pre["total_tax"], "4": main.dollars(f.get("schedule_2_line_20"))}
            s3a["5"] = s3a["3"] - s3a["4"]
            s3a["6"] = max(0, s3a["2"] - s3a["5"])
            if s3a["6"]:
                want = f.get("want_federal_public_benefit", True)
                elig = f.get("citizen_national_or_qualified_alien")
                if elig is None and want:
                    early_notes.append("Schedule 3-A: the refunded part of your refundable credits ({:,}) is a federal public benefit; it's allowed because you "
                                       "(or your spouse) are taken to be a U.S. citizen, U.S. national or qualified alien (line 8). Say if that's not so.".format(s3a["6"]))
                s3a["8"] = s3a["6"] if (not want or elig is False) else 0
                forms["schedule_3a"] = s3a
                if s3a["8"]:
                    h = {**h, "schedule_3a_line_32b": s3a["8"]}
    tot = main.totals({**f, **h, "withholding_1099": inv.get("withholding_1099", 0),
                       "estimated_payments": est_total + (sche["gives_lines"]["form_1040.estimated_tax_from_trust"] if sche else 0), "tax": t["gives_lines"]["form_1040.tax"],
                       "withholding_other": main.dollars(f.get("withholding_other", 0)) + admt["gives_lines"]["form_1040.additional_medicare_withholding"]})
    trace += ["filing-status-dependents", "tax-computation", "form-1040.totals"]
    r2210, notes = None, list(early_notes)
    py = f.get("prior_year") or {}
    pay_facts = {**f, **h, "withholding_1099": inv.get("withholding_1099", 0), "tax": t["gives_lines"]["form_1040.tax"],
                 "estimated_payments": est_total + (sche["gives_lines"]["form_1040.estimated_tax_from_trust"] if sche else 0),
                 "withholding_other": main.dollars(f.get("withholding_other", 0)) + admt["gives_lines"]["form_1040.additional_medicare_withholding"]}
    # Form 2210, line 2: Schedule 2 lines 4, 8 (tax on distributions only), 9 (see the household-employment rule), 11, 12, 17c;
    # line 3: refundable credits; line 6: Form 1040 line 25d plus Schedule 3 line 11
    dist_tax = sum(r["lines"].get("4", 0) for r in r5329.values()) + (s2["lines"]["8"] if s2["lines"].get("8_no_form_5329") else 0)
    other_2210 = s2["lines"]["4"] + dist_tax + s2["lines"]["11"] + s2["lines"]["12"] + s2["lines"].get("17c", 0)
    if s2["lines"]["9"] and (tot["withholding_total"] > 0 or f.get("household_tax_needed_estimates")):
        other_2210 += s2["lines"]["9"]
    refundable = (h["earned_income_credit"] + h["additional_child_credit"] + h["american_opportunity_credit"] + h["refundable_adoption_credit"]
                  + s3["lines"]["9"])
    withheld = tot["withholding_total"] + s3["lines"]["11"]
    est = [{"date": f"{Y}-04-15", "amount": f["prior_year_overpayment_applied"]}] if f.get("prior_year_overpayment_applied") else []
    est += list(f.get("estimated_tax_payments") or [])
    if (py.get("tax") is not None or py.get("no_liability")) and (f.get("estimated_tax_payments") is not None or tot["amount_owed"] > 0):
        owed = max(0, tot["total_tax"] - tot["payments_total"])
        ai, ai_fn = None, None
        if f.get("annualized_income"):   # Schedule AI: the period amounts come from the person; deductions and the tax function from the return
            ai = {**f["annualized_income"], "standard_deduction": std, "itemizing": which == "itemized"}
            need = []
            if (biz or farms) and not ai.get("qbi_from_se") and not any("qbi_deduction" in p_ for p_ in ai.get("periods", [])):
                if qbi_e or sehi_by_biz or "form-8995-a" in trace:
                    need.append("the qualified business income deduction for each period")
                else:
                    ai["qbi_from_se"] = True
            if (tot["tax_after_credits"] < t["gives_lines"]["form_1040.tax"] + s2["lines"].get("3", 0) or refundable) and not any("credits" in p_ for p_ in ai.get("periods", [])):
                need.append("the credits for each period (figured on the annualized income)")
            if other_2210 - s2["lines"]["4"] and not any("other_taxes" in p_ for p_ in ai.get("periods", [])):
                need.append("the other taxes for each period")
            if need:
                refer.append({"gap_id": "schedule_ai_periods", "question": "For the annualized income method (Form 2210 Schedule AI), give " + "; ".join(need) + "."})
                ai = None
            else:
                tcr2 = tc.load_rules(Y)
                ai_fn = lambda ti_: tc.tax_on(ti_, status, tcr2)
        r2210 = f2210.run({"filing_status": status, "tax_after_credits": tot["tax_after_credits"], "other_taxes": other_2210,
                           "refundable_credits": refundable, "withholding": withheld, "prior_year_tax": py.get("tax"), "prior_year_agi": py.get("agi"),
                           "prior_year_return_full_year": py.get("full_year", True), "prior_year_no_liability": py.get("no_liability"),
                           "joint_one_year_only": py.get("joint") is not None and py.get("joint") != (status == "mfj"),
                           "estimated_payments": est, "waiver": f.get("estimated_tax_penalty_waiver"),
                           "balance_paid_with_return": {"date": f.get("return_filed_date", "2026-04-15"), "amount": owed} if owed else None,
                           **({"annualized_income": ai} if ai else {}),
                           **{k: f[k] for k in ("actual_withholding_dates", "farmer_or_fisher") if k in f}}, Y, ai_fn)
        refer += r2210["out_of_scope"]
        if r2210["required"] or r2210["file_form_2210"]: trace.append("form-2210")
        if r2210["penalty"]:
            tot = main.totals({**pay_facts, "estimated_tax_penalty": r2210["penalty"]})
    elif tot["total_tax"] - tot["withholding_total"] >= 1000 and tot["amount_owed"] >= 1000:
        notes.append("You may owe an estimated tax penalty (Form 1040 line 38). Without your 2024 tax and AGI it isn't figured; you can leave line 38 blank and the IRS will figure it and bill you.")
    r8938 = rfbar = None
    if edu:
        notes += [x["note"] for x in edu["open_items"] if "note" in x]
    kids = f.get("trump_accounts") or [{"name": d.get("first_name") or d.get("name"), "date_of_birth": d.get("date_of_birth"),
                                        **{k: d[k] for k in ("us_citizen", "has_valid_ssn") if k in d}, "qualifying_child": True}
                                       for d in f.get("dependents") or [] if str(d.get("date_of_birth") or "")[:4] in ("2025", "2026", "2027", "2028")]
    if kids:   # Form 4547: an election, no tax lines
        r4547 = f4547.run({"children": kids}, Y)
        notes += r4547["notes"]
        unsure = [x["name"] for x in r4547["children"] if not x["pilot_contribution_eligible"] and not x["pilot_not_eligible_because"]]
        if unsure:
            notes.append(f"Trump account: {', '.join(map(str, unsure))} may get the $1,000 pilot contribution (Form 4547) if a U.S. citizen with a valid SSN.")
    if fa:   # Form 8938 (attached to the return) and the FBAR (filed separately with FinCEN)
        r8938 = f8938.run({"filing_status": status, **{k: f[k] for k in ("lives_abroad", "spouse_specified_individual", "highest_total_on_any_day",
                                                                            "dual_status", "nonresident") if k in f}, "foreign_accounts": fa}, Y)
        refer += r8938["out_of_scope"] + [x for x in r8938["open_items"] if "question" in x]
        notes += [x["note"] for x in r8938["open_items"] if "note" in x] + r8938["notes"]
        trace.append("form-8938")
        rfbar = f114.run({"filing_status": status, "foreign_accounts": fa}, Y)
        refer += [x for x in rfbar["open_items"] if "question" in x]
        notes += rfbar["notes"]
        trace.append("fincen-114")
        refer = [x for x in refer if x.get("gap_id") != "fbar"]   # Schedule B's FBAR question is answered here
        who = [p for p, v in rfbar["by_person"].items() if v["required"]]
        if who:
            notes.append(f"FBAR (FinCEN Form 114) required for {' and '.join({'taxpayer': 'you', 'spouse': 'your spouse'}[p] for p in who)}: file it online through FinCEN's BSA E-Filing System, not with this return, "
                         f"by {rfbar['due']} (automatic extension to {rfbar['automatic_extension']}). The accounts are listed under fbar in the results.")
        p3 = sum(v["amount"] for k, v in (r8938.get("part_iii") or {}).items() if k.endswith("a"))
        if p3 > inv.get("taxable_interest", 0):
            refer.append({"gap_id": "foreign_interest_not_reported", "question": f"Your foreign accounts paid ${p3:,} of interest, more than the ${inv.get('taxable_interest', 0):,} of interest on this return. Add the foreign interest to the interest list (Schedule B), converted to dollars."})
    values = {**inc, **ti, **tot, "form_6251": amt["lines"]}
    if "schedule-1" in trace: forms["schedule_1"] = s1["lines"]
    if s2["required"]: forms["schedule_2"] = s2["lines"]
    if s3["required"]: forms["schedule_3"] = s3["lines"]
    if item is not None and which == "itemized": forms["schedule_a"] = a["lines"]
    if "schedule-1a" in trace: forms["schedule_1a"] = one_a["lines"]
    if ctc["required"]: forms["schedule_8812"] = ctc["lines"]
    if sche: forms["schedule_e"] = {"lines": sche["lines"], "part_i": sche["part_i"], "line_28": sche["line_28"]}
    forms["schedule_se"] = [r for r in se_runs if r["required"]]
    if "business_income_deduction" in h:
        from decimal import Decimal
        values["business_income_deduction"] = str(Decimal(str(h["business_income_deduction"])).normalize())
        values["deductions_total"] = str((Decimal(ded) + Decimal(nonitem) + Decimal(str(h["business_income_deduction"])) + Decimal(main.dollars(h.get("additional_deductions_schedule_1a", 0)))).normalize())
    if d and d["required"]:
        g = d["gives_lines"]
        values["carryover_to_next_year"] = sdm.carryover_out(inc["agi"] - ti["deductions_total"],
            {"l7": g["schedule_d.line_7"], "l15": g["schedule_d.line_15"], "l21_positive": g["schedule_d.line_21_positive"]})
    return {"lines": main.to_lines(values, Y), "values": values, "child_care_credit": care_credit,
            "dependents": [{k: pr.get(k) for k in ("name", "child_tax_credit", "credit_for_other_dependents", "dependent")} | {
                               "lived_over_half": bool(d.get("born_or_died_in_year")) or (d.get("months_lived_with_you") or 0) > 6 or bool(d.get("temporary_absence_only")),
                               "in_us": d.get("lived_in_us_over_half_year", True), "full_time_student": bool(d.get("full_time_student")),
                               "permanently_disabled": bool(d.get("permanently_disabled"))}
                           for d, pr in zip(f.get("dependents") or [], dep["people"])] or None,
            "education_credits": edu_credit, "form_8863": edu["lines"] if edu else None,
            "foreign_tax_credit": ftc_credit, "form_1116": r16 if ftc.get("method") == "form_1116" else None, "saver_credit": saver_credit, "form_5695": energy["lines"] if energy else None,
            "energy_credits": {"5a": line_5a, "5b": line_5b, "carryforward_to_2026": energy["carryforward_to_2026"] if energy else 0}, "form_8962": ptc["lines"] if ptc else None, "schedule_3_part_ii": {k: s3["lines"][k] for k in ("9", "10", "11", "15")},
            "excess_aptc_repayment": ptc["gives_lines"]["schedule_2.excess_aptc_repayment"] if ptc else 0,
            "schedule_eic": eic_kids if eic["gives_lines"]["form_1040.earned_income_credit"] and eic_kids else None, "form_8959": admt["lines"], "form_8960": niit["lines"], "form_8862": g8862,
            "ira_deduction": ira_ded["lines"]["20"] if ira_ded else 0, "form_8606": {o: r["lines"] for o, r in r8606.items()},
            "form_5329": {o: r["lines"] for o, r in r5329.items()}, "schedule_2_line_8": s2["lines"]["8"], "schedule_2_line_18": s2["lines"]["18"], "schedule_2_line_9": s2["lines"]["9"], "schedule_2_line_7": s2["lines"]["7"], "schedule_2_line_8_no_form": s2["lines"]["8_no_form_5329"],
            "schedule_r": {"box": sr["box"], **sr["lines"]}, "elderly_disabled_credit": elderly,
            "schedule_e": {"lines": sche["lines"], "part_i": sche["part_i"], "line_28": sche["line_28"], "carryforward": sche["unallowed_carryforward"]} if sche else None,
            "form_8582": {"lines": r8582["lines"], "required": r8582["required"], "allowed": r8582["allowed"], "unallowed_to_2026": r8582["unallowed_to_2026"]} if r8582 else None,
            "form_4797": {"lines": r4797["lines"], "part_i": r4797["part_i"], "part_ii": r4797["part_ii"], "part_iii": r4797["part_iii"], "unrecaptured_1250_worksheet": r4797["unrecaptured_1250_worksheet"]} if r4797 else None,
            "schedule_h": rh["lines"] if rh else None, "form_8911": r8911["lines"] if r8911 else None, "schedule_d_lines": d["lines"] if d else None, "tax_method": t["values"]["method"],
            "form_8889": {o: r["lines"] for o, r in r8889.items()}, "hsa_deduction": sum(r["lines"].get("13", 0) for r in r8889.values()),
            "educator_expenses": edu_adj["lines"]["11"] if edu_adj else 0, "student_loan_interest_deduction": edu_adj["lines"]["21"] if edu_adj else 0,
            "form_8839": a8839["lines"] if a8839 else None, "adoption_carryforward_to_2026": a8839["carryforward_to_2026"] if a8839 else 0, "deduction_used": which, "refer_out": refer, "skills_run": trace,
            "form_2210": r2210, "form_8936": r8936["lines"] if r8936 else None, "form_8615": r8615["lines"] if r8615 and r8615.get("required") else None,
            "form_8814": [r["lines"] for r in r8814s], "form_6252": [r["lines"] for r in r6252s],
            "form_2555": {o: r["lines"] for o, r in r2555.items()}, "form_6781": r6781["lines"] if r6781 else None,
            "form_4137": {o: r["lines"] for o, r in r4137.items()}, "form_8919": {o: r["lines"] for o, r in r8919.items()},
            "form_8915_f": [r["lines"] for r in r8915], "schedule_f": [x["lines"] for x in farms], "form_3800": r3800["lines"] if r3800 else None, "form_3800_carryforward": r3800["carryforward_to_2026"] if r3800 else None,
            "form_8835": r8835["facilities"] if r8835 else None, "form_4835": [r["lines"] for r in r4835], "schedule_j": rj["lines"] if rj else None,
            "schedule_j_used": bool(rj and rj.get("use_schedule_j")),
            "form_8582_cr": {"lines": r8582cr["lines"], "allocation": r8582cr["allocation"], "unallowed_to_2026": r8582cr["unallowed_to_2026"]} if r8582cr else None,
            "foreign_earned_income_tax_worksheet": (t.get("worksheets") or {}).get("foreign_earned_income_tax_worksheet"), "notes": notes, "forms": forms,
            **({"form_8938": r8938 if r8938["required"] else None, "form_8938_test": r8938["threshold"], "fbar": rfbar} if r8938 else {})}
