"""Form 5695 households end to end: credit ordering and the tax limit (also matched against PolicyEngine)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_solar_battery_heat_pump(self):
        # Part I 30% x (25,000 + 10,000) = 10,500; Part II insulation 300 + windows 600 (cap) = 900, heat pump 2,000 (cap)
        r = run("single-solar-battery-heat-pump"); L = r["form_5695"]
        self.assertEqual((L["6b"], L["28"], L["29h"], L["32"], L["14"], L["15"]), (10500, 900, 2000, 2900, 22667 - 2900, 10500))
        self.assertEqual((r["values"]["credits_total"], r["values"]["total_tax"]), (13400, 22667 - 13400))
    def test_tax_limited_carryforward(self):
        # 9,000 credit, tax 2,946 -> 2,946 now, 6,054 to 2026
        r = run("mfj-solar-tax-limited-carryforward")
        self.assertEqual(r["energy_credits"], {"5a": 2946, "5b": 0, "carryforward_to_2026": 6054})
    def test_home_improvement_before_child_tax_credit(self):
        # 5b (2,600) is taken before the child tax credit (4,400); tax 10,146 leaves room for both
        r = run("mfj-kids-heat-pump-and-ac")
        self.assertEqual((r["energy_credits"]["5b"], r["values"]["child_credits"], r["form_5695"]["14"]), (2600, 4400, 10146 - 2600 - 4400))
        self.assertEqual(r["refer_out"], [])
if __name__ == "__main__": unittest.main()
