"""Foreign tax credit without Form 1116 (2025 election), Schedule 3 line 1.
Anything outside the election is routed to the form-1116 skill."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def run(facts, tax_year):
    """Decides between the election (no Form 1116) and Form 1116; form-1116 computes the credit in the second case.
    facts: filing_status, use_form_1116 (bool), carryover_in (bool: unused foreign tax from earlier years), items: [{source: 1099-DIV|1099-INT|K-1|other, payer, foreign_tax, passive (default True for 1099s)}],
    all_foreign_income_passive (bool, default True), holding_period_met (bool), deduct_on_schedule_a (bool),
    form_1040_line_16, schedule_2_line_1z, form_4972_tax."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    items = [i for i in (facts.get("items") or []) if dollars(i.get("foreign_tax"))]
    total = sum(dollars(i.get("foreign_tax")) for i in items)
    base = {"skill": "foreign-tax-credit", "tax_year": tax_year, "rules_status": c["status"]}
    if not total and not facts.get("carryover_in"):
        return {**base, "required": False, "lines": {"total_foreign_tax": 0, "1": 0}, "method": None,
                "gives_lines": {"schedule_3.foreign_tax_credit": 0}, "out_of_scope": [], "open_items": [], "ready": True}
    if facts.get("deduct_on_schedule_a"):
        return {**base, "required": False, "lines": {"total_foreign_tax": total, "1": 0}, "method": "itemized_deduction",
                "gives_lines": {"schedule_3.foreign_tax_credit": 0, "schedule_a.foreign_income_tax": total},
                "out_of_scope": [], "open_items": [], "ready": True}
    limit = c["election_limit"]["mfj" if st == "mfj" else "other"]
    why_1116 = []
    if total > limit:
        why_1116.append(f"Foreign tax {total:,} is over ${limit} (${c['election_limit']['mfj']} if married filing jointly).")
    if any(i.get("source") not in c["qualified_payee_statements"] for i in items):
        why_1116.append("Some foreign tax wasn't reported on a Form 1099-DIV or 1099-INT; confirm it came on a qualified payee statement or use Form 1116.")
    if facts.get("all_foreign_income_passive") is False or any(i.get("passive") is False for i in items):
        why_1116.append("Not all foreign income is passive category income.")
    if facts.get("use_form_1116"):
        why_1116.append("Filer chose Form 1116 (for example, to carry unused foreign tax to other years).")
    if facts.get("carryover_in"):
        why_1116.append("Foreign tax carried over from earlier years can only be used on Form 1116.")
    if why_1116:
        return {**base, "required": True, "lines": {"total_foreign_tax": total}, "method": "form_1116", "form_1116_because": why_1116,
                "note": "Run form-1116 for the credit. (Alternative: deduct the tax on Schedule A.)",
                "gives_lines": {"schedule_3.foreign_tax_credit": 0}, "out_of_scope": [], "open_items": [], "ready": True}
    gaps = []
    if facts.get("holding_period_met") is None:
        gaps.append({"gap_id": "foreign_tax_holding_period", "question": "Did you hold each fund or stock that paid foreign tax for at least 16 days within the 31 days starting 15 days before its ex-dividend date? (Mutual funds held all year meet this.)"})
    elif not facts["holding_period_met"]:
        why = "Holding period not met: foreign tax on those dividends isn't creditable."
        return {**base, "required": False, "lines": {"total_foreign_tax": total, "1": 0}, "method": "not_creditable", "not_eligible_because": why,
                "gives_lines": {"schedule_3.foreign_tax_credit": 0}, "out_of_scope": [], "open_items": [], "ready": True}
    regular = max(0, dollars(facts.get("form_1040_line_16")) + dollars(facts.get("schedule_2_line_1z")) - dollars(facts.get("form_4972_tax")))
    credit = min(total, regular)
    return {**base, "required": True, "lines": {"total_foreign_tax": total, "regular_tax": regular, "1": credit}, "method": "election_no_1116",
            "note": "Election made: no carryover to or from other years.",
            "gives_lines": {"schedule_3.foreign_tax_credit": credit}, "out_of_scope": [], "open_items": gaps, "ready": not gaps}
