import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import schedule_e as m

def P(**kw):
    base = {"name": "Oak St", "type": "1", "fair_rental_days": 365, "personal_use_days": 0, "active_participation": True}
    return {**base, **kw}

def run(**kw):
    return m.run({"filing_status": "single", **kw}, 2025)

class T(unittest.TestCase):
    def test_rental_income_with_depreciation(self):
        # 275,000 / 27.5 = 10,000 a full year; 24,000 - (1,200 + 8,000 + 1,500 + 3,000 + 10,000) = 300
        r = run(properties=[P(rents=24000, expenses={"9": 1200, "12": 8000, "14": 1500, "16": 3000},
                              building={"basis": 275000, "placed_in_service": "2019-06-15", "class": "residential", "prior_depreciation": 59091})])
        c = r["part_i"][0]
        self.assertEqual((c["18"], c["20"], c["21"], c.get("22")), (10000, 23700, 300, None))
        self.assertEqual((r["lines"]["23a"], r["lines"]["23c"], r["lines"]["23d"], r["lines"]["24"], r["lines"]["26"], r["lines"]["41"]), (24000, 8000, 10000, 300, 300, 300))
        self.assertTrue(r["ready"])

    def test_first_year_depreciation_mid_month(self):
        # April: 8.5 months -> 10,000 x 8.5 / 12 = 7,083; nonresidential January: 390,000 / 39 x 11.5 / 12 = 9,583
        d, f = m.depreciation({"basis": 275000, "placed_in_service": "2025-04-10", "class": "residential"}, 2025, m.load_rules(2025))
        self.assertEqual((d, f["19"], f["b"], f["d"], f["e"], f["f"]), (7083, "h", "04/2025", "27.5 yrs", "MM", "S/L"))
        d2, f2 = m.depreciation({"basis": 390000, "placed_in_service": "2025-01-02", "class": "nonresidential"}, 2025, m.load_rules(2025))
        self.assertEqual((d2, f2["19"]), (9583, "i"))

    def test_depreciation_capped_at_basis(self):
        d, _ = m.depreciation({"basis": 100000, "placed_in_service": "1998-03-01", "class": "residential", "prior_depreciation": 99000}, 2025, m.load_rules(2025))
        self.assertEqual(d, 1000)

    def test_personal_use_allocation(self):
        # Schedule E instructions example: 7 personal, 63 rented -> 10% of expenses not deductible
        r = run(properties=[P(fair_rental_days=63, personal_use_days=7, rents=6300, expenses={"12": 5000, "16": 2000, "17": 3000, "18": 0})])
        c = r["part_i"][0]
        self.assertEqual((c["rental_share"], c["12"], c["16"], c["17"], c["20"], c["21"]), ("0.9000", 4500, 1800, 2700, 9000, -2700))
        self.assertEqual(c["personal_part_interest_taxes"], {"12": 500, "16": 200})

    def test_home_rented_under_15_days(self):
        r = run(properties=[P(fair_rental_days=10, personal_use_days=300, rents=5000, expenses={"16": 4000})])
        self.assertIn("excluded", r["part_i"][0])
        self.assertEqual(r["lines"]["41"], 0)

    def test_vacation_home_asks_itemizing(self):
        r = run(properties=[P(fair_rental_days=100, personal_use_days=30, rents=20000, expenses={"18": 0})])
        self.assertIn("sche_Oak St_itemizing", [g["gap_id"] for g in r["open_items"]])
        self.assertFalse(r["ready"])

    def test_loss_limited_by_8582(self):
        p = P(rents=12000, expenses={"12": 15000, "16": 4000, "18": 23000})
        acts = m.activities({"filing_status": "single", "properties": [p]}, 2025)
        self.assertEqual((acts[0]["id"], acts[0]["part"], acts[0]["net"]), ("E1:Oak St", "IV", -30000))
        r = run(properties=[p], passive_allowed={"E1:Oak St": 15000})
        self.assertEqual((r["part_i"][0]["21"], r["part_i"][0]["22"], r["lines"]["25"], r["lines"]["41"]), (-30000, -15000, -15000, -15000))
        self.assertEqual(r["unallowed_carryforward"], {"E1:Oak St": 15000})

    def test_loss_without_8582_result_asks(self):
        r = run(properties=[P(rents=1000, expenses={"18": 5000})])
        self.assertIn("sche_form_8582", [g["gap_id"] for g in r["open_items"]])

    def test_k1_rows(self):
        r = run(partnerships=[
            {"name": "Alpha LLC", "kind": "P", "ordinary": 50000, "se_earnings": 50000, "materially_participates": True},
            {"name": "Beta Inc", "kind": "S", "ordinary": -10000, "materially_participates": True, "basis_and_at_risk_cover_loss": True},
            {"name": "Gamma LP", "kind": "P", "ordinary": 3000, "materially_participates": False}])
        L = r["lines"]
        self.assertEqual((L["29a"], L["29b"], L["30"], L["31"], L["32"], L["41"]), ({"h": 3000, "k": 50000}, {"g": 0, "i": 10000, "j": 0}, 53000, -10000, 43000, 43000))
        g = r["gives_lines"]
        self.assertEqual((g["schedule_se.k1_se_earnings"], g["form_8960.line_4b_nonpassive_business"]), ({"taxpayer": 50000}, -40000))

    def test_s_corp_loss_basis_question(self):
        r = run(partnerships=[{"name": "Beta Inc", "kind": "S", "ordinary": -10000, "materially_participates": True}])
        self.assertIn("sche_Beta Inc_basis", [g["gap_id"] for g in r["open_items"]])
        self.assertFalse(run(partnerships=[{"name": "Beta Inc", "kind": "S", "ordinary": -10000, "materially_participates": True, "basis_and_at_risk_cover_loss": False}])["ready"])

    def test_passive_k1_loss_allowed_column_g(self):
        e = {"name": "Gamma LP", "kind": "P", "ordinary": -4000, "materially_participates": False, "basis_and_at_risk_cover_loss": True}
        r = run(partnerships=[e], passive_allowed={"E2:Gamma LP:ordinary": 1000})
        self.assertEqual((r["line_28"][0]["g"], r["lines"]["31"], r["unallowed_carryforward"]), (1000, -1000, {"E2:Gamma LP:ordinary": 3000}))

    def test_royalty(self):
        r = run(properties=[{"name": "Oil lease", "type": "6", "royalties": 5000, "expenses": {"16": 500}}])
        self.assertEqual((r["part_i"][0]["21"], r["lines"]["23b"], r["lines"]["26"], r["passive_activities"]), (4500, 5000, 4500, []))

    def test_trust(self):
        r = run(estates_trusts=[{"name": "Smith Trust", "passive": False, "income": 2000, "estimated_tax_credited": 300}])
        self.assertEqual((r["lines"]["35"], r["lines"]["37"], r["lines"]["41"], r["gives_lines"]["form_1040.estimated_tax_from_trust"]), (2000, 2000, 2000, 300))

    def test_questions(self):
        r = run(properties=[{"name": "Elm", "type": "1", "rents": 1000}])
        ids = [g["gap_id"] for g in r["open_items"]]
        self.assertIn("sche_Elm_days", ids)
        self.assertIn("sche_Elm_depreciation", ids)

    def test_low_ownership_no_active_participation(self):
        acts = m.activities({"filing_status": "single", "properties": [P(ownership_share="0.05", rents=0, expenses={"18": 1000})]}, 2025)
        self.assertEqual(acts[0]["part"], "V")

class TPub527(unittest.TestCase):
    """Examples in Pub. 527 (2025). Its depreciation examples use the Table 2-2d percentages; this skill figures depreciation
    itself, which Pub. 946 allows ("Instead of using the rates in the percentage tables ... you can figure it yourself").
    First-year amounts agree; a full year can be $1 higher, because the table rounds 1/27.5 to 3.636%."""
    C = m.load_rules(2025)
    def dep(self, basis, placed): return m.depreciation({"basis": basis, "placed_in_service": placed, "class": "residential"}, 2025, self.C)[0]
    def test_first_year_examples(self):
        # house 160,000 placed in service February 8: 3.182% -> 5,091; converted home 39,000 from February 1: 1,241;
        # converted residence 147,000 available August 1: 1.364% -> 2,005
        self.assertEqual((self.dep(160000, "2025-02-08"), self.dep(39000, "2025-02-01"), self.dep(147000, "2025-08-01")), (5091, 1241, 2005))
    def test_year_6_differs_by_table_rounding(self):
        # house bought February 2020, basis 120,000: the table's 3.636% gives 4,363; 120,000 / 27.5 = 4,363.64 -> 4,364
        self.assertEqual(self.dep(120000, "2020-02-01"), 4364)
    def test_chapter_3_schedule_e(self):
        # rent 13,500, expenses 9,350, depreciation (Pub. 527: 4,363; here 4,364): loss (213) there, (214) here
        r = run(properties=[P(rents=13500, expenses={"19": 9350}, building={"basis": 120000, "placed_in_service": "2020-02-01", "class": "residential", "prior_depreciation": 21273})])
        self.assertEqual((r["part_i"][0]["18"], r["part_i"][0]["21"]), (4364, -214))
    def test_personal_use_day_tests(self):
        # used as a home: beach cottage 83 rental / 16 personal; basement 273 / 30; resort condo 160 / 17 (each more than the greater of 14 days or 10%)
        for fr, pu in ((83, 16), (273, 30), (160, 17)):
            r = run(itemizing=False, properties=[P(rents=10000, fair_rental_days=fr, personal_use_days=pu, expenses={"18": 0})])
            self.assertTrue(r["part_i"][0].get("used_as_home"), (fr, pu))
        # guest bedroom: 27 rental days, 21 personal -> a home, still rented 15 days or more
        r = run(itemizing=False, properties=[P(rents=1000, fair_rental_days=27, personal_use_days=21, expenses={"18": 0})])
        self.assertTrue(r["part_i"][0].get("used_as_home"))

class TWorksheet51(unittest.TestCase):
    """Pub. 527 (2025) Worksheet 5-1, worked by hand from its lines (Pub. 527 prints no filled-in worksheet).
    90 rental days and 30 personal days: line F 0.7500. Whole unit: mortgage interest 8,000, real estate tax 4,000,
    insurance 1,200, repairs 800, utilities 2,400, advertising 300 (direct), depreciation 4,000 (110,000 / 27.5)."""
    EX = {"5": 300, "9": 1200, "12": 8000, "14": 800, "16": 4000, "17": 2400}
    B = {"basis": 110000, "placed_in_service": "2015-01-01", "class": "residential", "prior_depreciation": 40000}
    def prop(self, rents, **kw): return P(fair_rental_days=90, personal_use_days=30, rents=rents, expenses=self.EX, building=self.B, **kw)
    def test_itemizer_low_rent(self):
        # 2a 6,000; 2b 3,000; 2d 300; 2e 9,300 > rent 6,000 -> line 3 0; 4a 3,300 and depreciation 3,000 all carried
        r = run(itemizing=True, properties=[self.prop(6000, state_local_taxes_total=12000)])
        c = r["part_i"][0]; W = c["worksheet_5_1"]
        self.assertEqual((W["F"], W["2a"], W["2b"], W["2e"], W["3"], W["4a"], W["4f"], W["6b"], W["6e"], W["7a"], W["7b"]),
                         ("0.7500", 6000, 3000, 9300, 0, 3300, 0, 3000, 0, 3300, 3000))
        self.assertEqual((c["12"], c["16"], c["5"], c["18"], c["21"], c["activity"]), (6000, 3000, 300, 0, -3300, None))
        self.assertEqual((r["gives_lines"]["schedule_a.mortgage_interest_rental_part"], r["gives_lines"]["schedule_a.real_estate_tax_rental_part"]), (6000, 3000))
        self.assertEqual((r["passive_activities"], r["ready"]), ([], True))
    def test_itemizer_higher_rent(self):
        # rent 20,000: line 3 10,700; 4f 3,300; line 5 7,400; 6e 3,000; Schedule E net 20,000 - 15,600 = 4,400
        c = run(itemizing=True, properties=[self.prop(20000, state_local_taxes_total=12000)])["part_i"][0]
        self.assertEqual((c["worksheet_5_1"]["3"], c["worksheet_5_1"]["5"], c["18"], c["21"]), (10700, 7400, 3000, 4400))
    def test_standard_deduction(self):
        # rent 12,000: 2e 300; line 3 11,700; 4a 3,300 + 4b 6,000 + 4c 3,000 = 12,300; 4f 11,700, 600 carried; depreciation 3,000 carried.
        # 4f allocated: interest 6,000, taxes 3,000, insurance 900, repairs 600, utilities 1,200 (of 1,800). Net 0.
        c = run(itemizing=False, properties=[self.prop(12000)])["part_i"][0]
        W = c["worksheet_5_1"]
        self.assertEqual((W["2e"], W["3"], W["4e"], W["4f"], W["7a"], W["7b"]), (300, 11700, 12300, 11700, 600, 3000))
        self.assertEqual((c["12"], c["16"], c["9"], c["14"], c["17"], c["18"], c["21"]), (6000, 3000, 900, 600, 1200, 0, 0))
    def test_line_2b_worksheet(self):
        # joint, state and local taxes 50,000 including the unit's 10,000: line 6 7,500; 7 42,500; 8 0; 2b 0; 4c 7,500
        ex = {**self.EX, "16": 10000}
        c = run(itemizing=True, filing_status="mfj", properties=[P(fair_rental_days=90, personal_use_days=30, rents=30000, expenses=ex, building=self.B, state_local_taxes_total=50000)])["part_i"][0]
        self.assertEqual(c["worksheet_5_1"]["line_2b_worksheet"], {"5": 50000, "6": 7500, "7": 42500, "8": 0, "9": 0, "10": 7500})
        self.assertEqual((c["worksheet_5_1"]["2b"], c["worksheet_5_1"]["4c"], c["16"]), (0, 7500, 7500))

if __name__ == "__main__":
    unittest.main()
