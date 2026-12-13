"""2026 law items added in 2026.0.11, through the engine on the 2026 draft rules. Hand-worked from the 2026 drafts:
W-2 box 12 TP/TT and box 14b (Instructions for Forms W-2 and W-3 (2026)), Schedule A line 17k educator expenses and its
example, Form 8863 valid-SSN requirement, Schedule E line 13a/13b, Form 4547 note."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli  # noqa: E402

BASE = {"filing_status": "single", "taxpayer_date_of_birth": "1985-01-01", "digital_assets": False}


def run(facts, year=2026):
    fx, r, norm = cli.compute(facts, year)
    return norm(r)


class Law2026(unittest.TestCase):
    def test_w2_tips_and_overtime(self):
        # TP 8,000 with an occupation code and TT 3,000: both deducted on Schedule 1-A (AGI 60,000, under the phase-outs)
        f = {**BASE, "w2s": [{"employer": "Diner", "box1": 60000, "box2": 5000, "box3": 60000, "box4": 3720, "box5": 60000, "box6": 870,
                              "box12": [{"code": "TP", "amount": 8000}, {"code": "TT", "amount": 3000}], "box14b": "103"}]}
        self.assertEqual(cli.check(f), [])
        r = run(f)
        self.assertEqual(r["values"]["additional_deductions_schedule_1a"], 11000)
        f["w2s"][0].pop("box14b")   # no occupation code: the tips question is asked, overtime still counts
        r = run(f)
        self.assertEqual(r["values"]["additional_deductions_schedule_1a"], 3000)

    def test_educator_itemized(self):
        # Schedule A line 17k example: $500 qualifying for Schedule 1 (limit $350) plus $100 itemized-only -> 17k = 250
        f = {**BASE, "wages_w2": 90000, "educators": {"taxpayer": {"eligible_educator": True, "expenses": 500, "itemized_only_expenses": 100}},
             "itemized_facts": {"mortgage_interest_1098": 15000, "real_estate_tax": 4000, "state_income_or_sales_tax": 5000}}
        self.assertEqual(run(f)["values"]["deductions_total"], 24250)
        self.assertEqual(run(f, 2025)["values"]["deductions_total"], 24000)   # 2025: no itemized educator deduction

    def test_education_credit_needs_ssn(self):
        st = {"name": "Kim", "relationship": "self", "tuition_and_fees_paid": 4000, "half_time_in_degree_program": True,
              "received_1098t": True, "aotc_claimed_prior_years": 0, "completed_first_4_years": False}
        f = {**BASE, "wages_w2": 40000, "students": [st]}
        # AOTC on 4,000: 2,000 + 25% x 2,000 = 2,500 (1,500 nonrefundable here, 1,000 refundable on line 29); none without a valid SSN
        with_ssn, no_ssn = run({**f, "taxpayer_has_valid_ssn": True}), run({**f, "taxpayer_has_valid_ssn": False})
        self.assertEqual((with_ssn["education_credits"], with_ssn["lines"]["29"]), (1500, 1000))
        self.assertEqual((no_ssn["education_credits"], no_ssn["lines"]["29"]), (0, 0))

    def test_form_1062_installments(self):
        # MFJ, wages 80,000, farmland gain 250,000 (sold to a qualified farmer under a section 1062 covenant).
        # Tax with the gain 34,633 (line 5, no credits). Without it: taxable income 46,150 -> Tax Table midpoint 46,175:
        # 2,480 + 12% x 21,375 = 5,045 (line 13). Line 14 = 29,588 -> Schedule 3 line 13e; line 15 = 25% = 7,397 -> line 24b.
        # The 3.8% net investment income tax (3,040) is not deferred: line 24a 37,673; 24c 45,070; owed 45,070 - 38,588 = 6,482.
        f = {**BASE, "filing_status": "mfj", "taxpayer_date_of_birth": "1960-05-01", "spouse_date_of_birth": "1962-03-01",
             "wages_w2": 80000, "withholding_w2": 9000,
             "sales": [{"description": "North 80 acres (farmland)", "date_acquired": "1995-03-01", "date_sold": "2026-06-15", "proceeds": 400000, "basis": 150000,
                        "basis_reported": False, "reported_on": "none"}],
             "farmland_sales": [{"description": "North 80 acres", "gross_proceeds": 400000, "net_sales_price": 400000, "unadjusted_basis": 150000,
                                 "adjusted_basis": 150000, "farm_use_10_years": True, "covenant_10_years": True, "buyer_qualified_farmer": True}]}
        self.assertEqual(cli.check(f), [])
        r = run(f)
        L = r["lines"]
        self.assertEqual((L["16"], L["24a"], L["24b"], L["24c"], L["31"], L["37"]), (34633, 37673, 7397, 45070, 29588, 6482))

    def test_trump_account_note(self):
        f = {**BASE, "filing_status": "hoh", "wages_w2": 50000,
             "dependents": [{"first_name": "Ava", "last_name": "D", "date_of_birth": "2026-02-01", "relationship": "daughter",
                             "months_lived_with_you": 11, "us_citizen": True, "has_valid_ssn": True}]}
        r = run(f)
        self.assertTrue(any("Trump account: Ava can get the $1,000" in n for n in r["notes"]))


if __name__ == "__main__":
    unittest.main()
