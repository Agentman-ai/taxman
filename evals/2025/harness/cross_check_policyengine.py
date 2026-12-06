"""Independent check: the same made-up household through PolicyEngine-US.
Compares adjusted gross income, standard deduction, deductions used,
taxable income and regular tax before credits."""
import glob, json, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline
from policyengine_us import Simulation
import importlib.metadata as md
HERE = os.path.dirname(os.path.abspath(__file__))
Y = "2025"

def situation(fx):
    f, people = fx["facts"], fx["people"]
    it = fx.get("policyengine_itemized", f.get("itemized_facts", {}))   # personal part only, when Form 8829 moved some to Schedule C
    persons, members = {}, []
    for i, p in enumerate(people):
        n = f"p{i}"; members.append(n)
        persons[n] = {"age": {Y: p["age"]}, "employment_income": {Y: p.get("wages", 0)}, "is_blind": {Y: bool(p.get("blind"))},
                      "taxable_interest_income": {Y: p.get("interest", 0)}, "qualified_dividend_income": {Y: p.get("qdiv", 0)},
                      "non_qualified_dividend_income": {Y: p.get("odiv", 0)}, "long_term_capital_gains": {Y: p.get("ltcg", 0)}, "short_term_capital_gains": {Y: p.get("stcg", 0)},
                      "self_employment_income": {Y: p.get("se_income", 0)}, "self_employed_health_insurance_premiums": {Y: p.get("sehi", 0)}, "self_employed_pension_contributions": {Y: p.get("sep", 0)}, "business_is_qualified": {Y: bool(p.get("se_income"))},
                      "taxable_ira_distributions": {Y: p.get("ira_taxable", 0)}, "taxable_pension_income": {Y: p.get("pension_taxable", 0)},
                      "social_security_retirement": {Y: p.get("ss", 0)}, "non_sch_d_capital_gains": {Y: p.get("cg_dist", 0)}}
    persons["p0"].update({"real_estate_taxes": {Y: it.get("real_estate_tax", 0)}, "deductible_mortgage_interest": {Y: it.get("mortgage_interest_1098", 0)},
                          "charitable_cash_donations": {Y: it.get("charitable_cash", 0)}, "charitable_non_cash_donations": {Y: it.get("charitable_noncash", 0)}, "other_medical_expenses": {Y: it.get("medical_expense", 0)}})
    fs = {"single": "SINGLE", "mfj": "JOINT", "mfs": "SEPARATE", "hoh": "HEAD_OF_HOUSEHOLD"}[f["filing_status"]]
    tu = {"members": list(members), "filing_status": {Y: fs}, "state_and_local_sales_or_income_tax": {Y: it.get("state_income_or_sales_tax", 0)},
          "amt_non_agi_income": {Y: f.get("iso_bargain_element", 0) + f.get("private_activity_bond_interest", 0)}}
    sit = {"people": persons, "tax_units": {"tu": tu}, "families": {"f": {"members": list(members)}}, "spm_units": {"s": {"members": list(members)}},
           "households": {"h": {"members": list(members), "state_code": {Y: "NV"}}}}
    kids = fx.get("pe_dependents", [10] if f["filing_status"] == "hoh" else [])
    for j, a in enumerate(kids):
        n = f"kid{j}"
        persons[n] = {"age": {Y: a}, "is_tax_unit_dependent": {Y: True}}
        tu["members"].append(n)
        for k in ("families", "spm_units", "households"): list(sit[k].values())[0]["members"].append(n)
    for n, kv in fx.get("pe_person_overrides", {}).items():
        persons[n].update({k: {Y: v} for k, v in kv.items()})
    tu.update({k: {Y: v} for k, v in fx.get("pe_tax_unit_overrides", {}).items()})
    if fx.get("pe_childcare"):
        sit["spm_units"]["s"]["childcare_expenses"] = {Y: fx["pe_childcare"]}
    return sit

rows, worst = [], 0
ONLY = [x for x in os.environ.get("ONLY", "").split(",") if x]   # optional: run only these household ids
for p in sorted(q for q in glob.glob(os.path.join(HERE, "..", "fixtures", "households-2025", "*.json")) if not q.endswith(".expected.json")):
    fx = json.load(open(p))
    if ONLY and fx["id"] not in ONLY:
        continue
    ours = pipeline.run(fx)
    sim = Simulation(situation=situation(fx))
    pe = {k: float(sim.calculate(k, Y).sum() if k in ("self_employment_tax", "traditional_ira_deduction", "student_loan_interest_ald") else sim.calculate(k, Y)[0]) for k in ("adjusted_gross_income", "standard_deduction", "taxable_income", "regular_tax_before_credits", "additional_senior_deduction", "itemized_taxable_income_deductions", "self_employment_tax", "qualified_business_income_deduction", "alternative_minimum_tax", "amt_income", "non_refundable_ctc", "refundable_ctc", "eitc", "cdcc", "refundable_american_opportunity_credit", "non_refundable_american_opportunity_credit", "lifetime_learning_credit", "savers_credit", "foreign_tax_credit", "residential_clean_energy_credit", "energy_efficient_home_improvement_credit", "aca_ptc", "additional_medicare_tax", "net_investment_income_tax", "traditional_ira_deduction", "elderly_disabled_credit", "student_loan_interest_ald", "educator_expense_ald", "new_clean_vehicle_credit", "used_clean_vehicle_credit")}
    v = ours["values"]
    cmp = {"agi": (v["agi"], pe["adjusted_gross_income"]), "deduction": (v["deduction"], max(pe["standard_deduction"], pe["itemized_taxable_income_deductions"])),
           "taxable_income": (v["taxable_income"], pe["taxable_income"]), "tax": (v["tax"], pe["regular_tax_before_credits"]),
           "se_tax": (v.get("other_taxes", 0) - ours["form_8959"]["18"] - ours["form_8960"]["17"] - ours["schedule_2_line_8"] - ours["schedule_2_line_9"] - ours["schedule_2_line_18"] - ours.get("schedule_2_line_7", 0), pe["self_employment_tax"]), "qbi": (float(v.get("business_income_deduction", 0)), pe["qualified_business_income_deduction"]),
           "amt": (v.get("schedule_2_additional_tax", 0), pe["alternative_minimum_tax"]),
           "ctc_odc": (v.get("child_credits", 0), min(pe["non_refundable_ctc"], max(0, pe["regular_tax_before_credits"] + pe["alternative_minimum_tax"] - pe["cdcc"]
                       - pe["foreign_tax_credit"] - pe["non_refundable_american_opportunity_credit"] - pe["lifetime_learning_credit"] - pe["savers_credit"]
                       - pe["elderly_disabled_credit"] - pe["energy_efficient_home_improvement_credit"] - pe["new_clean_vehicle_credit"] - pe["used_clean_vehicle_credit"]))),
           "actc": (v.get("additional_child_credit", 0), pe["refundable_ctc"]),
           "eic": (v.get("earned_income_credit", 0), pe["eitc"]), "child_care": (ours.get("child_care_credit", 0), pe["cdcc"]),
           "aotc_refundable": (v.get("american_opportunity_credit", 0), pe["refundable_american_opportunity_credit"]),
           "education_nonrefundable": (ours.get("education_credits", 0), pe["non_refundable_american_opportunity_credit"] + pe["lifetime_learning_credit"]),
           "saver": (ours.get("saver_credit", 0), pe["savers_credit"]), "ftc": (ours.get("foreign_tax_credit", 0), pe["foreign_tax_credit"]),
           "energy_5a": (ours["energy_credits"]["5a"], pe["residential_clean_energy_credit"]), "energy_5b": (ours["energy_credits"]["5b"], pe["energy_efficient_home_improvement_credit"]),
           "ptc": ((ours["form_8962"] or {}).get("24", 0), pe["aca_ptc"] if fx["facts"].get("marketplace") else 0),
           "admt": (ours["form_8959"]["18"], pe["additional_medicare_tax"]), "ira_deduction": (ours["ira_deduction"], pe["traditional_ira_deduction"]), "elderly": (ours["elderly_disabled_credit"], pe["elderly_disabled_credit"]),
           "student_loan": (ours["student_loan_interest_deduction"], pe["student_loan_interest_ald"]), "educator": (ours["educator_expenses"], pe["educator_expense_ald"]), "niit": (ours["form_8960"]["17"], pe["net_investment_income_tax"]),
           "amti_before_preferences": (v["form_6251"]["4"] - v["form_6251"].get("2i", 0) - v["form_6251"].get("2g", 0), pe["amt_income"]),
           "clean_vehicle": ((ours["form_8936"] or {}).get("13", 0) + (ours["form_8936"] or {}).get("18", 0), pe["new_clean_vehicle_credit"] + pe["used_clean_vehicle_credit"])}
    skip = fx.get("pe_not_comparable", {})
    diffs = {k: (0.0 if k in skip else round(o - t, 2)) for k, (o, t) in cmp.items()}
    worst = max(worst, max(abs(d) for d in diffs.values()))
    rows.append({"id": fx["id"], "ours": {k: o for k, (o, _) in cmp.items()}, "policyengine": {k: round(t, 2) for k, (_, t) in cmp.items()},
                 "diff": diffs, "pe_senior_deduction": pe["additional_senior_deduction"], "deduction_used": ours["deduction_used"], "not_compared": skip, "schedule_r_box": ours["schedule_r"]["box"], "hsa": ours["hsa_deduction"], "sche_41": (ours["schedule_e"] or {}).get("lines", {}).get("41"), "form_8582": ours["form_8582"], "schedule_r_line_20": ours["schedule_r"].get("20", 0), "refer_out": [r.get("item") or r.get("gap_id") for r in ours["refer_out"]]})
print(f"PolicyEngine-US {md.version('policyengine-us')}, tax year {Y}")
print(f"{'household':34} {'AGI':>8} {'deduct':>8} {'taxable':>9} {'tax':>9} {'SE tax':>7} {'QBI':>9} {'AMT':>7}   diff (ours - PolicyEngine): AGI deduct taxable tax SE QBI AMT AMTI*")
for r in rows:
    o, d = r["ours"], r["diff"]
    note = f"  senior deduction in PE: {r['pe_senior_deduction']:.0f}" if r["pe_senior_deduction"] else ""
    print(f"{r['id']:34} {o['agi']:>8} {o['deduction']:>8} {o['taxable_income']:>9} {o['tax']:>9} {o['se_tax']:>7} {o['qbi']:>9} {o['amt']:>7}   {d['agi']:>6} {d['deduction']:>6} {d['taxable_income']:>7} {d['tax']:>6} {d['se_tax']:>6} {d['qbi']:>6} {d['amt']:>6} {d['amti_before_preferences']:>6}{note}")
print()
print("CTC/ODC: PolicyEngine's non-refundable CTC is before the tax liability limit, so it is capped here at tax minus the Schedule 3 credits that come before it (lines 1-4, 5b, 6d, 6f, 6m; Credit Limit Worksheet A).")
print(f"{'household':34} {'CTC/ODC':>8} {'ACTC':>6} {'EIC':>6} {'care':>6} {'AOTCref':>7} {'edu-nr':>6} {'saver':>6} {'FTC':>5}   diff (ours - PolicyEngine): CTC/ODC ACTC EIC care AOTCref edu-nr saver FTC")
for r in rows:
    o, d = r["ours"], r["diff"]
    if any(o[k] or r["policyengine"][k] for k in ("ctc_odc", "actc", "eic", "child_care", "aotc_refundable", "education_nonrefundable", "saver", "ftc")):
        print(f"{r['id']:34} {o['ctc_odc']:>8} {o['actc']:>6} {o['eic']:>6} {o['child_care']:>6} {o['aotc_refundable']:>7} {o['education_nonrefundable']:>6} {o['saver']:>6} {o['ftc']:>5}   {d['ctc_odc']:>7} {d['actc']:>6} {d['eic']:>6} {d['child_care']:>6} {d['aotc_refundable']:>7} {d['education_nonrefundable']:>6} {d['saver']:>6} {d['ftc']:>5}")
for r in rows:
    for k, why in r["not_compared"].items():
        print(f"not compared: {r['id']} {k} ({why})")
print(f"{'household':34} {'5a':>6} {'5b':>6}   diff (ours - PolicyEngine): 5a 5b   (Form 5695 energy credits)")
for r in rows:
    o, d = r["ours"], r["diff"]
    if o["energy_5a"] or o["energy_5b"] or r["policyengine"]["energy_5a"] or r["policyengine"]["energy_5b"]:
        print(f"{r['id']:34} {o['energy_5a']:>6} {o['energy_5b']:>6}   {d['energy_5a']:>6} {d['energy_5b']:>6}")
print(f"{'household':34} {'PTC':>6}   diff (ours - PolicyEngine)   (Form 8962 line 24, premium tax credit allowed; PolicyEngine's applicable figure isn't rounded to the printed Table 2)")
for r in rows:
    if r["ours"]["ptc"] or r["policyengine"]["ptc"] or "ptc" in r["not_compared"]:
        print(f"{r['id']:34} {r['ours']['ptc']:>6}   {r['diff']['ptc']:>6}")
print(f"{'household':34} {'AdMT':>6} {'NIIT':>6}   diff (ours - PolicyEngine): AdMT NIIT   (Forms 8959 and 8960; NIIT differs on itemizers because PolicyEngine doesn't subtract state income tax allocated to investment income, Form 8960 line 9b)")
for r in rows:
    if any(r["ours"][k] or r["policyengine"][k] for k in ("admt", "niit")):
        print(f"{r['id']:34} {r['ours']['admt']:>6} {r['ours']['niit']:>6}   {r['diff']['admt']:>6} {r['diff']['niit']:>6}")
print(f"{'household':34} {'IRA ded':>7}   diff (ours - PolicyEngine)   (Schedule 1 line 20; Forms 8606 and 5329 have no PolicyEngine counterpart: taxable IRA amounts and the additional tax are PolicyEngine inputs, checked by hand)")
for r in rows:
    if r["ours"]["ira_deduction"] or r["policyengine"]["ira_deduction"]:
        print(f"{r['id']:34} {r['ours']['ira_deduction']:>7}   {r['diff']['ira_deduction']:>6}")
print(f"{'household':34} {'Sch R':>6} {'line 20':>7}   diff (ours - PolicyEngine)   (Schedule R line 22; Form 8839 has no PolicyEngine counterpart and is checked by hand)")
for r in rows:
    if r["ours"]["elderly"] or r["policyengine"]["elderly"] or r["schedule_r_box"]:
        print(f"{r['id']:34} {r['ours']['elderly']:>6} {r['schedule_r_line_20']:>7}   {r['diff']['elderly']:>6}")
print(f"{'household':34} {'educ':>5} {'SLI':>6} {'HSA':>6}   diff (ours - PolicyEngine): educ SLI   (Schedule 1 lines 11, 21, 13; HSA deduction is a PolicyEngine input, so Form 8889 is checked by hand; PolicyEngine doesn't round the student loan phase-out ratio to 3 places)")
for r in rows:
    if r["ours"]["educator"] or r["ours"]["student_loan"] or r["hsa"]:
        print(f"{r['id']:34} {r['ours']['educator']:>5} {r['ours']['student_loan']:>6} {r['hsa']:>6}   {r['diff']['educator']:>6} {r['diff']['student_loan']:>6}")
print(f"{'household':34} {'Sch E 41':>8} {'8582 L11':>8} {'to 2026':>8}   (rental income is a PolicyEngine input, so AGI, SE tax, QBI and NIIT check the wiring; Form 8582 and depreciation are checked by hand)")
for r in rows:
    if r["sche_41"] is not None:
        f8 = r["form_8582"] or {}
        print(f"{r['id']:34} {r['sche_41']:>8} {str(f8.get('lines', {}).get('11', '-')):>8} {sum((f8.get('unallowed_to_2026') or {}).values()):>8}")
print("FTC: PolicyEngine takes the foreign tax as an input and only applies the tax limit, so the FTC column checks wiring, not the election rules.")
print("AMTI* = AMT income before the stock option and private activity bond items, which PolicyEngine does not model; AMT on those households is checked by hand in form-6251 tests.")
if not ONLY:   # a filtered run doesn't replace the saved results
    json.dump(rows, open(os.path.join(HERE, "..", "results", "policyengine-2025.json"), "w"), indent=1)
else:
    for r in rows:
        print(r["id"], {k: d for k, d in r["diff"].items() if d}, "not compared:", list(r["not_compared"]))
