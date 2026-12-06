import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8919 as m


class TLines(unittest.TestCase):
    def test_basic(self):
        r = m.run({"firms": [{"name": "Acme", "reason_code": "G", "wages": 30000}]}, 2025)
        L = r["lines"]
        self.assertEqual((L["6"], L["10"], L["11"], L["12"], L["13"]), (30000, 30000, 1860, 435, 2295))
        self.assertEqual(r["gives_lines"]["schedule_2.line_6"], 2295)

    def test_wage_base_with_4137(self):
        # line 8 includes Form 4137 line 10
        r = m.run({"firms": [{"name": "Acme", "reason_code": "A", "wages": 30000}], "social_security_wages_and_tips": 160000, "form_4137_line_10": 6000}, 2025)
        self.assertEqual((r["lines"]["9"], r["lines"]["10"], r["lines"]["11"]), (10100, 10100, 626))

    def test_bad_code(self):
        r = m.run({"firms": [{"name": "Acme", "reason_code": "B", "wages": 1000}]}, 2025)
        self.assertEqual((r["lines"]["6"], r["ready"]), (0, False))


if __name__ == "__main__":
    unittest.main()
