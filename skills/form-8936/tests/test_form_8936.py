import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_8936 as m

NEW = {"description": "2025 sedan", "kind": "new", "acquired": "2025-08-01", "tentative_credit": 7500}
USED = {"description": "2021 hatchback", "kind": "used", "acquired": "2025-06-01", "sales_price": 18000, "model_year": 2021}


def run(vs, **k):
    f = {"filing_status": "single", "magi_2025": 60000, "tax_line_18": 12000, "vehicles": vs}
    f.update(k)
    return m.run(f, 2025)


class TInstructions(unittest.TestCase):
    def test_change_in_filing_status_example(self):
        # 2025 Instructions: MFS spouse with 2025 MAGI 200,000 (over 150,000) but 2024 MAGI 140,000 as single (limit 150,000) qualifies
        r = run([NEW], filing_status="mfs", magi_2025=200000, filing_status_2024="single", magi_2024=140000)
        self.assertEqual(r["gives_lines"]["schedule_3.line_6f"], 7500)

    def test_acquired_after_september_30(self):
        r = run([{**NEW, "acquired": "2025-10-01"}])
        self.assertEqual((r["gives_lines"]["schedule_3.line_6f"], r["vehicles"][0]["status"]), (0, "acquired after September 30, 2025: no credit"))
        r = run([{**NEW, "acquired": "2025-09-30"}])
        self.assertEqual(r["gives_lines"]["schedule_3.line_6f"], 7500)


class TLines(unittest.TestCase):
    """Worked by hand from Form 8936 and Schedule A (Form 8936) lines."""
    def test_used_credit_30_percent_capped_at_4000(self):
        self.assertEqual(run([USED])["lines"]["14"], 4000)                       # 30% of 18,000 = 5,400 -> 4,000
        self.assertEqual(run([{**USED, "sales_price": 10000}])["lines"]["14"], 3000)
        self.assertEqual(run([{**USED, "sales_price": 25001}])["lines"]["14"], 0)
        self.assertEqual(run([{**USED, "model_year": 2024}])["lines"]["14"], 0)   # acquired 2025: model year must be 2023 or earlier
        self.assertEqual(run([USED], claimed_as_dependent=True)["lines"]["14"], 0)

    def test_magi_limits(self):
        self.assertEqual(run([USED], magi_2025=75001, magi_2024=76000)["lines"]["14"], 0)
        self.assertEqual(run([USED], magi_2025=75001, magi_2024=70000)["lines"]["14"], 4000)
        self.assertEqual(run([NEW], filing_status="hoh", magi_2025=225000)["lines"]["9"], 7500)
        r = run([NEW], magi_2025=160000)
        self.assertFalse(r["ready"])                                              # asks for 2024 MAGI
        self.assertEqual(run([NEW], filing_status="mfj", magi_2025=300001, magi_2024=310000)["lines"]["9"], 0)

    def test_tax_limit_order(self):
        # line 18 limited first (Schedule 3 lines 1-4, 5b, 6d, 6l), then line 13 also subtracts line 6m
        r = run([NEW, USED], tax_line_18=9000, schedule_3={"2": 1000})
        L = r["lines"]
        self.assertEqual((L["17"], L["18"], L["11"], L["12"], L["13"]), (8000, 4000, 5000, 4000, 4000))
        self.assertEqual(len(r["notes"]), 1)                                     # 3,500 of the new vehicle credit is lost

    def test_business_use_and_transfers(self):
        r = run([{**NEW, "business_use_percent": 40}])
        self.assertEqual((r["lines"]["6"], r["lines"]["9"], r["gives_lines"]["form_3800.line_1y"], r["ready"]), (3000, 4500, 3000, True))   # line 8 to Form 3800
        r = run([{**NEW, "transferred_to_dealer": 7500}])
        self.assertEqual((r["lines"]["9"], r["gives_lines"]["schedule_2.line_1b"], r["basis_reduction"]["2025 sedan"]), (0, 0, 7500))
        r = run([{**NEW, "transferred_to_dealer": 7500}], magi_2025=160000, magi_2024=155000)
        self.assertEqual(r["gives_lines"]["schedule_2.line_1b"], 7500)           # 8d "Yes": repay on Schedule 2 line 1b
        r = run([{**USED, "transferred_to_dealer": 4000, "resold_within_30_days": True}])
        self.assertEqual(r["gives_lines"]["schedule_2.line_1c"], 4000)           # 13a "Yes": line 1c
        self.assertFalse(run([{**NEW, "kind": "commercial"}])["ready"])


if __name__ == "__main__":
    unittest.main()
