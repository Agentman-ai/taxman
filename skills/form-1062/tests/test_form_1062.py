import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "calc"))
import form_1062 as f

SALE = {"description": "North 80 acres", "gross_proceeds": 410000, "net_sales_price": 400000, "unadjusted_basis": 150000, "adjusted_basis": 150000,
        "farm_use_10_years": True, "covenant_10_years": True, "buyer_qualified_farmer": True}


class T(unittest.TestCase):
    def test_installment(self):
        # Gain 250,000. Tax with the gain 52,000, child tax credit 2,200: net 49,800 (line 5). Without the gain the tax is
        # 6,000 (taxfn below); credits 2,200; net 3,800 (line 13). Line 14 = 46,000; line 15 = 25% = 11,500.
        taxfn = lambda ti, removed: 6000 if (ti, removed) == (90000, 250000) else None
        r = f.run({"farmland_sales": [SALE], "taxable_income": 340000, "tax": 52000, "credits": {"4d": 2200}}, 2026, taxfn)
        L = r["lines"]
        self.assertEqual((r["schedules_a"][0]["13"], L["5"], L["7"], L["8"], L["9"], L["12z"], L["13"], L["14"], L["15"]),
                         (250000, 49800, 250000, 90000, 6000, 2200, 3800, 46000, 11500))
        self.assertEqual(r["gives_lines"], {"schedule_3.line_13e": 46000, "form_1040.line_24b": 11500})

    def test_credit_limited_by_lower_tax(self):
        taxfn = lambda ti, removed: 1000
        r = f.run({"farmland_sales": [SALE], "taxable_income": 300000, "tax": 50000, "credits": {"4b": 3000}}, 2026, taxfn)
        self.assertEqual((r["lines"]["12b"], r["lines"]["13"], r["lines"]["14"]), (1000, 0, 47000))

    def test_not_qualified_and_questions(self):
        r = f.run({"farmland_sales": [{**SALE, "buyer_qualified_farmer": False}], "tax": 1}, 2026, lambda *a: 0)
        self.assertEqual(r["out_of_scope"][0]["item"], "form_1062_not_qualified")
        r = f.run({"farmland_sales": [{k: v for k, v in SALE.items() if k != "covenant_10_years"}], "tax": 1}, 2026, lambda *a: 0)
        self.assertEqual(r["open_items"][0]["gap_id"], "1062_covenant_10_years")
        with self.assertRaises(ValueError):
            f.load_rules(2025)


if __name__ == "__main__":
    unittest.main()
