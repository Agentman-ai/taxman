import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "calc"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "evals", "2025", "harness"))
import ca_540 as m
import pipeline

C = m.load_rules(2025)


def fed(facts):
    """The federal result the way taxman prepare builds it (W-2s expanded into wage facts)."""
    sys.path.insert(0, os.path.join(HERE, "..", "..", "taxman", "engine"))
    from agentman_taxman.cli import from_w2s
    return pipeline.run({"tax_year": 2025, "facts": from_w2s(facts)})


class TaxTable(unittest.TestCase):
    def test_every_cell_of_the_2025_tax_table(self):
        rows = json.load(open(os.path.join(HERE, "data", "tax_table_2025.json")))["rows"]
        self.assertEqual(len(rows), 1001)
        for lo, hi, single, joint, hoh in rows:
            for ti in (lo, hi):
                for st, want in (("single", single), ("mfs", single), ("mfj", joint), ("qss", joint), ("hoh", hoh)):
                    self.assertEqual(m.tax(ti, st, C)[0], want, (lo, hi, st))

    def test_rate_schedule_over_100000(self):
        # Schedule Y: 6,403.94 + 9.3% x (150,000 - 145,448) = 6,827.28 -> 6,827
        self.assertEqual(m.tax(150000, "mfj", C), (6827, "tax_rate_schedule"))
        # Booklet example: $4,768 (Schedule Y, 3,974.82 + 8% x 9,916)
        self.assertEqual(dollars(m.schedule_tax(125000, "mfj", C)), 4768)


def dollars(x):
    return m.dollars(x)


class CalEITC(unittest.TestCase):
    def test_table_rows(self):
        t = m.load_rules(2025, "eitc_table.json")
        self.assertEqual(len(t["rows"]), 658)
        self.assertEqual(m._lookup_eitc(22000, 2, t), 458)     # booklet row 21,951-22,000
        self.assertEqual(m._lookup_eitc(12000, 0, t), 193)     # row 11,951-12,000
        self.assertEqual(m._lookup_eitc(32900, 3, t), 1)
        self.assertEqual(m._lookup_eitc(32901, 0, t), 0)


class Returns(unittest.TestCase):
    def test_single_parent_caleitc_yctc_renter(self):
        f = {"filing_status": "hoh", "taxpayer_date_of_birth": "1993-02-02",
             "w2s": [{"employer": "Cafe", "box1": 22000, "box2": 0, "box3": 22000, "box4": 1364, "box5": 22000, "box6": 319,
                      "box15_state": "CA", "box16_state_wages": 22000, "box17_state_tax": 0}],
             "dependents": [{"name": "A Kid", "relationship": "daughter", "date_of_birth": "2020-04-04", "months_lived_with_you": 12},
                            {"name": "B Kid", "relationship": "son", "date_of_birth": "2016-08-08", "months_lived_with_you": 12}],
             "california": {"use_tax": 0, "full_year_health_coverage": True, "renter": {"paid_rent_half_year": True}}}
        r = m.run(f, fed(f), 2025)
        L = r["lines"]
        # CA AGI 22,000; standard deduction 11,412; taxable 10,588; tax table row 10,551-10,650 (HOH) = 106
        self.assertEqual((L["17"], L["18"], L["19"], L["31"]), (22000, 11412, 10588, 106))
        # exemption credits 153 + 2 x 475 = 1,103 wipe out the tax; renter's credit 120 has nothing left to reduce
        self.assertEqual((L["32"], L["35"], L["46"], L["48"]), (1103, 0, 120, 0))
        # CalEITC table (2 children, 22,000) = 458; child born 2020 is under 6, earned income under 27,425: YCTC 1,189
        self.assertEqual((L["75"], L["76"], L["78"], L["115"]), (458, 1189, 1647, 1647))
        self.assertEqual(r["open_items"], [])

    def test_high_income_itemizer(self):
        f = {"filing_status": "mfj", "taxpayer_date_of_birth": "1970-03-01", "spouse_date_of_birth": "1972-03-01",
             "w2s": [{"employer": "Big Co", "box1": 1200000, "box2": 300000, "box3": 176100, "box4": 10918, "box5": 1200000, "box6": 26400,
                      "box15_state": "CA", "box16_state_wages": 1200000, "box17_state_tax": 110000}],
             "itemized_facts": {"state_income_or_sales_tax": 110000, "real_estate_tax": 25000, "mortgage_interest_1098": 30000, "charitable_cash": 20000},
             "dependents": [{"name": "Kid One", "relationship": "son", "date_of_birth": "2012-01-01", "months_lived_with_you": 12}],
             "california": {"use_tax": 0, "full_year_health_coverage": True, "estimated_payments": 5000}}
        r = m.run(f, fed(f), 2025)
        L, p2 = r["lines"], r["schedule_ca"]["part_ii"]
        # Schedule CA Part II: federal 60,000 (SALT capped at 10,000 above $600,000 MAGI); less state income tax 110,000;
        # plus the cap removed 135,000 - 10,000 = 125,000 -> 75,000
        self.assertEqual((p2["B"]["5e"], p2["C"]["5e"], p2["lines"]["18"]), (110000, 125000, 75000))
        # Limitation: 6% x (1,200,000 - 504,411) = 41,735 < 80% x 75,000 = 60,000 -> 75,000 - 41,735 = 33,265
        self.assertEqual((p2["limitation_worksheet"]["9"], L["18"]), (41735, 33265))
        # Tax: 77,276.52 + 11.3% x (1,166,735 - 891,542) = 108,373.33
        self.assertEqual((L["19"], L["31"]), (1166735, 108373))
        # Exemption credits phase out: ceil(695,589 / 2,500) x $6 = 1,674 per credit, more than each credit
        self.assertEqual((L["11"], L["32"]), (781, 0))
        # Behavioral Health Services Tax: 1% x 166,735 = 1,667
        self.assertEqual(L["62"], 1667)
        # Schedule P: AMTI 1,166,735 + 25,000 taxes + 41,735 limitation = 1,233,470, no exemption; TMT 86,343 < 108,373
        P = r["schedule_p"]["lines"]
        self.assertEqual((P["21"], P["22"], P["24"], L["61"]), (1233470, 0, 86343, 0))
        self.assertEqual((L["64"], L["71"], L["72"], L["115"]), (110040, 110000, 5000, 4960))

    def test_retirees_social_security_hsa_and_questions(self):
        f = {"filing_status": "mfj", "taxpayer_date_of_birth": "1955-05-05", "spouse_date_of_birth": "1958-05-05", "social_security_benefits": [30000, 18000],
             "forms_1099r": [{"payer": "State Pension", "box1_gross": 25000, "box2a_taxable": 25000, "box7_codes": "7", "box4_withheld": 2500}],
             "interest": [{"payer": "Bank", "box1_interest": 1000, "box3_treasury_interest": 2000, "box8_tax_exempt": 3000}]}
        fr = fed(f)
        r = m.run(f, fr, 2025)
        L, A, B = r["lines"], r["schedule_ca"]["part_i"]["A"], r["schedule_ca"]["part_i"]["B"]
        self.assertEqual(B["6"], A["6"])                 # all taxable Social Security subtracted
        self.assertEqual(B["2"], 2000)                   # Treasury interest subtracted
        self.assertEqual((L["8"], L["9_count"], L["9"]), (0, 2, 306))    # both 65 or older
        ids = {x["gap_id"] for x in r["open_items"]}
        self.assertTrue({"ca_exempt_interest", "ca_renter", "ca_use_tax", "ca_health_coverage", "ca_withholding"} <= ids)

    def test_hsa_and_educator_added_back(self):
        f = {"filing_status": "single", "taxpayer_date_of_birth": "1985-01-01", "wages_w2": 80000,
             "hsa": {"taxpayer": {"coverage": "self", "months_eligible": 12, "contributions": 4000, "employer_contributions": 300}},
             "educators": {"taxpayer": {"expenses": 300}}, "california": {"use_tax": 0, "full_year_health_coverage": True, "withholding": 3000}}
        r = m.run(f, fed(f), 2025)
        L, B, C = r["lines"], r["schedule_ca"]["part_i"]["B"], r["schedule_ca"]["part_i"]["C"]
        self.assertEqual(C.get("1h"), 300)
        self.assertEqual(B.get("13"), 4000)
        self.assertEqual(L["17"] - L["13"], 300 + 4000 + B.get("11", 0))


if __name__ == "__main__":
    unittest.main()
