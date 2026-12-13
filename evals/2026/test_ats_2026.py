"""IRS MeF ATS tax year 2026 (draft scenarios), worked by hand: the 2026 draft estimate must match each expected line.
Lines left out are listed with their reason in each scenario's "differences"."""
import glob, json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli  # noqa: E402


class Ats2026(unittest.TestCase):
    def test_scenarios(self):
        for p in sorted(glob.glob(os.path.join(HERE, "ats", "scenario-*.json"))):
            fx = json.load(open(p))
            with tempfile.TemporaryDirectory() as d:
                fp = os.path.join(d, "f.json")
                json.dump({"tax_year": fx["tax_year"], **fx["facts"]}, open(fp, "w"))
                e = cli.estimate(fp, d)
                r = json.load(open(e["result"]))["result"]
            got = dict(r["lines"])
            got["schedule_h_8"] = (r.get("schedule_h") or {}).get("8")
            got["schedule_3_5a"] = (r.get("energy_credits") or {}).get("5a")
            got["form_2441_credit"] = r.get("child_care_credit")
            got["education_nonrefundable"] = r.get("education_credits")
            for line, want in fx["expected"].items():
                with self.subTest(scenario=fx["id"], line=line):
                    self.assertEqual(int(float(got[line])), want)


if __name__ == "__main__":
    unittest.main()
