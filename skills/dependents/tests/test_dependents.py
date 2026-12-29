import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import dependents as d
H = {"filing_status": "mfj", "taxpayer_date_of_birth": "1985-01-01", "spouse_date_of_birth": "1986-01-01"}
def kid(**k):
    base = {"name": "Kid", "relationship": "daughter", "date_of_birth": "2015-05-05", "months_lived_with_you": 12}
    base.update(k); return base
class TInstructions8812(unittest.TestCase):
    """The two examples in the 2025 Instructions for Schedule 8812 (they have no dollar figures)."""
    def test_turned_17_on_december_30(self):
        # Example 1: turned 17 on December 30, 2025, a U.S. citizen claimed as a dependent: no CTC or ACTC (other dependent credit instead)
        p = d.run({**H, "dependents": [kid(date_of_birth="2008-12-30", id_type="ssn_valid_for_work")]}, 2025)["people"][0]
        self.assertEqual((p["dependent"], p["child_tax_credit"], p["credit_for_other_dependents"]), (True, False, True))
    def test_nephew_living_in_mexico(self):
        # Example 2: a sibling's 10-year-old child living in Mexico is your dependent but not a U.S. citizen, national or resident alien: no ODC
        p = d.run({**H, "dependents": [kid(name="Nephew", relationship="nephew", date_of_birth="2015-03-03", months_lived_with_you=0,
                                            citizenship="mexico_resident", gross_income=0, you_provided_over_half_support=True, id_type="itin")]}, 2025)["people"][0]
        self.assertEqual((p["dependent"], p["child_tax_credit"], p["credit_for_other_dependents"]), (True, False, False))

class T(unittest.TestCase):
    def test_child_under_17(self):
        p = d.run({**H, "dependents": [kid()]}, 2025)["people"][0]
        self.assertTrue(p["child_tax_credit"] and p["eic_qualifying_child"] and p["child_care_qualifying_person"] and p["hoh_qualifying_person"])
    def test_age_boundaries(self):
        p = d.run({**H, "dependents": [kid(date_of_birth="2008-12-31")]}, 2025)["people"][0]      # 17 at year end
        self.assertFalse(p["child_tax_credit"]); self.assertTrue(p["credit_for_other_dependents"]); self.assertFalse(p["child_care_qualifying_person"])
        p = d.run({**H, "dependents": [kid(date_of_birth="2009-01-01")]}, 2025)["people"][0]      # 16 at year end
        self.assertTrue(p["child_tax_credit"])
        p = d.run({**H, "dependents": [kid(date_of_birth="2003-06-01", full_time_student=True)]}, 2025)["people"][0]  # 22 student
        self.assertEqual((p["type"], p["eic_qualifying_child"], p["credit_for_other_dependents"]), ("qualifying_child", True, True))
        p = d.run({**H, "dependents": [kid(date_of_birth="2012-06-01")]}, 2025)["people"][0]      # 13
        self.assertFalse(p["child_care_qualifying_person"])
    def test_residency_and_ssn(self):
        p = d.run({**H, "dependents": [kid(months_lived_with_you=6)]}, 2025)["people"][0]
        self.assertFalse(p["dependent"])
        p = d.run({**H, "dependents": [kid(months_lived_with_you=0, born_or_died_in_year=True, date_of_birth="2025-11-01")]}, 2025)["people"][0]
        self.assertTrue(p["child_tax_credit"])
        p = d.run({**H, "dependents": [kid(id_type="itin")]}, 2025)["people"][0]
        self.assertEqual((p["child_tax_credit"], p["credit_for_other_dependents"], p["eic_child_has_valid_ssn"]), (False, True, False))
        r = d.run({**H, "taxpayer_has_valid_ssn": False, "spouse_has_valid_ssn": False, "dependents": [kid()]}, 2025)
        self.assertFalse(r["people"][0]["child_tax_credit"])
    def test_qualifying_relative(self):
        r = d.run({**H, "dependents": [{"name": "Mom", "relationship": "mother", "date_of_birth": "1950-01-01", "months_lived_with_you": 0,
                                        "gross_income": 4000, "you_provided_over_half_support": True}]}, 2025)
        p = r["people"][0]
        self.assertEqual((p["type"], p["credit_for_other_dependents"], p["eic_qualifying_child"], p["hoh_qualifying_person"]), ("qualifying_relative", True, False, True))
        r = d.run({**H, "dependents": [{"name": "Mom", "relationship": "mother", "date_of_birth": "1950-01-01", "gross_income": 5200, "you_provided_over_half_support": True}]}, 2025)
        self.assertFalse(r["people"][0]["dependent"])
        r = d.run({**H, "dependents": [{"name": "Mom", "relationship": "mother", "date_of_birth": "1950-01-01"}]}, 2025)
        self.assertEqual(len(r["open_items"]), 2)
    def test_relationship_wording(self):
        for word in ("foster child", "Foster_Child", "grandson", "step-daughter", "half brother"):      # the workbook sends "foster child"
            self.assertTrue(d.run({**H, "dependents": [kid(relationship=word)]}, 2025)["people"][0]["child_tax_credit"], word)
        self.assertFalse(d.run({**H, "dependents": [kid(relationship="cousin")]}, 2025)["people"][0]["child_tax_credit"])
        p = d.run({**H, "dependents": [{"name": "Mom", "relationship": "parent", "date_of_birth": "1950-01-01", "months_lived_with_you": 0,
                                        "gross_income": 4000, "you_provided_over_half_support": True}]}, 2025)["people"][0]
        self.assertTrue(p["dependent"] and p["hoh_qualifying_person"])

    def test_noncustodial(self):
        p = d.run({**H, "dependents": [kid(months_lived_with_you=2, released_to_you_8332=True)]}, 2025)["people"][0]
        self.assertEqual((p["child_tax_credit"], p["eic_qualifying_child"], p["child_care_qualifying_person"], p["hoh_qualifying_person"]), (True, False, False, False))
    def test_counts(self):
        g = d.run({**H, "dependents": [kid(), kid(name="B", date_of_birth="2007-01-01"), kid(name="C", id_type="none")]}, 2025)["gives_lines"]
        self.assertEqual((g["schedule_8812.ctc_children"], g["schedule_8812.other_dependents"], g["eic.qualifying_children_with_ssn"], g["eic.qualifying_children_any"]), (1, 1, 2, 3))
if __name__ == "__main__": unittest.main()
