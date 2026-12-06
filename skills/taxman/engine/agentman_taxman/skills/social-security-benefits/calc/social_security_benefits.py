"""Taxable Social Security benefits (Form 1040 lines 6a-6d), using the Social Security
Benefits Worksheet. Rules per year in rules/{year}/constants.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    return json.load(open(p))

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def mul(a, r):
    return dollars(Decimal(a) * Decimal(r))

def run(facts, tax_year):
    """facts: filing_status, lived_with_spouse (mfs only), net_benefits [box 5 of each SSA-1099 / RRB-1099],
    other_income: sum of 1040 lines 1z, 2b, 3b, 4b, 5b, 7a and 8; tax_exempt_interest (line 2a);
    worksheet_adjustments: Schedule 1 lines 11-20, 23 and 25; lump_sum_prior_year (bool);
    foreign_earned_income_exclusion / savings_bond_exclusion / adoption_exclusion (refer out)."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    st = facts["filing_status"]
    if st == "mfs":
        if facts.get("lived_with_spouse") is None:
            gaps.append({"gap_id": "lived_apart", "question": "Did you live apart from your spouse for all of the year?", "why": "Married people filing separately who lived together at any time have up to 85% of benefits taxed from the first dollar."})
            key = "mfs_lived_with"
        else:
            key = "mfs_lived_with" if facts["lived_with_spouse"] else "mfs_lived_apart"
    else:
        key = st
    if facts.get("lump_sum_prior_year"):
        oos.append({"item": "lump_sum_election", "why": "Benefits include a lump-sum payment for an earlier year. The election (Pub. 915) is not built yet."})
    for k in ("foreign_earned_income_exclusion", "savings_bond_exclusion", "adoption_exclusion", "puerto_rico_income"):
        if dollars(facts.get(k)):
            oos.append({"item": k, "why": "Excluded income that must be added back to the worksheet is not built yet."})
    ben = [dollars(b) for b in facts.get("net_benefits", [])]
    if any(b < 0 for b in ben):
        oos.append({"item": "negative_benefits", "why": "A statement shows more repaid than received. Repayment rules are not built yet."})
    W = {}
    W[1] = max(0, sum(ben))
    if W[1] == 0:
        return _out(c, tax_year, W, 0, key, oos, gaps)
    W[2] = mul(W[1], c["half"]["value"])
    W[3] = dollars(facts.get("other_income"))
    W[4] = dollars(facts.get("tax_exempt_interest"))
    W[5] = W[2] + W[3] + W[4]
    W[6] = dollars(facts.get("worksheet_adjustments"))
    if W[6] >= W[5]:
        return _out(c, tax_year, W, 0, key, oos, gaps)
    W[7] = W[5] - W[6]
    if key == "mfs_lived_with":
        W[16] = mul(W[7], c["max_share"]["value"])
    else:
        W[8] = c["base_amount"]["by_filing_status"][key]
        if W[8] >= W[7]:
            return _out(c, tax_year, W, 0, key, oos, gaps)
        W[9] = W[7] - W[8]
        W[10] = c["adjustment_amount"]["by_filing_status"][key]
        W[11] = max(0, W[9] - W[10])
        W[12] = min(W[9], W[10])
        W[13] = mul(W[12], c["half"]["value"])
        W[14] = min(W[2], W[13])
        W[15] = mul(W[11], c["max_share"]["value"])
        W[16] = W[14] + W[15]
    W[17] = mul(W[1], c["max_share"]["value"])
    W[18] = min(W[16], W[17])
    return _out(c, tax_year, W, W[18], key, oos, gaps)

def _out(c, tax_year, W, taxable, key, oos, gaps):
    return {"skill": "social-security-benefits", "tax_year": tax_year, "rules_status": c["status"], "worksheet": W,
            "lines": {"6a": W.get(1, 0), "6b": taxable, "6d": key == "mfs_lived_apart"},
            "gives_lines": {"form_1040.social_security": W.get(1, 0), "form_1040.social_security_taxable": taxable,
                            "form_1040.line_6d_lived_apart": key == "mfs_lived_apart"},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
