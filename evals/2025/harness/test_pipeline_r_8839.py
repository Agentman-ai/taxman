"""Schedule R and Form 8839 end to end. Schedule R also matched by PolicyEngine (within the $1 tax-table difference)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_schedule_r_box_2_limited_by_tax(self):
        # 5,000 - (16,000 - 7,500) / 2 = 750 x 15% = 113, limited to the tax of 26
        r = run("single-disabled-schedule-r")
        self.assertEqual((r["schedule_r"]["box"], r["schedule_r"]["20"], r["elderly_disabled_credit"], r["values"]["schedule_3_credits"]), ("2", 113, 26, 26))
    def test_schedule_r_box_6_no_tax(self):
        r = run("mfj-box6-schedule-r-no-tax")
        self.assertEqual((r["schedule_r"]["box"], r["schedule_r"]["12"], r["schedule_r"]["20"], r["elderly_disabled_credit"]), ("6", 7500, 375, 0))
    def test_adoption_full(self):
        # 17,280: 5,000 refundable (line 30), 12,280 nonrefundable after the 2,200 child tax credit
        r = run("mfj-adoption-full-credit")
        self.assertEqual((r["values"]["refundable_adoption_credit"], r["form_8839"]["18"], r["values"]["total_tax"], r["values"]["refund"]), (5000, 12280, 1418, 3582))
    def test_adoption_phaseout_special_needs(self):
        r = run("mfj-adoption-phaseout-special-needs")
        self.assertEqual((r["form_8839"]["9"], r["form_8839"]["13"], r["form_8839"]["18"]), ("0.500", 5000, 3640))
    def test_adoption_employer_benefits(self):
        # Part III excludes 10,000; credit on the other 15,000: 5,000 refundable, 10,000 limited to 10,146 - 2,200 = 7,946
        r = run("mfj-adoption-employer-benefits")
        L = r["form_8839"]
        self.assertEqual((L["29"], L["31"], L["12"], L["17"], r["adoption_carryforward_to_2026"]), (10000, 0, 15000, 7946, 2054))
    def test_adoption_carryforward(self):
        r = run("mfj-adoption-tax-limited-carryforward")
        self.assertEqual((r["form_8839"]["18"], r["adoption_carryforward_to_2026"]), (746, 11534))
if __name__ == "__main__": unittest.main()
