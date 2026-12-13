import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_5695 as f
HOME = {"main_home": True, "original_user": True, "lasts_5_years": True}
class T(unittest.TestCase):
    def test_solar_and_battery(self):
        r = f.run({"tax_line_18": 20000, "clean_energy": {"solar_electric": 25000, "battery_storage": 10000, "battery_kwh": 13.5}}, 2025)
        L = r["lines"]
        self.assertEqual((L["1"], L["5b"], L["6a"], L["6b"], L["13"], L["14"], L["15"], L["16"]), (25000, 10000, 35000, 10500, 10500, 20000, 10500, 0))
        self.assertEqual(r["gives_lines"]["schedule_3.residential_clean_energy_credit"], 10500)
    def test_small_battery_excluded(self):
        r = f.run({"tax_line_18": 20000, "clean_energy": {"battery_storage": 5000, "battery_kwh": 2.5}}, 2025)
        self.assertEqual((r["lines"]["5a"], r["lines"]["5b"], r["lines"]["15"]), (False, 0, 0))
        r = f.run({"tax_line_18": 20000, "clean_energy": {"battery_storage": 5000}}, 2025)
        self.assertEqual(r["open_items"][0]["gap_id"], "5695_5a")
    def test_fuel_cell(self):
        # 30% of 10,000 = 3,000; 1.7 kW -> 1.5 kW x $1,000 = 1,500
        r = f.run({"tax_line_18": 20000, "clean_energy": {"fuel_cell": {"main_home": True, "cost": 10000, "kw": 1.7}}}, 2025)
        self.assertEqual((r["lines"]["9"], r["lines"]["10"], r["lines"]["11"]), (3000, 1500, 1500))
        r = f.run({"tax_line_18": 20000, "clean_energy": {"fuel_cell": {"main_home": True, "cost": 10000, "kw": 0.4}}}, 2025)
        self.assertEqual(r["lines"]["11"], 0)
    def test_limit_and_carryforward(self):
        # tax 3,000 less saver's credit 200 less CTC 0; credit 9,000 + 2024 carryforward 1,000
        r = f.run({"tax_line_18": 3000, "schedule_3_lines_1_4_6d_6l": 200, "carryforward_from_2024": 1000, "clean_energy": {"solar_electric": 30000}}, 2025)
        L = r["lines"]
        self.assertEqual((L["13"], L["14"], L["15"], L["16"]), (10000, 2800, 2800, 7200))
        self.assertTrue(r["notes"])
    def test_ctc_and_part_ii_reduce_part_i_limit(self):
        r = f.run({"tax_line_18": 5000, "form_1040_line_19": 2200, "clean_energy": {"solar_electric": 30000},
                   "home_improvements": {**HOME, "insulation": 2000}}, 2025)
        self.assertEqual((r["lines"]["32"], r["lines"]["14"], r["lines"]["15"]), (600, 2200, 2200))
    def test_part_ii_caps(self):
        h = {**HOME, "insulation": 5000,
             "doors": [{"cost": 1200, "qmid": "AB12"}, {"cost": 1000, "qmid": "CD34"}, {"cost": 900, "qmid": "EF56"}],
             "windows": [{"cost": 3000, "qmid": "WX12"}],
             "central_ac": [{"cost": 4000, "qmid": "AC01"}],
             "audit": {"cost": 600, "certified_auditor_written_report": True},
             "heat_pumps": [{"cost": 9000, "qmid": "HP01"}]}
        r = f.run({"tax_line_18": 30000, "home_improvements": h}, 2025); L = r["lines"]
        # insulation 1,500 -> 1,200; doors 250 + 30% of 1,900 = 570 -> 500; windows 900 -> 600; AC 1,200 -> 600; audit 180 -> 150
        self.assertEqual((L["18b"], L["19c"], L["19g"], L["19h"], L["20d"], L["22d"], L["26c"]), (1200, 250, 570, 500, 600, 600, 150))
        self.assertEqual((L["27"], L["28"], L["29h"], L["30"], L["32"]), (3050, 1200, 2000, 3200, 3200))
        self.assertEqual(r["gives_lines"]["schedule_3.energy_efficient_home_improvement_credit"], 3200)
    def test_qmid_missing_and_gates(self):
        r = f.run({"tax_line_18": 30000, "home_improvements": {**HOME, "heat_pumps": [{"cost": 9000}]}}, 2025)
        self.assertEqual((r["lines"]["29h"], r["open_items"][0]["gap_id"], r["ready"]), (0, "qmid_heat_pumps_0", False))
        r = f.run({"tax_line_18": 30000, "home_improvements": {"main_home": False, "original_user": True, "lasts_5_years": True, "insulation": 2000, "heat_pumps": [{"cost": 9000, "qmid": "HP01"}]}}, 2025)
        self.assertEqual(r["lines"]["30"], 0)
        r = f.run({"tax_line_18": 30000, "home_improvements": {"heat_pumps": [{"cost": 9000, "qmid": "HP01"}]}}, 2025)
        self.assertEqual([g["gap_id"] for g in r["open_items"]], ["5695_17_main_home", "5695_17_original_user"])
        r = f.run({"tax_line_18": 30000, "home_improvements": {**HOME, "new_construction": True, "insulation": 2000}}, 2025)
        self.assertEqual(r["lines"]["18b"], 0)
    def test_part_ii_tax_limit_and_subsidy(self):
        r = f.run({"tax_line_18": 1000, "schedule_3_lines_1_4_6d_6l": 400,
                   "home_improvements": {**HOME, "heat_pumps": [{"cost": 9000, "subsidy": 4000, "qmid": "HP01"}]}}, 2025)
        self.assertEqual((r["lines"]["29h"], r["lines"]["31"], r["lines"]["32"]), (1500, 600, 600))
    def test_refer_outs(self):
        r = f.run({"tax_line_18": 9000, "home_improvements": {**HOME, "joint_occupants": True, "insulation": 2000}}, 2025)
        self.assertEqual((r["ready"], r["gives_lines"]["schedule_3.energy_efficient_home_improvement_credit"]), (False, 0))
    def test_none(self):
        self.assertFalse(f.run({"tax_line_18": 9000}, 2025)["required"])
class Y2026(unittest.TestCase):
    def test_carryforward_only(self):
        # 2026 lines 1-4: carryforward 3,000; limit = tax 2,000 - credits 500 = 1,500; credit 1,500; 1,500 carries to 2027
        r = f.run({"tax_line_18": 2000, "schedule_3_lines_1_4_6d_6l": 500, "carryforward_from_prior_year": 3000}, 2026)
        self.assertEqual((r["lines"]["1"], r["lines"]["2"], r["lines"]["3"], r["lines"]["4"]), (3000, 1500, 1500, 1500))
        self.assertEqual((r["gives_lines"]["schedule_3.residential_clean_energy_credit"], r["carryforward_to_next_year"], r["ready"]), (1500, 1500, True))
        r = f.run({"tax_line_18": 20000, "clean_energy": {"solar_electric": 25000}}, 2026)   # new 2026 expenditures: the credit ended
        self.assertEqual((r["out_of_scope"][0]["item"], r["gives_lines"]["schedule_3.residential_clean_energy_credit"]), ("form_5695_new_expenditures", 0))

if __name__ == "__main__": unittest.main()
