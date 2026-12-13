"""Tax year 2026 draft: five reference returns, each worked by hand from Rev. Proc. 2025-32 and the IRS 2026 draft
instructions before the engine ran. Each test states the arithmetic it checks.

Run: python -m pytest evals/2026 (the engine is imported from skills/taxman/engine).
"""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli  # noqa: E402


def est(name):
    with tempfile.TemporaryDirectory() as d:
        return cli.estimate(os.path.join(HERE, "reference", name + ".json"), d)


class Reference2026(unittest.TestCase):
    def test_mfj_two_kids_child_care_12f(self):
        # AGI 140,000; standard deduction 32,200; line 12f 1,500 (cap 2,000); taxable 106,300.
        # Tax (worksheet): 11,600 + 22% x 6,500 = 12,810. Child care: 6,000 x .35 (MFJ 43,000-150,000) = 2,100.
        # Child tax credit 2 x 2,200 = 4,400. Total tax 12,810 - 2,100 - 4,400 = 6,310.
        L = est("mfj-two-kids-child-care-12f")["form_1040_2026_draft"]
        self.assertEqual((L["charitable_deduction_non_itemizers"], L["taxable_income"], L["tax"], L["child_tax_credit"], L["total_tax"]),
                         (1500, 106300, 12810, 4400, 6310))

    def test_single_side_business_minimum_qbi(self):
        # Net profit 2,000; SE tax 1,847 x 15.3% = 283; deductible half 142; AGI 41,858.
        # QBI 1,858 x 20% = 372 < 400 and active QBI >= 1,000: minimum deduction 400 (2026 Form 8995 line 16).
        # Taxable 41,858 - 16,100 - 400 = 25,358; tax table (25,350-25,400) 2,797; plus SE tax 283 = 3,080.
        L = est("single-side-business-minimum-qbi")["form_1040_2026_draft"]
        self.assertEqual((L["adjusted_gross_income"], L["qualified_business_income_deduction"], L["taxable_income"], L["tax"], L["total_tax"]),
                         (41858, 400, 25358, 2797, 3080))

    def test_mfj_retirees_senior_deduction(self):
        # Social Security 40,000: provisional 80,000; taxable min(34,000, 85% x 36,000 + 6,000 = 36,600) = 34,000. AGI 94,000.
        # Standard deduction 32,200 + 2 x 1,650 = 35,500; senior deduction 2 x 6,000 (MAGI under 150,000).
        # Taxable 46,500; tax table (46,500-46,550) 5,087.
        L = est("mfj-retirees-senior-deduction")["form_1040_2026_draft"]
        self.assertEqual((L["adjusted_gross_income"], L["standard_or_itemized_deduction"], L["schedule_1a_deductions"], L["taxable_income"], L["total_tax"]),
                         (94000, 35500, 12000, 46500, 5087))

    def test_single_1m_salt_floor_itemized_limit(self):
        # SALT 80,000: 40,400 cap less 30% x (1,000,000 - 505,000), floored at 10,000. Charity 60,000 less 0.5% x AGI = 55,000.
        # Itemized before the limit 10,000 + 30,000 + 55,000 = 95,000; limit 5.4% x min(95,000, 359,400) = 5,130 -> 89,870.
        # Taxable 910,130; tax 192,979.25 + 37% x 269,530 = 292,705. AMT exemption 0 (50% phase-out); tentative minimum tax
        # 252,746 < regular tax. Additional Medicare 0.9% x 800,000 = 7,200. Total tax 299,905.
        L = est("single-1m-salt-floor-itemized-limit")["form_1040_2026_draft"]
        self.assertEqual((L["standard_or_itemized_deduction"], L["taxable_income"], L["tax"], L["total_tax"]), (89870, 910130, 292705, 299905))
        self.assertNotIn("charitable_deduction_non_itemizers", L)

    def test_single_marketplace_above_400_percent(self):
        # Household income 70,000 / 15,650 = 447% -> 401: no premium tax credit for 2026, all 3,000 of advance credit repaid.
        # Taxable 53,900; tax table (53,900-53,950) 6,576; total 6,576 + 3,000 = 9,576.
        L = est("single-marketplace-above-400-percent")["form_1040_2026_draft"]
        self.assertEqual((L["tax"], L["total_tax"]), (6576, 9576))

    def test_mfj_appreciated_stock_30_percent_floor(self):
        # Taxes 13,000 + mortgage 6,000. Charity: cash 5,000 + stock 40,000 limited to 30% of AGI (30,000) = 35,000 (Pub. 526),
        # less the 0.5% floor (500) = 34,500 on line 15. Itemized 53,500; taxable 46,500; tax table (46,500-46,550) 5,087.
        e = est("mfj-appreciated-stock-30-percent-floor")
        L = e["form_1040_2026_draft"]
        self.assertEqual((e["deduction_used"], L["standard_or_itemized_deduction"], L["taxable_income"], L["total_tax"]), ("itemized", 53500, 46500, 5087))


class Draft2026Guards(unittest.TestCase):
    def test_not_in_draft_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.json")
            facts = json.load(open(os.path.join(HERE, "reference", "mfj-two-kids-child-care-12f.json")))
            facts["clean_energy"] = {"solar": 20000}
            json.dump(facts, open(p, "w"))
            e = cli.estimate(p, d)
        # 2026: the residential energy credits ended after 2025, so new spending is named as not covered (Form 5695, 2026 draft)
        self.assertEqual([x["item"] for x in e["not_in_estimate"]], ["form_5695_new_expenditures"])
        self.assertEqual(e["form_1040_2026_draft"]["total_tax"], 6310)

    def test_2026_casualty_and_energy_carryforward(self):
        # A state-declared disaster (deductible from 2026) and a 2025 clean energy carryforward now run in the estimate
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.json")
            facts = json.load(open(os.path.join(HERE, "reference", "mfj-two-kids-child-care-12f.json")))
            base = cli.estimate(p if json.dump(facts, open(p, "w")) else p, d)["form_1040_2026_draft"]
            facts["casualties"] = [{"description": "wildfire", "kind": "state_disaster", "properties": [
                {"description": "house", "basis": 300000, "fmv_before": 500000, "fmv_after": 420000, "reimbursement": 20000}]}]
            json.dump(facts, open(p, "w"))
            e = cli.estimate(p, d)
            self.assertEqual(e["not_in_estimate"], [])
            self.assertGreater(base["total_tax"], e["form_1040_2026_draft"]["total_tax"])
            facts["residential_clean_energy_carryforward_2025"] = 500   # with children: Credit Limit Worksheet B, still referred out
            json.dump(facts, open(p, "w"))
            e = cli.estimate(p, d)
            r = json.load(open(e["result"]))["result"]
        self.assertEqual([x["item"] for x in e["not_in_estimate"]], ["credit_limit_worksheet_b"])
        self.assertEqual(r["form_5695"]["1"], 500)

    def test_prepare_and_review_refuse_2026(self):
        p = os.path.join(HERE, "reference", "mfj-two-kids-child-care-12f.json")
        with self.assertRaises(SystemExit):
            cli.prepare(p, tempfile.mkdtemp())
        with self.assertRaises(SystemExit):
            cli.review_return(p, tempfile.mkdtemp())

    def test_year_shift_keeps_form_numbers(self):
        s = cli._shift_years("What was your income in 2025? See Rev. Proc. 2025-32 and Notice 2026-10; carry to 2026.")
        self.assertEqual(s, "What was your income in 2026? See Rev. Proc. 2025-32 and Notice 2026-10; carry to 2027.")

    def test_q4_safe_harbor(self):
        # 90% of 2026 tax (6,310 x .9 = 5,679) vs 100% of 2025 tax (5,000): need 5,000; withholding 10,000 covers it.
        q = cli._q4({"filing_status": "mfj", "prior_year": {"tax": 5000, "agi": 120000}}, {"24a": "6310", "25d": "10000"})
        self.assertEqual((q["required_annual_payment"], q["still_to_pay"]), (5000, 0))
        q = cli._q4({"filing_status": "mfj", "prior_year": {"tax": 8000, "agi": 200000}}, {"24a": "20000", "25d": "9000"})
        self.assertEqual((q["required_annual_payment"], q["still_to_pay"]), (8800, 0))   # 110% of 8,000 < 90% of 20,000
        q = cli._q4({"filing_status": "single"}, {"24a": "20000", "25d": "9000"})
        self.assertEqual(q["still_to_pay"], 9000)


if __name__ == "__main__":
    unittest.main()


def test_check_accepts_tax_year():
    # The 2026 instructions tell people to add "tax_year": 2026 and to fix every check warning.
    from agentman_taxman.cli import check
    for year in (2025, 2026):
        assert not [w for w in check({"tax_year": year, "filing_status": "single", "digital_assets": False}) if "tax_year" in w]
