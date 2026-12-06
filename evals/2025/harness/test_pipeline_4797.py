"""Form 4797, Schedule D line 19 and the Schedule D Tax Worksheet, and freeing suspended passive losses on a sale.
Tax and NIIT also matched by PolicyEngine-US (unrecaptured section 1250 gain as an input)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_rental_sale_gain(self):
        # depreciation 55,417 before 2025 + 275,000 / 27.5 x 7.5 / 12 = 6,250 in 2025 = 61,667
        # building 360,000 - (296,600 - 61,667) = 125,067; land 34,600; line 7 159,667 to Schedule D; appliances 1,000 ordinary
        r = run("single-rental-sale-unrecaptured-1250")
        L = r["form_4797"]["lines"]
        self.assertEqual((r["schedule_e"]["part_i"][0]["18"], L["32"], L["7"], L["18b"]), (6250, 125067, 159667, 1000))
        self.assertEqual((r["schedule_d_lines"]["11"], r["schedule_d_lines"]["19"]), (159667, 61667))
        # the sale's gain frees the 4,000 suspended loss (overall gain): Schedule E line 26 = 1,950 - 4,000
        self.assertEqual((r["schedule_e"]["lines"]["26"], r["form_8582"]["allowed"], r["values"]["agi"]), (-2050, {"E1:Oak St": 4000}, 278617))
        # Schedule D Tax Worksheet: 98,000 at 15% + tax on 164,867 (32,415) = 47,115; NII 158,617 over 78,617 excess -> 2,987
        self.assertEqual((r["tax_method"], r["values"]["tax"], r["form_8960"]["17"]), ("schedule_d_tax_worksheet", 47115, 2987))
    def test_sale_overall_loss_frees_all(self):
        # net -10,000, prior 30,000, gain 5,000: overall -35,000 is nonpassive, so all 40,000 is deducted
        r = run("mfj-rental-sale-overall-loss-frees-suspended")
        self.assertEqual((r["schedule_e"]["lines"]["26"], r["form_8582"]["required"], r["schedule_d_lines"]["19"], r["values"]["agi"]), (-40000, False, 5000, 145000))
if __name__ == "__main__": unittest.main()
