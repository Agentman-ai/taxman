"""Premium tax credit and Schedule 3 Part II households end to end, checked by hand."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_net_ptc(self):
        # 40,000 / 15,060 = 265 -> 0.0460; 8a 1,840; 7,200 - 1,840 = 5,360 allowed; APTC 4,800 -> Schedule 3 line 9 = 560
        r = run("single-marketplace-net-ptc")
        self.assertEqual((r["form_8962"]["24"], r["schedule_3_part_ii"]["9"], r["values"]["payments_total"]), (5360, 560, 560))
    def test_excess_aptc_raises_line_18(self):
        # family of 3, 367% -> 0.0768; allowed 10,704; APTC 13,500 -> repay 2,796 (limit 3,250) on Schedule 2 line 1a
        r = run("mfj-kid-marketplace-excess-aptc"); v = r["values"]
        self.assertEqual((r["excess_aptc_repayment"], v["tax_plus_additional"], v["child_credits"], v["total_tax"]), (2796, 7146 + 2796, 2200, 7146 + 2796 - 2200))
    def test_partial_year_monthly(self):
        # 401% -> 0.0850; 8b 496; 6 x min(550, 650 - 496) = 924; APTC 1,800 -> repay 876, no limit above 400%
        r = run("single-partial-year-marketplace")
        self.assertEqual((r["form_8962"]["8b"], r["form_8962"]["24"], r["form_8962"]["28"], r["excess_aptc_repayment"]), (496, 924, None, 876))
    def test_excess_ss_and_extension(self):
        # 7,440 + 5,580 = 13,020 - 10,918.20 = 2,101.80 -> 2,102; extension payment 2,000
        r = run("mfj-two-employers-excess-ss")
        self.assertEqual(r["schedule_3_part_ii"], {"9": 0, "10": 2000, "11": 2102, "15": 4102})
        self.assertEqual(r["values"]["payments_total"], 4102)
if __name__ == "__main__": unittest.main()
