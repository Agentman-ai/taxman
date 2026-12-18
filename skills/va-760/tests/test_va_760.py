"""Virginia Form 760: every expected amount below was worked by hand from the 2025 Form 760 instructions, the 2025
Virginia Schedule A instructions and the 2025 tax rate schedule (the arithmetic is in each comment)."""
import json, os, sys, unittest
from decimal import Decimal
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ny-it203", "calc"))
import va_760 as m
import pipeline
from agentman_taxman.cli import from_w2s

C = m.load_rules(2025)


def case(name, facts=None, **va):
    f = facts or json.load(open(os.path.join(HERE, "data", name)))
    f["virginia"] = {**f.get("virginia", {}), **va}
    fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
    others = {}
    if f.get("new_york"):
        import ny_it203
        others["NY"] = ny_it203.run(f, fed, 2025)
    return f, m.run(f, fed, 2025, others)


def lines(r, *ks):
    return tuple(r["lines"][k] for k in ks)


class Rules(unittest.TestCase):
    def test_tax_table_and_schedule(self):
        # Table rows ("at least / less than"): 0-25 $0, 17,487-17,522 $749. Above the table: $720 + 5.75% over
        # $17,000, e.g. 133,510 -> 720 + 6,699.33 = 7,419; 3,000 exactly is in the table at $60
        for x, want in ((0, 0), (24, 0), (25, 1), (3000, 60), (17520, 749), (98355, 5397), (98356, 5398), (133510, 7419)):
            self.assertEqual(m.tax_on(x, 2025, C), want, x)

    def test_table_matches_schedule(self):
        rows = json.load(open(os.path.join(HERE, "..", "rules", "2025", "tax_table.json")))["rows"]
        for lo, hi, t in rows[::97]:
            mid = (lo + hi) / 2
            s = 0.02 * mid if mid <= 3000 else 60 + 0.03 * (mid - 3000) if mid <= 5000 else 120 + 0.05 * (mid - 5000) if mid <= 17000 else 720 + 0.0575 * (mid - 17000)
            self.assertEqual(t, int(s + 0.5), (lo, hi))

    def test_locality(self):
        self.assertEqual(m.locality({"locality": "Arlington County"}, 2025), ("013", "0.06"))
        self.assertEqual(m.locality({"locality": "810"}, 2025), ("810", "0.06"))
        self.assertEqual(m.locality({"locality": "Williamsburg"}, 2025), ("830", "0.07"))
        self.assertEqual(m.locality({"locality": "Roanoke City"}, 2025), ("770", "0.053"))
        self.assertEqual(m.locality({}, 2025), (None, None))


class Households(unittest.TestCase):
    def test_arlington_couple(self):
        f, r = case("arlington_mfj.json")
        # AGI 158,300 (wages 157,000 + interest 1,300). Schedule ADJ: Treasury interest 500 subtracted; Commonwealth
        # Savers 5,000 limited to 4,000 (code 104). VAGI 157,800 - 17,500 - 3 x 930 - 4,000 = 133,510; tax 7,419.
        # STA: separate VAGI 95,400 / 62,400 (wages each, interest and the subtraction split); less 930 each, the
        # smaller (61,470) is over 17,000 and taxable income over 34,000: $259. 7,160 - 7,000 withheld = 160 due
        self.assertEqual(r["schedule_adj"]["8a_code"], "104")
        self.assertEqual(lines(r, "1", "7", "9", "11", "12", "13", "15", "16", "17", "17_spouse_vagi", "18", "35"),
                         (158300, 500, 157800, 17500, 2790, 4000, 133510, 7419, 259, 62400, 7160, 160))
        self.assertEqual(r["lines"]["locality_code"], "013")

    def test_richmond_retiree(self):
        f, r = case("richmond_retiree_single.json")
        # AGI 59,800 = pension 40,000 + taxable Social Security 19,800. Adjusted federal AGI 59,800 - 19,800 =
        # 40,000, under $50,000: full $12,000 age deduction. VAGI 59,800 - 12,000 - 19,800 = 28,000; less 8,750
        # and 930 + 800 (65 or older) = 17,520; tax (table) 749. Use tax: 400 x 6% (Richmond) = 24.
        # 1,500 withheld - 749 - 24 = refund 727
        self.assertEqual(lines(r, "4", "5", "9", "12", "15", "16", "33", "36"), (12000, 19800, 28000, 1730, 17520, 749, 24, 727))
        self.assertEqual(r["option"], "age")

    def test_norfolk_eitc(self):
        f, r = case("norfolk_eitc_hoh.json")
        # 21,000 - 8,750 - 3 x 930 = 9,460; tax 120 + 5% x 4,460 = 343. Federal EIC 7,152 x 20% = 1,430 refundable,
        # better than the low-income credit (3 x $300 = 900, limited to the 343 tax). 150 + 1,430 - 343 = 1,237
        self.assertEqual(lines(r, "15", "16", "23", "36"), (9460, 343, 1430, 1237))
        self.assertTrue(r["adj_credit"]["refundable"])

    def test_alexandria_itemizer_and_osc(self):
        f, r = case("alexandria_itemizer.json")
        # Federal itemized, so Virginia Schedule A: taxes 11,500 + 6,000 = 17,500, mortgage 24,000, charity 5,000 =
        # 46,500; Line 18 takes back the 11,500 income tax: 35,000. 210,000 - 35,000 - 930 = 174,070; tax 720 +
        # 5.75% x 157,070 = 9,752. OSC: 20,000 / 174,070 = 11.5%; 9,752 x 11.5% = 1,121, limited to NJ's 600.
        # 11,500 + 600 - 9,752 = 2,348
        A, O = r["schedule_a"], r["osc"]
        self.assertEqual((A["7"], A["17"], A["18"], A["19"]), (17500, 46500, 11500, 35000))
        self.assertEqual((O["rows"][0]["8"], O["rows"][0]["9"], O["21"]), (Decimal("11.5"), 1121, 600))
        self.assertEqual(lines(r, "10", "11", "15", "16", "24", "36"), (35000, 0, 174070, 9752, 600, 2348))

    def test_limited_itemized_deductions(self):
        f = json.load(open(os.path.join(HERE, "data", "alexandria_itemizer.json")))
        f["w2s"][0].update(box1=400000, box5=400000, box16_state_wages=400000)
        f, r = case(None, f)
        # AGI 400,000 is 67,300 over the $332,700 single threshold: 3% = 2,019, less than 80% of 46,500 (37,200).
        # 2,019 / 46,500 = 0.043; Line 17 = 46,500 - 2,019 = 44,481; Line 18 = 11,500 - 11,500 x 0.043 (494.50 ->
        # 495) = 11,005; Virginia itemized deductions 33,476
        W, A = r["schedule_a"]["worksheet"], r["schedule_a"]
        self.assertEqual((W["8"], W["9"], W["11"], A["17"], A["18"], A["19"]), (2019, 2019, Decimal("0.043"), 44481, 11005, 33476))

    def test_roanoke_retirees(self):
        f, r = case("roanoke_retirees.json")
        # AGI 117,700 = pensions 82,000 + taxable Social Security 35,700. Adjusted federal AGI 82,000 is 7,000 over
        # $75,000: 2 x 12,000 - 7,000 = 17,000, 8,500 each. VAGI 117,700 - 17,000 - 35,700 = 65,000. Exemptions
        # 2 x 930 + 3 x 800 (both 65 or older, spouse blind) = 4,260. 65,000 - 17,500 - 4,260 = 43,240; tax 2,229.
        # STA: spouse VAGI = IRA 30,000 + her share of taxable Social Security (14/42 x 35,700 = 11,900) - 8,500 -
        # 11,900 = 21,500; less 2,530 = 18,970, over 17,000: $259. 3,000 - 1,970 = refund 1,030
        self.assertEqual(lines(r, "4_you", "4_spouse", "9", "12", "15", "16", "17", "17_spouse_vagi", "36"),
                         (8500, 8500, 65000, 4260, 43240, 2229, 259, 21500, 1030))

    def test_age_deduction_or_eitc(self):
        f, r = case("lynchburg_grandparent.json")
        # Age deduction route: VAGI 18,000 - 12,000 = 6,000, under the threshold: tax 0, refund 300. Credit route
        # (no age deduction): 18,000 - 8,750 - 2 x 930 - 800 = 6,590, tax 199; federal EIC 4,328 x 20% = 866
        # refundable; refund 300 + 866 - 199 = 967. The credit route is kept
        self.assertEqual(r["option"], "credit")
        self.assertEqual(lines(r, "4", "15", "16", "23", "36"), (0, 6590, 199, 866, 967))

    def test_low_income_credit(self):
        f = {"tax_year": 2025, "filing_status": "single", "digital_assets": False, "names": {"taxpayer_first": "Owen", "taxpayer_last": "Pike"},
             "ssns": {"taxpayer": ""}, "address": {"street": "1 Main St", "city": "Lynchburg", "state": "VA", "zip": "24504"},
             "taxpayer_date_of_birth": "1985-05-05", "interest": [{"payer": "Bank", "box1_interest": 13000}], "virginia": {"locality": "Lynchburg City", "use_tax": 0}}
        f, r = case(None, f)
        # VAGI 13,000 is at most the $15,650 guideline for one: $300, limited to the 70 tax (13,000 - 8,750 - 930 = 3,320)
        self.assertEqual(lines(r, "15", "16", "23", "35"), (3320, 70, 70, 0))
        self.assertFalse(r["adj_credit"]["refundable"])

    def test_military(self):
        f, r = case("arlington_mfj.json", military_benefits={"taxpayer": 52000}, basic_military_pay={"spouse": 20000})
        # Code 60 limited to 40,000; code 38: 15,000 - (20,000 - 15,000) = 10,000. Subtractions 500 + 50,000
        J = r["schedule_adj"]
        self.assertEqual((J["6b_code"], J["6b"], J["6c_code"], J["6c"], J["7"]), ("60", 40000, "38", 10000, 50500))

    def test_open_items(self):
        f, r = case("arlington_mfj.json", locality=None, use_tax=None)
        self.assertEqual({o["gap_id"] for o in r["open_items"]}, {"va_locality", "va_use_tax"})

    def test_checklist(self):
        f, r = case("arlington_mfj.json")
        c = m.review_checklist(r, f)
        self.assertIn("(013)", c[0])
        self.assertIn("P.O. BOX 760", c[2])


if __name__ == "__main__":
    unittest.main()
