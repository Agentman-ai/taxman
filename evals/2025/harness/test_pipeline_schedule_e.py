"""Schedule E and Form 8582 end to end. AGI, SE tax, QBI and NIIT also matched by PolicyEngine (rental income as an input)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_rental_income_with_depreciation(self):
        # 24,000 - (1,200 + 8,000 + 1,500 + 3,000 + 275,000 / 27.5) = 300
        r = run("single-rental-income-depreciation")
        self.assertEqual((r["schedule_e"]["part_i"][0]["18"], r["schedule_e"]["lines"]["41"], r["values"]["agi"], r["form_8582"]), (10000, 300, 70300, None))
    def test_new_rental_first_year(self):
        # 220,000 / 27.5 x 8.5 / 12 = 5,667; loss 5,667 allowed in full, Form 8582 not required (exception)
        r = run("single-new-rental-first-year-loss")
        self.assertEqual((r["schedule_e"]["part_i"][0]["form_4562_line_19"]["g"], r["schedule_e"]["lines"]["41"], r["form_8582"]["required"], r["values"]["agi"]), (5667, -5667, False, 54333))
    def test_phaseout(self):
        # MAGI 120,000: (150,000 - 120,000) x 50% = 15,000 of a 30,000 loss; 15,000 to 2026
        r = run("mfj-rental-loss-phaseout")
        self.assertEqual((r["form_8582"]["lines"]["8"], r["schedule_e"]["lines"]["25"], r["form_8582"]["unallowed_to_2026"], r["values"]["agi"]), (15000, -15000, {"E1:Pine Ct": 15000}, 105000))
    def test_no_allowance_carryforward(self):
        # MAGI 200,000: no allowance; A's 12,000 loss + 3,000 prior absorbs B's 5,000 income; 10,000 to 2026
        r = run("mfj-two-rentals-no-allowance-carryforward")
        L = r["schedule_e"]["lines"]
        self.assertEqual((L["24"], L["25"], L["26"], r["form_8582"]["unallowed_to_2026"], r["values"]["agi"]), (5000, -5000, 0, {"E1:A Street": 10000}, 200000))
    def test_k1_se_and_qbi(self):
        # SE 60,000 x 0.9235 x 15.3% = 8,478; QBI (60,000 - 4,239) + 20,000 = 75,761 x 20% = 15,152 > 20% x 60,011 = 12,002.20
        r = run("single-k1-partner-se-and-s-corp-qbi")
        self.assertEqual((r["values"]["other_taxes"], r["values"]["agi"], r["values"]["business_income_deduction"]), (8478, 75761, "12002.2"))
    def test_passive_k1_rental_royalty_niit(self):
        # NII 15,000 rent + 5,000 royalty + 25,000 passive K-1 = 45,000 x 3.8% = 1,710
        r = run("mfj-passive-k1-rental-royalty-niit")
        self.assertEqual((r["schedule_e"]["lines"]["41"], r["form_8960"]["4c"], r["form_8960"]["17"]), (45000, 45000, 1710))
    def test_trust_es_payment(self):
        r = run("single-trust-k1-estimated-payment")
        self.assertEqual((r["schedule_e"]["lines"]["37"], r["values"]["agi"], r["values"]["estimated_payments"]), (4000, 54000, 500))
    def test_personal_use_days(self):
        # 12,000 - 13,000 x 63/70 = 300
        r = run("single-condo-personal-use-days")
        self.assertEqual((r["schedule_e"]["lines"]["41"], r["values"]["agi"]), (300, 80300))
if __name__ == "__main__": unittest.main()
