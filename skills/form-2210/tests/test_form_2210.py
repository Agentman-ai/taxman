import os, sys, unittest
from decimal import Decimal as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_2210 as m
C = m.load_rules(2025)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tax-computation", "calc"))
import tax_computation as tc
TAXFN = lambda t: tc.tax_on(t, "single", tc.load_rules(2025))


def base(**k):
    f = {"filing_status": "single", "tax_after_credits": 20000, "other_taxes": 0, "refundable_credits": 0, "withholding": 8000,
         "prior_year_tax": 12000, "prior_year_agi": 100000}
    f.update(k)
    return f


class TInstructions(unittest.TestCase):
    """Examples in the 2025 Instructions for Form 2210."""
    def test_example_1_line_11(self):
        # $1,000 overpayment applied (April 15), $4,000 withheld, $500 paid September 15, 2025 and January 15, 2026
        cols = m.section_a(10000, 4000, [("2025-04-15", 1000), ("2025-09-15", 500), ("2026-01-15", 500)], C)
        self.assertEqual([c["11"] for c in cols], [D(2000), D(1000), D(1500), D(1500)])

    def test_examples_3_and_4_payment_application(self):
        # installments of $4,000; payments 4/30 $2,000, 6/15 $3,000, 9/15 $4,000, 1/15 $4,000
        pays = [("2025-04-30", 2000), ("2025-06-15", 3000), ("2025-09-15", 4000), ("2026-01-15", 4000)]
        cols = m.section_a(16000, 0, pays, C)
        self.assertEqual([c["17"] for c in cols], [D(4000), D(3000), D(3000), D(3000)])
        rows, _ = m.penalty_worksheet(cols, pays, C)
        a = [(r["amount"], r["paid"]) for r in rows if r["column"] == "a"]
        self.assertEqual(a, [(D(2000), "2025-04-30"), (D(2000), "2025-06-15")])        # 04/30 $2,000 and 06/15 $2,000 on line 1b (a)
        self.assertEqual([p["days"] for r in rows if r["column"] == "a" for p in r["periods"]], [15, 61])   # Example 4: 15 and 61
        self.assertEqual([(r["amount"], r["paid"]) for r in rows if r["column"] == "b"], [(D(3000), "2025-09-15")])
        self.assertEqual([(r["amount"], r["paid"]) for r in rows if r["column"] == "c"], [(D(3000), "2026-01-15")])
        self.assertEqual([(r["amount"], r["paid"]) for r in rows if r["column"] == "d"], [(D(3000), None)])   # nothing on line 1b (d)

    def test_table_2_total_days(self):
        cols = [{"17": D(1000)} for _ in range(4)]
        rows, _ = m.penalty_worksheet(cols, [], C)
        self.assertEqual([[p["days"] for p in r["periods"]] for r in rows], [[76, 92, 92, 105], [15, 92, 92, 105], [15, 92, 105], [90]])

    def test_calendar_example_and_weekend_rule(self):
        # June 15 (61) to November 4 (203): 142 days late
        self.assertEqual((m.date(2025, 11, 4) - m.date(2025, 6, 15)).days, 142)
        # June 15, 2025 was a Sunday: a payment on Monday June 16 counts as made June 15
        self.assertEqual(m.effective_date("2025-06-16", C["due_dates"]["value"]), m.date(2025, 6, 15))
        self.assertEqual(m.effective_date("2025-06-17", C["due_dates"]["value"]), m.date(2025, 6, 17))


class TPartI(unittest.TestCase):
    def test_under_1000_and_prior_year_exceptions(self):
        self.assertEqual(m.run(base(tax_after_credits=8900), 2025)["penalty"], 0)                    # line 7 = 900
        self.assertEqual(m.run(base(prior_year_no_liability=True), 2025)["penalty"], 0)
        r = m.run(base(withholding=12000), 2025)                                                     # line 6 = line 9
        self.assertEqual((r["penalty"], r["lines"]["9"]), (0, D("12000.00")))

    def test_110_percent_and_box_e(self):
        L = m.run(base(prior_year_agi=150001), 2025)["lines"]
        self.assertEqual((L["5"], L["8"], L["9"]), (D("18000.00"), D("13200.00"), D("13200.00")))
        L = m.run(base(filing_status="mfs", prior_year_agi=75001), 2025)["lines"]
        self.assertEqual(L["8"], D("13200.00"))
        self.assertIn("E", m.run(base(joint_one_year_only=True), 2025)["boxes"])
        L = m.run(base(prior_year_return_full_year=False), 2025)["lines"]
        self.assertEqual((L["9"], "8" in L), (D("18000.00"), False))

    def test_refer_outs(self):
        self.assertFalse(m.run(base(annualized_income=True), 2025)["ready"])
        self.assertFalse(m.run(base(farmer_or_fisher=True), 2025)["ready"])


class THandWorked(unittest.TestCase):
    """Worked by hand from the lines: line 4 20,000, withholding 8,000, 2024 tax 12,000 (line 9 12,000, installments 3,000),
    no estimated payments, balance paid with the return on April 15, 2026."""
    def test_penalty(self):
        r = m.run(base(balance_paid_with_return={"date": "2026-04-15", "amount": 12000}), 2025)
        cols = r["lines"]["part_iii"]
        self.assertEqual([c["17"] for c in cols], [D(1000), D(2000), D(3000), D(3000)])
        self.assertEqual([c["16"] for c in cols], [D(0), D(0), D(0), D(1000)])
        # a: 1,000 x 7% x 365/365 = 70.00; b: 2,000 x 7% x (15+92+92+105)/365 = 116.60;
        # c: 3,000 x 7% x (15+92+105)/365 = 121.97; d: 3,000 x 7% x 90/365 = 51.78
        per = {row["column"]: sum(p["penalty"] for p in row["periods"]) for row in r["worksheet"]}
        self.assertEqual(per, {"a": D("70.00"), "b": D("116.60"), "c": D("121.97"), "d": D("51.78")})
        self.assertEqual((r["penalty_before_waiver"], r["penalty"], r["gives_lines"]["form_1040.line_38"]), (D("360.35"), 360, 360))
        self.assertEqual(r["boxes"], [])

    def test_estimated_payment_shortens_the_penalty(self):
        # 3,000 paid July 31, 2025 pays column (a)'s 1,000 (107 days) and 2,000 of column (b) (46 days)
        r = m.run(base(estimated_payments=[{"date": "2025-07-31", "amount": 3000}],
                       balance_paid_with_return={"date": "2026-04-15", "amount": 9000}), 2025)
        a = [x for x in r["worksheet"] if x["column"] == "a"]
        self.assertEqual([(x["amount"], [p["days"] for p in x["periods"]]) for x in a], [(D(1000), [76, 31])])
        b = [x for x in r["worksheet"] if x["column"] == "b"]
        self.assertEqual([(x["amount"], [p["days"] for p in x["periods"]]) for x in b], [(D(2000), [15, 31])])

    def test_waivers(self):
        r = m.run(base(waiver="full"), 2025)
        self.assertEqual((r["penalty"], r["boxes"], r["file_form_2210"]), (0, ["A"], True))
        r = m.run(base(waiver=100, balance_paid_with_return={"date": "2026-04-15", "amount": 12000}), 2025)
        self.assertEqual((r["penalty"], r["boxes"]), (260, ["B"]))

    def test_return_filed_by_january_31(self):
        # paid with a return filed January 20, 2026: in column (d), so no column (d) underpayment
        r = m.run(base(balance_paid_with_return={"date": "2026-01-20", "amount": 12000}), 2025)
        self.assertEqual(r["lines"]["part_iii"][3]["17"], D(0))


class TScheduleAI(unittest.TestCase):
    def test_december_income_box_c(self):
        # 100,000 of income in December, nothing withheld, 2024 tax 2,000 (line 9 2,000). Schedule AI: columns (a)-(c) 0, column (d)
        # line 26 = 500 x 4 = 2,000 -> line 27 2,000 due January 15, 2026: 2,000 x 7% x 90/365 = 34.52 (regular method 93.01)
        P = [{"income": 0}, {"income": 0}, {"income": 0}, {"income": 100000}]
        f = {"filing_status": "single", "tax_after_credits": 13455, "withholding": 0, "prior_year_tax": 2000, "prior_year_agi": 30000,
             "estimated_payments": [], "balance_paid_with_return": {"date": "2026-04-15", "amount": 13455},
             "annualized_income": {"periods": P, "standard_deduction": 15750}}
        r = m.run(f, 2025, TAXFN)
        self.assertEqual(([str(x["27"]) for x in r["lines"]["schedule_ai"]], r["penalty_before_waiver"], r["penalty"], r["boxes"], r["file_form_2210"]),
                         (["0", "0", "0", "2000.00"], D("34.52"), 35, ["C"], True))
        f.pop("annualized_income")
        self.assertEqual(m.run(f, 2025)["penalty"], 93)

    def test_self_employment_part_ii(self):
        # net profit 5,000 / 10,000 / 20,000 / 80,000 by period, no wages: column (a) line 28 4,618, 33 = 0.496 x 4,618 = 2,291,
        # 35 = 0.116 x 4,618 = 536, 36 2,827; SE deduction 2,827 / 8 = 353; line 3 = 4,647 x 4 = 18,588; column (d) line 36 11,304
        # (Schedule SE: 73,880 x 15.3%); installments add up to line 9
        ai = {"periods": [{"income": v, "se_net_profit": v} for v in (5000, 10000, 20000, 80000)], "standard_deduction": 15750}
        cols, inst = m.schedule_ai(ai, 10000, C, TAXFN)
        a, d = cols[0], cols[3]
        self.assertEqual((a["28"], a["33"], a["35"], a["36"], a["se_deduction"], a["3"], a["13"], a["17"]), (4618, 2291, 536, 2827, 353, 18588, 2838, 3111))
        self.assertEqual((d["36"], d["se_deduction"], [str(x) for x in inst], sum(inst)),
                         (11304, 5652, ["699.98", "1122.07", "1860.08", "6317.87"], D("10000.00")))

    def test_qbi_on_annualized_amounts(self):
        # column (a): QBI = (5,000 - 353) x 4 = 18,588; taxable income before QBI 18,588 - 15,750 = 2,838; line 9 = 20% x 2,838 = 568
        ai = {"periods": [{"income": v, "se_net_profit": v} for v in (5000, 10000, 20000, 80000)], "standard_deduction": 15750, "qbi_from_se": True}
        cols, _ = m.schedule_ai(ai, 10000, C, TAXFN)
        self.assertEqual((cols[0]["9"], cols[0]["13"], cols[3]["9"], cols[3]["13"]), (568, 2270, 11720, 46878))

    def test_capital_gains_refer_out(self):
        f = {"filing_status": "single", "tax_after_credits": 5000, "prior_year_tax": 2000, "estimated_payments": [],
             "annualized_income": {"periods": [{"income": 1, "net_capital_gain": 5}] * 4, "standard_deduction": 15750}}
        self.assertFalse(m.run(f, 2025, TAXFN)["ready"])


if __name__ == "__main__":
    unittest.main()
