"""Additional Medicare Tax and net investment income tax end to end, checked by hand (and matched by PolicyEngine)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline
def run(fid): return pipeline.run(json.load(open(os.path.join(HERE, "..", "fixtures", "households-2025", fid + ".json"))))
class T(unittest.TestCase):
    def test_single_high_wages(self):
        # box 5 300,000: 0.9% x 100,000 = 900, and the employer withheld exactly that (line 22 = 5,250 - 4,350)
        # NII 10,000 + 20,000 + 30,000 = 60,000 < MAGI excess 160,000 -> 3.8% x 60,000 = 2,280
        r = run("single-high-wages-admt-niit")
        self.assertEqual((r["form_8959"]["18"], r["form_8959"]["24"], r["form_8960"]["17"], r["values"]["other_taxes"]), (900, 900, 2280, 3180))
    def test_two_earners_underwithheld(self):
        # 180,000 + 150,000: neither employer passes $200,000, so nothing extra withheld; 0.9% x 80,000 = 720 owed
        r = run("mfj-two-earners-admt-underwithheld")
        self.assertEqual((r["form_8959"]["7"], r["form_8959"]["24"], r["form_8960"]["17"]), (720, 0, 760))
    def test_wages_and_business(self):
        # SE line 6 = 90,000 x 0.9235 = 83,115; threshold left 250,000 - 220,000 = 30,000; 0.9% x 53,115 = 478
        # employer withheld 0.9% x 20,000 = 180 on wages over $200,000 (credited on line 25c); business excluded from NII (material participation)
        r = run("mfj-wages-and-business-admt")
        self.assertEqual((r["form_8959"]["12"], r["form_8959"]["13"], r["form_8959"]["24"], r["form_8960"]["4c"], r["form_8960"]["17"]), (53115, 478, 180, 0, 190))
if __name__ == "__main__": unittest.main()
