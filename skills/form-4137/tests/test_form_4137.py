import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_4137 as m


class TLines(unittest.TestCase):
    def test_basic(self):
        r = m.run({"employers": [{"name": "Diner", "tips_received": 6400, "tips_reported": 2400}], "tips_not_required_to_report": 150,
                   "social_security_wages_and_tips": 24000}, 2025)
        L = r["lines"]
        self.assertEqual((L["4"], L["6"], L["9"], L["10"], L["11"], L["12"], L["13"]), (4000, 3850, 152100, 3850, 239, 56, 295))
        self.assertEqual((r["gives_lines"]["form_1040.line_1c"], r["gives_lines"]["form_8959.line_2"]), (4000, 3850))

    def test_over_wage_base(self):
        # line 8 above $176,100: no social security tax (line 10 zero), Medicare tax still due on line 6
        r = m.run({"employers": [{"tips_received": 10000, "tips_reported": 0}], "social_security_wages_and_tips": 180000}, 2025)
        self.assertEqual((r["lines"]["9"], r["lines"]["10"], r["lines"]["11"], r["lines"]["12"]), (0, 0, 0, 145))
        r = m.run({"employers": [{"tips_received": 10000}], "social_security_wages_and_tips": 170000}, 2025)
        self.assertEqual((r["lines"]["10"], r["lines"]["11"]), (6100, 378))


if __name__ == "__main__":
    unittest.main()
