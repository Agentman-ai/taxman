"""Builds the benchmark report's data files: every skill unit test, every pipeline test, every IRS ATS line and every
non-zero PolicyEngine comparison with the reason for any difference. Run after run_ats.py and cross_check_policyengine.py.
Usage: python3 harness/build_report_data.py OUT_DIR"""
import csv, glob, json, os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next(r for r in (os.path.join(HERE, "..", ".."), os.path.join(HERE, "..", "..", "..", "skills"))
            if os.path.isdir(os.path.join(r, "form-1040")))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "results", "report")
os.makedirs(OUT, exist_ok=True)

AREA = {"form-1040": "Core return", "filing-status-dependents": "Core return", "tax-computation": "Core return", "integration": "Core return",
        "schedule-1": "Core return", "schedule-2": "Core return", "schedule-3": "Core return", "form-6251": "Core return",
        "schedule-a": "Deductions", "schedule-1a": "Deductions", "education-adjustments": "Deductions", "form-8889": "Deductions",
        "schedule-b": "Investment income", "schedule-d": "Investment income", "form-8960": "Investment income",
        "schedule-c": "Self-employment", "schedule-se": "Self-employment", "form-7206": "Self-employment", "form-8995": "Self-employment", "form-8959": "Self-employment",
        "retirement-distributions": "Retirement", "social-security-benefits": "Retirement", "form-8606": "Retirement", "form-5329": "Retirement", "ira-deduction": "Retirement",
        "dependents": "Family credits", "schedule-8812": "Family credits", "earned-income-credit": "Family credits", "form-2441": "Family credits", "form-8862": "Family credits", "form-8839": "Family credits",
        "form-8863": "Credits", "form-8880": "Credits", "form-5695": "Credits", "form-8962": "Credits", "form-8911": "Credits", "schedule-r": "Credits", "form-1116": "Credits", "foreign-tax-credit": "Credits",
        "schedule-e": "Rentals, K-1s and sales", "form-8582": "Rentals, K-1s and sales", "form-4797": "Rentals, K-1s and sales", "schedule-h": "Household employment",
        "form-8283": "Deductions", "form-4952": "Deductions", "form-4684": "Deductions", "form-8829": "Self-employment", "form-4562": "Self-employment",
        "form-7203": "Rentals, K-1s and sales", "form-6198": "Self-employment", "form-8995-a": "Self-employment",
        "form-2210": "Core return", "form-8936": "Credits", "form-8615": "Family credits", "form-8814": "Family credits", "form-6252": "Rentals, K-1s and sales"}

def junit(path_to_tests):
    x = os.path.join(tempfile.mkdtemp(), "r.xml")
    subprocess.run([sys.executable, "-m", "pytest", "-q", path_to_tests, f"--junitxml={x}"], capture_output=True)
    t = ET.parse(x).getroot()
    ts = t if t.tag == "testsuite" else t.find("testsuite")
    return [(c.get("classname"), c.get("name"), not any(ch.tag in ("failure", "error") for ch in c)) for c in ts.iter("testcase")]

nice = lambda n: n.replace("test_", "").replace("_", " ")
with open(os.path.join(OUT, "unit_tests.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["skill", "area", "test", "result"])
    for d in sorted(glob.glob(os.path.join(ROOT, "*", "tests"))):
        skill = os.path.basename(os.path.dirname(d))
        res = junit(d)
        dup = {n for n in [x[1] for x in res] if [x[1] for x in res].count(n) > 1}
        for cls, name, ok in res:   # the same test name in two classes keeps its class, so each row has one key
            w.writerow([skill, AREA.get(skill, "Other"), nice(name) + (f" ({cls.split('.')[-1]})" if name in dup else ""), "pass" if ok else "fail"])
with open(os.path.join(OUT, "pipeline_tests.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["suite", "test", "result"])
    for cls, name, ok in junit(HERE):
        w.writerow([cls.split(".")[0].replace("test_pipeline_", "").replace("_", " "), nice(name), "pass" if ok else "fail"])
txt = subprocess.run([sys.executable, os.path.join(HERE, "run_ats.py")], capture_output=True, text=True).stdout
with open(os.path.join(OUT, "ats_lines.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["scenario", "line", "expected", "got", "result", "irs_test_return_shows"])
    sc = None
    for ln in txt.splitlines():
        m = re.match(r"^(ats-2025-\d+)\s+(\w+)", ln)
        if m:
            sc = m.group(1).replace("ats-2025-", "Scenario "); continue
        m = re.match(r"^\s+(\w+)\s+expected\s+(\S+)\s+got\s+(\S+)\s+(\w[\w ]*?)(?:\s+\(IRS test return shows (\S+);.*)?$", ln)
        if m:
            w.writerow([sc, m.group(1), m.group(2), m.group(3), m.group(4).strip(), m.group(5) or ""])

LABEL = {"agi": "AGI", "deduction": "Deduction", "taxable_income": "Taxable income", "tax": "Regular tax", "se_tax": "SE tax", "qbi": "QBI deduction",
         "amt": "Schedule 2 Part I (AMT)", "ctc_odc": "Child tax credit / ODC", "actc": "Additional child tax credit", "eic": "Earned income credit",
         "child_care": "Child care credit", "aotc_refundable": "AOTC refundable", "education_nonrefundable": "Education credits", "saver": "Saver's credit",
         "ftc": "Foreign tax credit", "energy_5a": "Clean energy credit", "energy_5b": "Home improvement credit", "ptc": "Premium tax credit",
         "admt": "Additional Medicare tax", "ira_deduction": "IRA deduction", "elderly": "Elderly/disabled credit", "student_loan": "Student loan interest",
         "educator": "Educator expenses", "niit": "NIIT", "amti_before_preferences": "AMT income (before ISO/PAB)",
         "clean_vehicle": "Clean vehicle credits"}
TABLE = {"tax", "ctc_odc", "saver", "elderly", "energy_5a", "eic", "energy_5b", "education_nonrefundable", "clean_vehicle"}
ISO = "PolicyEngine doesn't model the incentive stock option adjustment; checked by hand"
L9B = "Form 8960 line 9b state tax allocation; PolicyEngine doesn't subtract it"
APTC = "Our column is all of Schedule 2 Part I, which includes the excess premium tax credit repayment (line 1a); AMT itself is 0 in both"
KNOWN = {**{("mfj-educators-and-student-loan", k): "PolicyEngine doesn't round the student loan phase-out ratio to 3 places" for k in ("agi", "taxable_income", "student_loan", "amti_before_preferences")},
         ("mfj-itemizer-iso-and-gains-amt", "amt"): ISO, ("single-iso-exercise-amt", "amt"): ISO,
         ("mfj-itemizer-iso-and-gains-amt", "niit"): L9B, ("mfj-salt-phase-down", "niit"): L9B, ("single-top-bracket-gains", "niit"): L9B,
         ("mfj-kid-marketplace-excess-aptc", "amt"): APTC, ("single-partial-year-marketplace", "amt"): APTC,
         ("mfj-kid-marketplace-excess-aptc", "ptc"): "PolicyEngine doesn't round the applicable figure to the printed Table 2",
         ("mfj-parents-elect-8814-child-dividends", "tax"): "Form 8814 line 15 (10% of the child's income between $1,350 and $2,700, here $135) is part of Form 1040 line 16; PolicyEngine doesn't model Form 8814",
         **{("single-investment-interest-4952-election", k): "PolicyEngine deducts all investment interest; Form 4952 limits it to net investment income (9,000 here, 3,000 carried to 2026)" for k in ("deduction", "taxable_income", "tax", "amti_before_preferences")}}
rows = json.load(open(os.path.join(HERE, "..", "results", "policyengine-2025.json")))
with open(os.path.join(OUT, "policyengine.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["household", "measure", "ours", "policyengine", "difference", "result", "why"])
    for r in rows:
        for k, d in r["diff"].items():
            o, p = r["ours"][k], r["policyengine"][k]
            if not o and not p and k not in r["not_compared"]:
                continue
            ad = abs(d)
            if k in r["not_compared"]: s, why = "not compared", r["not_compared"][k]
            elif ad < 0.005: s, why = "exact", ""
            elif ad <= 1: s, why = "rounding", "PolicyEngine doesn't round to whole dollars"
            elif k in TABLE and ad <= 6: s, why = "explained", "IRS tax or EIC table ($50 bands) vs PolicyEngine's exact formula"
            elif k == "actc" and ad <= 6 and r["diff"].get("ctc_odc") == -d: s, why = "explained", "Mirrors the tax-table difference in the nonrefundable child tax credit (the additional child tax credit is the rest of the credit)"
            elif (r["id"], k) in KNOWN: s, why = "explained", KNOWN[(r["id"], k)]
            else: s, why = "unexplained", ""
            w.writerow([r["id"], LABEL[k], round(float(o), 2), round(float(p), 2), round(d, 2), s, why])
print("wrote", OUT)
