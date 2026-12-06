import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tax-computation", "calc"))
import form_8582_cr as f
import tax_computation as tc
TC = tc.load_rules(2025)
taxfn = lambda ti: tc.tax_on(ti, "single", TC)


class T(unittest.TestCase):
    # Worked by hand from the Rev. 12-2024 form and the Rev. 12-2025 instructions; 2025 single tax: 120,000 -> 21,647; 100,000 -> 16,914;
    # 95,000 -> 15,820; 90,000 -> 14,720; 80,000 -> 12,520; 75,000 -> 11,420; 60,000 -> 8,120; 57,500 -> 7,570
    def test_post_1989_lihtc_special_allowance(self):
        # Part IV isn't phased out by MAGI: line 35 = tax(120,000) - tax(95,000) = 5,827, so the 5,000 credit is allowed
        r = f.run({"filing_status": "single", "credits": [{"activity": "Example Housing LP", "form_3800_line": "4d", "kind": "lihtc_post1989", "current": 5000}],
                   "taxable_income": 120000, "magi": 300000}, 2025, taxfn)
        L = r["lines"]
        self.assertEqual((L["3c"], L["5"], L["6"], L["7"], L["31"], L["34"], L["35"], L["36"], L["37"]), (5000, 5000, 0, 5000, 5000, 5000, 5827, 5000, 5000))
        self.assertEqual((r["gives_lines"]["form_3800.line_32"], r["gives_lines"]["form_3800.line_33"]), (5000, 5000))

    def test_other_credit_tax_on_net_passive_income(self):
        # 10,000 credit from a passive wind business; 20,000 of net passive income: line 6 = 16,914 - 12,520 = 4,394
        cr = [{"activity": "Example Wind LLC", "form_3800_line": "1f", "kind": "other", "current": 10000}]
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 100000, "net_passive_income": 20000, "magi": 100000}, 2025, taxfn)
        self.assertEqual((r["lines"]["6"], r["lines"]["37"], r["allocation"][0]["unallowed"]), (4394, 4394, 5606))
        self.assertEqual((r["gives_lines"]["form_3800.line_2"], r["gives_lines"]["form_3800.line_3"]), (10000, 4394))
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 100000, "magi": 100000}, 2025, taxfn)
        self.assertEqual(r["lines"]["37"], 0)

    def test_rental_active_part_ii(self):
        # MAGI 120,000: line 12 = 15,000; line 15 = tax(90,000) - tax(75,000) = 3,300; line 16 = 3,000 (all of line 8)
        cr = [{"activity": "Duplex", "form_3800_line": "1zz", "kind": "rental_active", "current": 3000},
              {"activity": "Example Wind LLC", "form_3800_line": "1f", "kind": "other", "current": 2000}]
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 90000, "magi": 120000}, 2025, taxfn)
        L = r["lines"]
        self.assertEqual((L["8"], L["11"], L["12"], L["14"], L["15"], L["16"], L["37"]), (3000, 30000, 15000, 15000, 3300, 3000, 3000))
        self.assertEqual([x["allowed"] for x in r["allocation"]], [3000, 0])

    def test_allocation_two_activities(self):
        # MAGI 145,000: line 12 = 2,500; line 15 = tax(60,000) - tax(57,500) = 550; Worksheet 5: 4,000/5,000 and 1,000/5,000
        cr = [{"activity": "A", "kind": "rental_active", "current": 4000}, {"activity": "B", "kind": "rental_active", "current": 1000}]
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 60000, "magi": 145000}, 2025, taxfn)
        self.assertEqual((r["lines"]["15"], r["lines"]["16"]), (550, 550))
        self.assertEqual([(x["allowed"], x["unallowed"]) for x in r["allocation"]], [(440, 3560), (110, 890)])

    def test_mfs_living_together_and_prior_year(self):
        cr = [{"activity": "Duplex", "kind": "rental_active", "current": 3000}]
        r = f.run({"filing_status": "mfs", "credits": cr, "taxable_income": 90000, "magi": 60000}, 2025, taxfn)
        self.assertEqual((r["lines"]["4c"], r["lines"]["16"], r["lines"]["37"]), (3000, 0, 0))
        # a prior-year rental credit without active participation in that year goes to Worksheet 4
        cr = [{"activity": "Duplex", "kind": "rental_active", "current": 1000, "prior_unallowed": 2000, "active_participation_prior_year": False}]
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 90000, "magi": 120000}, 2025, taxfn)
        self.assertEqual((r["lines"]["1c"], r["lines"]["4b"], r["lines"]["16"]), (1000, 2000, 1000))

    def test_all_allowed_when_tax_on_passive_income_covers(self):
        cr = [{"activity": "X", "kind": "other", "current": 500}]
        r = f.run({"filing_status": "single", "credits": cr, "taxable_income": 100000, "net_passive_income": 20000}, 2025, taxfn)
        self.assertEqual((r["lines"]["7"], r["lines"]["37"], r["allocation"][0]["allowed"]), (0, 500, 500))


if __name__ == "__main__":
    unittest.main()
