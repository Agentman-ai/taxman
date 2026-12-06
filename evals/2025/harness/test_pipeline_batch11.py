"""End-to-end checks for Forms 2555, 6781, 4137, 8919, 8915-F, Schedule F and Form 3800 (worked by hand)."""
import json, os, unittest
import pipeline
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures", "households-2025")
load = lambda i: json.load(open(os.path.join(FX, i + ".json")))


class TBatch11(unittest.TestCase):
    def test_2555_single(self):
        # 162,000 income less the 130,000 exclusion: AGI 32,000; taxable 16,250; Foreign Earned Income Tax Worksheet:
        # tax on 146,250 (27,947) less tax on 130,000 (24,047) = 3,900
        r = pipeline.run(load("single-expat-wages-feie-2555"))
        W = r["foreign_earned_income_tax_worksheet"]
        self.assertEqual((r["values"]["agi"], r["values"]["taxable_income"], W["3"], W["4"], W["5"], r["values"]["tax"]), (32000, 16250, 146250, 27947, 24047, 3900))

    def test_2555_joint_housing_and_child(self):
        # taxpayer: housing 34,000 - 20,800 = 13,200, all employer-provided, so line 36 13,200; exclusion 130,000 (line 43 143,200);
        # spouse: 200 days -> 0.548 x 130,000 = 71,240. AGI 290,000 - 214,440 = 75,560. CTC 2,200, no ACTC or EIC with Form 2555.
        r = pipeline.run(load("mfj-expats-housing-exclusion-child-2555"))
        T, S = r["form_2555"]["taxpayer"], r["form_2555"]["spouse"]
        self.assertEqual((T["33"], T["36"], T["43"], S["39"], S["42"], r["values"]["agi"]), (13200, 13200, 143200, "0.548", 71240, 75560))
        self.assertEqual((r["values"]["tax"], r["values"]["child_credits"], r["values"]["additional_child_credit"], r["values"]["earned_income_credit"]), (10574, 2200, 0, 0))

    def test_schedule_f(self):
        # gross 157,000, expenses 95,000: line 34 62,000; SE tax 8,760; AGI 57,620; QBI 20% of taxable income 41,870 = 8,374
        r = pipeline.run(load("single-farmer-schedule-f"))
        self.assertEqual((r["schedule_f"][0]["9"], r["schedule_f"][0]["34"], r["values"]["agi"], r["values"]["other_taxes"], r["values"]["taxable_income"]), (157000, 62000, 57620, 8760, 33496))

    def test_4137_and_8919(self):
        r = pipeline.run(load("single-server-unreported-tips-4137"))   # 6,400 unreported, 400 under $20 a month: tax on 6,000 = 459
        self.assertEqual((r["form_4137"]["taxpayer"]["4"], r["form_4137"]["taxpayer"]["13"], r["values"]["agi"], r["schedule_2_line_7"]), (6400, 459, 36400, 459))
        r = pipeline.run(load("single-misclassified-worker-8919"))     # 42,000 x 7.65% = 3,213
        self.assertEqual((r["form_8919"]["taxpayer"]["13"], r["values"]["wages_total"], r["values"]["other_taxes"]), (3213, 42000, 3213))

    def test_6781(self):
        r = pipeline.run(load("single-futures-1256-6781"))   # net 10,000: 4,000 short-term (line 4), 6,000 long-term (line 11)
        self.assertEqual((r["form_6781"]["8"], r["form_6781"]["9"], r["schedule_d_lines"]["4"], r["schedule_d_lines"]["11"], r["values"]["agi"]), (4000, 6000, 4000, 6000, 90000))

    def test_8915f(self):
        r = pipeline.run(load("mfj-disaster-ira-spread-8915f"))   # 15,000 IRA, spread: 5,000 taxable on line 4b; 15,000 on 4a
        self.assertEqual((r["form_8915_f"][0]["22"], r["values"]["ira_distributions"], r["values"]["ira_taxable"], r["values"]["agi"]), (5000, 15000, 5000, 75000))
        self.assertFalse(r["form_5329"])

    def test_3800(self):
        # 7,500 credit, 60% business: 3,000 personal (Schedule 3 line 6f), 4,500 to Form 3800 line 1y; tax 6,866 less 3,000 leaves 3,866
        # (no tentative minimum tax): line 38 3,866 on Schedule 3 line 6a; 634 carried forward
        r = pipeline.run(load("single-business-ev-3800"))
        L = r["form_3800"]
        self.assertEqual((r["form_8936"]["8"], r["form_8936"]["13"], L["6"], L["10b"], L["16"], L["38"]), (4500, 3000, 4500, 3000, 3866, 3866))
        self.assertEqual(r["values"]["tax_after_credits"], 0)


if __name__ == "__main__":
    unittest.main()
