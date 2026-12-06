"""End-to-end check for the self-employed SEP deduction (Schedule 1 line 16) and what it feeds (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch15(unittest.TestCase):
    def test_sep_health_insurance_ira(self):
        # Schedule C 120,000; SE tax 16,956, half 8,478; Pub. 560: 111,522 x 0.2 = 22,304 of the 25,000 contributed (2,696 excess);
        # Form 7206 7,200 in full; covered by a plan, MAGI 132,018 > 89,000 so the IRA deduction is 0 (7,000 nondeductible);
        # QBI 120,000 - 8,478 - 7,200 - 22,304 = 82,018 x 20% = 16,403.60; AGI 170,000 - 37,982 = 132,018; taxable income 99,864
        r = pipeline.run(load("single-consultant-sep-health-insurance-ira"))
        s1 = r["forms"]["schedule_1"]
        self.assertEqual((s1["16"], s1["17"], s1["20"], r["values"]["agi"], r["values"]["business_income_deduction"], r["values"]["taxable_income"]),
                         (22304, 7200, 0, 132018, "16403.6", 99864))
        self.assertIn("self-employed-retirement", r["skills_run"])
        self.assertEqual([x["item"] for x in r["refer_out"]], ["nondeductible_contributions"])


if __name__ == "__main__":
    unittest.main()
