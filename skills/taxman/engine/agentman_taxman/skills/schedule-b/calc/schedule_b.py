"""Schedule B (interest and ordinary dividends). Rules per year in rules/{year}/.

Takes the 1099-INT and 1099-DIV statements as listed by the payer and gives
the totals the main return and Schedule D need.
"""
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))


def load_rules(tax_year):
    path = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(path):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(path) as f:
        return json.load(f)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def run(facts, tax_year):
    """facts:
      interest:  [{"payer", "box1_interest", "box3_treasury_interest", "box8_tax_exempt",
                   "box4_withheld", "box6_foreign_tax", "seller_financed_mortgage": bool}]
      dividends: [{"payer", "box1a_ordinary", "box1b_qualified", "box2a_cap_gain_dist",
                   "box2b_unrecaptured_1250", "box2c_section_1202", "box2d_collectibles",
                   "box4_withheld", "box5_section_199a", "box7_foreign_tax"}]
      foreign_account, foreign_trust: bool
      interest_adjustments: true if any nominee, accrued interest, original issue discount
                            or bond premium adjustment applies
      savings_bond_education_exclusion: amount claimed on the savings bond exclusion form
    """
    c = load_rules(tax_year)
    oos, open_items = [], []
    ints, divs = facts.get("interest", []), facts.get("dividends", [])

    if facts.get("interest_adjustments"):
        oos.append({"item": "interest_adjustments", "why": "Nominee interest, accrued interest, original issue discount or bond premium adjustments are not built yet."})
    if dollars(facts.get("savings_bond_education_exclusion")):
        oos.append({"item": "savings_bond_exclusion", "why": "The education exclusion for savings bond interest needs its own form, which is not built yet."})
    if any(i.get("seller_financed_mortgage") for i in ints):
        oos.append({"item": "seller_financed_mortgage", "why": "Interest from a seller-financed mortgage must be listed with the buyer's details. Not built yet."})

    interest_rows = [{"payer": i["payer"], "amount": dollars(i.get("box1_interest")) + dollars(i.get("box3_treasury_interest"))} for i in ints]
    line2 = sum(r["amount"] for r in interest_rows)
    line3 = 0
    line4 = line2 - line3
    dividend_rows = [{"payer": d["payer"], "amount": dollars(d.get("box1a_ordinary"))} for d in divs]
    line6 = sum(r["amount"] for r in dividend_rows)

    v = {
        "interest_rows": interest_rows, "line_2": line2, "line_3": line3, "line_4": line4,
        "dividend_rows": dividend_rows, "line_6": line6,
        "line_7a_foreign_account": bool(facts.get("foreign_account")),
        "line_8_foreign_trust": bool(facts.get("foreign_trust")),
    }
    gives = {
        "form_1040.taxable_interest": line4,
        "form_1040.tax_exempt_interest": sum(dollars(i.get("box8_tax_exempt")) for i in ints),
        "form_1040.ordinary_dividends": line6,
        "form_1040.qualified_dividends": sum(dollars(d.get("box1b_qualified")) for d in divs),
        "schedule_d.capital_gain_distributions": sum(dollars(d.get("box2a_cap_gain_dist")) for d in divs),
        "schedule_d.distributions_need_rate_worksheets": any(dollars(d.get(k)) for d in divs for k in ("box2b_unrecaptured_1250", "box2c_section_1202", "box2d_collectibles")),
        "form_1040.withholding_1099": sum(dollars(x.get("box4_withheld")) for x in ints + divs),
        "foreign_tax_paid": sum(dollars(i.get("box6_foreign_tax")) for i in ints) + sum(dollars(d.get("box7_foreign_tax")) for d in divs),
        "section_199a_dividends": sum(dollars(d.get("box5_section_199a")) for d in divs),
        "form_1040.treasury_interest_state_exempt": sum(dollars(i.get("box3_treasury_interest")) for i in ints),
    }
    limit = c["schedule_b_required_threshold"]["value"]
    required = line4 > limit or line6 > limit or v["line_7a_foreign_account"] or v["line_8_foreign_trust"]
    if v["line_7a_foreign_account"]:
        open_items.append({"gap_id": "fbar", "question": "You had a foreign financial account. If the combined highest balances of all your foreign accounts were over $10,000 at any time in the year, you must file a separate foreign bank account report (FinCEN 114) with the Treasury. Do you need to file it, and in which countries are the accounts?", "requires": "fincen-114"})
    if v["line_8_foreign_trust"]:
        oos.append({"item": "foreign_trust", "why": "A foreign trust distribution or transfer may need a separate information return (Form 3520). Not built."})
    if gives["foreign_tax_paid"]:
        open_items.append({"gap_id": "foreign_tax", "note": "Foreign tax was paid. The foreign tax credit skill decides whether it can be claimed directly or needs Form 1116.", "requires": "form-1116"})
    return {"skill": "schedule-b", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "values": v, "lines": {"2": line2, "3": line3, "4": line4, "6": line6},
            "gives_lines": gives, "out_of_scope": oos, "open_items": open_items,
            "ready": not oos and not [x for x in open_items if "question" in x]}
