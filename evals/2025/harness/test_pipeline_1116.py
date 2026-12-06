"""Form 1116 households checked by hand (PolicyEngine has no Form 1116 limitation).
Expected values are worked out below from the 2025 Form 1116 line formulas."""
import json, os, sys, unittest
from decimal import Decimal, ROUND_HALF_UP
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def r0(x): return int(Decimal(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_single_fund(self):
        # wages 90,000 + fund dividends 12,000 = AGI and gross income 102,000; std 15,750; TI 86,250; tax 13,265 (QDCG worksheet)
        # passive: 1a 10,000; 3f 10,000/102,000 = 0.0980; 3g 15,750 x 0.0980 = 1,544; line 7 = 8,456
        # 19 = 8,456/86,250; 21 = 13,265 x that = 1,301; tax paid 800 < 1,301 -> credit 800
        r = run("single-intl-fund-form-1116"); L = r["form_1116"]["forms"]["passive"]
        self.assertEqual((L["3f"], L["3g"], L["7"], L["18"], L["20"]), ("0.0980", 1544, 8456, 86250, 13265))
        self.assertEqual(L["21"], r0(Decimal(13265) * Decimal(8456) / Decimal(86250)))
        self.assertEqual((r["foreign_tax_credit"], r["form_1116"]["adjustment_exception"]["qualifies"]), (800, True))
    def test_mfj_wages_and_fund(self):
        # AGI 154,000; std 31,500; TI 122,500; tax 16,498
        # general: 1a 30,000; 3f 0.1948; 3g 6,136; line 7 23,864; 21 = 16,498 x 23,864/122,500 = 3,214 < 6,000 paid
        # passive: 1a 3,500; 3f 0.0227; 3g 715; line 7 2,785; 21 = 375 > 250 paid
        r = run("mfj-foreign-wages-and-fund-1116"); g = r["form_1116"]["forms"]["general"]; p = r["form_1116"]["forms"]["passive"]
        self.assertEqual((g["3f"], g["3g"], g["7"], g["21"], g["24"]), ("0.1948", 6136, 23864, r0(Decimal(16498) * Decimal(23864) / Decimal(122500)), 3214))
        self.assertEqual((p["3f"], p["3g"], p["7"], p["21"], p["24"]), ("0.0227", 715, 2785, 375, 250))
        self.assertEqual((r["form_1116"]["part_iv"]["32"], r["foreign_tax_credit"], r["form_1116"]["excess_foreign_tax"]), (3464, 3464, {"general": 2786}))
if __name__ == "__main__": unittest.main()
