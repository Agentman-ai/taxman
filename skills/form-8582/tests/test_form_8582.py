import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8582 as m

def A(i, net, part="IV", prior=0):
    return {"id": i, "name": i, "part": part, "net": net, "prior_unallowed": prior, "report_on": "Schedule E, line 22"}

def run(acts, magi, st="single", **kw):
    return m.run({"filing_status": st, "magi": magi, "activities": acts, **kw}, 2025)

class T(unittest.TestCase):
    def test_phaseout_half(self):
        # 150,000 - 120,000 = 30,000 x 50% = 15,000 allowed of a 30,000 loss
        r = run([A("A", -30000)], 120000)
        L = r["lines"]
        self.assertEqual((L["1d"], L["3"], L["4"], L["7"], L["8"], L["9"], L["11"]), (-30000, -30000, 30000, 30000, 15000, 15000, 15000))
        self.assertEqual((r["allowed"]["A"], r["unallowed_to_2026"]["A"], r["required"]), (15000, 15000, True))

    def test_exception_no_form(self):
        r = run([A("A", -10000)], 90000)
        self.assertEqual((r["allowed"]["A"], r["required"], r["exception_applies"]), (10000, False, True))

    def test_magi_over_150000(self):
        r = run([A("A", -10000)], 160000)
        self.assertEqual((r["lines"]["9"], r["allowed"]["A"], r["unallowed_to_2026"]["A"]), (0, 0, 10000))

    def test_two_rentals_income_offsets(self):
        # 1d = -15,000; MAGI 130,000 -> line 8 10,000; unallowed 5,000 all on A; A allowed 15,000 (5,000 against B's income + 10,000)
        r = run([A("A", -20000), A("B", 5000)], 130000)
        self.assertEqual((r["lines"]["9"], r["lines"]["10"], r["lines"]["11"]), (10000, 5000, 15000))
        self.assertEqual((r["allowed"]["A"], r["unallowed_to_2026"]["A"], r["allowed"]["B"]), (15000, 5000, 0))
        self.assertEqual(r["part_vi"][0]["c"], 10000)

    def test_mixed_parts_no_allowance(self):
        # line 3 = -12,000 + (4,000 - 6,000 - 2,000) = -16,000; line 10 = 4,000; unallowed 16,000 by 12,000 : 8,000
        r = run([A("R", -12000), A("K1inc", 4000, "V"), A("K1loss", -6000, "V", prior=2000)], 200000)
        self.assertEqual((r["lines"]["3"], r["lines"]["9"], r["lines"]["10"], r["lines"]["11"]), (-16000, 0, 4000, 4000))
        self.assertEqual((r["unallowed_to_2026"]["R"], r["unallowed_to_2026"]["K1loss"]), (9600, 6400))
        self.assertEqual((r["allowed"]["R"], r["allowed"]["K1loss"], r["allowed"]["K1inc"]), (2400, 1600, 0))
        self.assertTrue(r["required"])

    def test_prior_loss_freed_by_income(self):
        r = run([A("A", 9000, prior=6000)], 200000)
        self.assertEqual((r["lines"]["3"], r["allowed"]["A"], r["unallowed_to_2026"]), (3000, 6000, {}))
        self.assertTrue(r["required"])     # prior-year unallowed losses: no exception

    def test_mfs_lived_together_no_allowance(self):
        r = run([A("A", -8000)], 30000, st="mfs", lived_apart_all_year=False)
        self.assertEqual((len(r["part_v"]), r["lines"]["9"], r["allowed"]["A"]), (1, 0, 0))

    def test_mfs_lived_apart(self):
        # 75,000 - 60,000 = 15,000 x 50% = 7,500 (cap 12,500)
        r = run([A("A", -20000)], 60000, st="mfs", lived_apart_all_year=True)
        self.assertEqual((r["lines"]["5"], r["lines"]["8"], r["lines"]["9"], r["allowed"]["A"]), (75000, 7500, 7500, 7500))

    def test_cap_25000(self):
        r = run([A("A", -40000)], 50000)
        self.assertEqual((r["lines"]["8"], r["lines"]["9"], r["unallowed_to_2026"]["A"]), (25000, 25000, 15000))

    def test_magi_helper(self):
        # Form 8582 instructions example: AGI 92,000 with taxable social security 5,500 -> 86,500
        self.assertEqual(m.modified_agi(92000, taxable_social_security=5500), 86500)

    def test_passive_credits_go_to_8582_cr(self):
        r = run([A("A", -1000)], 50000, passive_credits=True)   # limited by form-8582-cr; here they only rule out the rental-only exception
        self.assertTrue(r["ready"]); self.assertTrue(r["required"])

class TDisposition(unittest.TestCase):
    def test_entire_disposition_overall_loss_is_nonpassive(self):
        # net -5,000, prior 20,000, Form 4797 gain 10,000: overall -15,000, so all 25,000 of losses are allowed outside the limits
        a = {**A("A", -5000, prior=20000), "entire_disposition": True, "disposition_gain": 10000}
        r = run([a, A("B", -10000)], 200000)
        self.assertEqual((r["allowed"]["A"], r["nonpassive_dispositions"]["A"], r["allowed"]["B"], r["unallowed_to_2026"]["B"]), (25000, -15000, 0, 10000))

    def test_entire_disposition_overall_gain_frees_other_losses(self):
        # A sold: 30,000 gain - 2,000 loss - 8,000 prior = +20,000 overall; with B's 15,000 loss line 1d is 5,000: all allowed
        a = {**A("A", -2000, prior=8000), "entire_disposition": True, "disposition_gain": 30000}
        r = run([a, A("B", -15000)], 200000)
        self.assertEqual((r["lines"]["1a"], r["lines"]["1d"], r["lines"]["3"], r["allowed"]["A"], r["allowed"]["B"]), (30000, 5000, 5000, 10000, 15000))

class TPub527(unittest.TestCase):
    """Special allowance examples in Pub. 527 (2025), chapter 5."""
    def test_wages_40000_loss_3500_with_passive_income(self):
        # 2,000 of passive income and a 3,500 rental loss with active participation: all 3,500 deducted (2,000 against the income, 1,500 against wages)
        r = run([A("A", -3500), A("B", 2000)], 40000)
        self.assertEqual((r["allowed"]["A"], sum(r["unallowed_to_2026"].values()) if r["unallowed_to_2026"] else 0), (3500, 0))
    def test_salary_42300_loss_4000(self):
        r = run([A("A", -4000)], 44000)
        self.assertEqual(r["allowed"]["A"], 4000)

if __name__ == "__main__":
    unittest.main()
