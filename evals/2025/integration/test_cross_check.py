"""taxman compare on benchmark households: a return that matches, and one with planted errors of the kinds a
cross-check should catch (a figure counted twice, an arithmetic slip, withholding that doesn't match the W-2s,
a wrong page 1 answer, a carryover that dropped out)."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
from agentman_taxman import cli
from agentman_taxman.crosscheck import compare

FIX = os.path.join(HERE, "..", "fixtures", "households-2025")


def load(name):
    return cli.from_w2s(json.load(open(os.path.join(FIX, name + ".json")))["facts"])


def lines(facts):
    _, r, norm = cli.compute(facts, 2025)
    return {k: v for k, v in norm(r)["lines"].items() if not isinstance(v, (dict, list, bool))}


class CrossCheck(unittest.TestCase):
    def test_matching_return(self):
        f = load("mfj-wages-and-side-business")
        c = compare(f, {"tax_year": 2025, "form_1040": lines(f), "page1": {"filing_status": f["filing_status"]}}, cli.compute)
        self.assertEqual(c["verdict"], "no differences found")

    def test_planted_errors(self):
        f = load("mfj-wages-and-side-business")
        L = lines(f)
        b = dict(L)
        b["8"] = L["8"] * 2                       # business income counted twice
        for k in ("9", "11a", "11b"):
            b[k] = L[k] + L["8"]
        b["15"] = L["15"] + 12345                 # arithmetic slip
        c = compare({**f, "digital_assets": False, "prior_year": {"carryovers_out": {"capital_loss": 3000}}},
                    {"tax_year": 2025, "form_1040": b, "page1": {"digital_assets": True}, "carryovers_in": {}}, cli.compute)
        checks = {(x["check"], x.get("line") or x.get("item")) for x in c["findings"] if x.get("question")}
        self.assertIn(("taxman", "8"), checks)
        self.assertIn(("arithmetic", "15"), checks)
        self.assertIn(("page1", "digital_assets"), checks)
        self.assertIn(("carryover", "capital_loss"), checks)
        self.assertNotIn(("taxman", "9"), checks)   # follows from line 8: not asked separately
        self.assertTrue(any(x["check"] == "taxman" and x["line"] == "9" and x["follows_from_earlier_line"] for x in c["findings"]))

    def test_withholding_against_w2s(self):
        f = load("single-consultant-sep-health-insurance-ira")
        L = lines(f)
        b = {**L, "25a": L["25a"] - 500, "25d": L["25d"] - 500, "33": L["33"] - 500}
        c = compare(f, {"tax_year": 2025, "form_1040": b}, cli.compute)
        self.assertIn("documents", {x["check"] for x in c["findings"]})

    def test_draft_year_refused(self):
        with self.assertRaises(SystemExit):
            compare({}, {"tax_year": 2026, "form_1040": {}}, cli.compute)


if __name__ == "__main__":
    unittest.main()
