"""Form 8936 and Schedule A (Form 8936), 2025: clean vehicle credits for new (Parts II-III) and previously owned (Part IV)
clean vehicles, including vehicles whose credit was transferred to the dealer at the time of sale. Standard library only.

The business/investment-use part of a new vehicle's credit (line 8) goes to Form 3800 Part III line 1y (form-3800).
Not built (refers out): the qualified commercial clean vehicle credit (Part V, Form 3800 line 1aa), K-1 clean vehicle credits, recapture, and estates and trusts."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def D(x):
    return Decimal(str(x or 0))


def dollars(x):
    return int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def magi_ok(facts, limit):
    """Form 8936 Part I: the credit is allowed if MAGI is at or below the limit for 2025 (line 2, 2025 filing status) or for
    2024 (line 4, 2024 filing status)."""
    st25, st24 = facts["filing_status"], facts.get("filing_status_2024") or facts["filing_status"]
    over25 = dollars(facts.get("magi_2025")) > limit["by_filing_status"][st25]
    if not over25:
        return True, False
    if facts.get("magi_2024") is None:
        return None, True                 # line 8d / 13c needs 2024 MAGI
    return dollars(facts["magi_2024"]) <= limit["by_filing_status"][st24], True


def vehicle(v, facts, c):
    """One Schedule A (Form 8936). Returns the credit amounts for this vehicle and any repayment."""
    name = v.get("description") or v.get("vin") or "vehicle"
    out = {"description": name, "kind": v.get("kind"), "business": 0, "personal": 0, "used": 0, "repay_new": 0, "repay_used": 0,
           "transferred": dollars(v.get("transferred_to_dealer")), "status": None, "lines": {}}
    gaps, oos = [], []
    acq = v.get("acquired")
    if not acq:
        gaps.append({"gap_id": f"8936_{name}_acquired", "question": f"{name}: on what date did you sign the purchase contract and make a payment (down payment or trade-in)? Vehicles acquired after September 30, 2025 don't qualify."})
        return out, gaps, oos
    if date.fromisoformat(acq) >= date.fromisoformat(c["acquired_before"]["value"]):
        out["status"] = "acquired after September 30, 2025: no credit"
        out["repay_new" if v.get("kind") == "new" else "repay_used"] = out["transferred"]
        return out, gaps, oos
    kind = v.get("kind")
    if kind == "commercial":
        oos.append({"item": f"8936_{name}_commercial", "why": "The qualified commercial clean vehicle credit (Part V, Form 3800 line 1aa) isn't built."})
        return out, gaps, oos
    if kind not in ("new", "used"):
        gaps.append({"gap_id": f"8936_{name}_kind", "question": f"{name}: was it new, or previously owned (used)? The dealer's report says which credit applies."})
        return out, gaps, oos
    L = out["lines"]
    new = kind == "new"
    if v.get("resold_within_30_days"):                                    # 8a / 13a
        out["status"] = "resold within 30 days: no credit"
        out["repay_new" if new else "repay_used"] = out["transferred"]
        return out, gaps, oos
    ok, checked_2024 = magi_ok(facts, c["magi_limit_new" if new else "magi_limit_used"])   # 8c-8d / 13b-13c
    if ok is None:
        gaps.append({"gap_id": "8936_magi_2024", "question": f"Your {c['tax_year']} modified AGI is over the clean vehicle limit. What was your {c['tax_year'] - 1} AGI and filing status? The credit is allowed if either year is under the limit."})
        return out, gaps, oos
    if not ok:
        out["status"] = "modified AGI over the limit in 2024 and 2025: no credit"
        out["repay_new" if new else "repay_used"] = out["transferred"]
        return out, gaps, oos
    if out["transferred"]:
        out["status"] = "credit transferred to the dealer and you qualify: nothing more to claim"
        return out, gaps, oos
    if v.get("for_resale") or v.get("leased_from_other"):                  # 8e / 13f
        out["status"] = "not acquired for your own use: no credit"
        return out, gaps, oos
    if new:
        if v.get("tentative_credit") is None:
            gaps.append({"gap_id": f"8936_{name}_tentative", "question": f"{name}: what maximum credit does the dealer's (seller's) report show? It's usually $7,500 or $3,750."})
            return out, gaps, oos
        L["9"] = dollars(v["tentative_credit"])
        pct = D(v.get("business_use_percent") or 0) / 100
        L["10"] = f"{pct * 100:.2f}%"
        L["11"] = dollars(D(L["9"]) * pct)
        L["12"] = L["9"] - L["11"]
        out["business"], out["personal"] = L["11"], L["12"]
        out["status"] = "new clean vehicle"
        return out, gaps, oos
    if v.get("prior_used_credit_within_3_years"):                           # 13d
        out["status"] = "a previously owned clean vehicle credit was claimed within 3 years: no credit"
        return out, gaps, oos
    price = dollars(v.get("sales_price"))
    if price > c["used_max_price"]["value"]:                               # 13e
        out["status"] = "sales price over $25,000: no credit"
        return out, gaps, oos
    if facts.get("claimed_as_dependent"):                                  # 13g
        out["status"] = "can be claimed as a dependent: no credit"
        return out, gaps, oos
    if v.get("model_year") and int(v["model_year"]) > int(acq[:4]) - c["used_model_year_gap"]["value"]:
        out["status"] = "model year less than 2 years before the year acquired: not a previously owned clean vehicle"
        return out, gaps, oos
    L["14"] = price
    L["15"] = dollars(D(price) * D(c["used_rate"]["value"]))
    L["16"] = c["used_max"]["value"]
    L["17"] = min(L["15"], L["16"])
    out["used"] = L["17"]
    out["status"] = "previously owned clean vehicle"
    return out, gaps, oos


def run(facts, tax_year):
    """facts: filing_status, filing_status_2024, magi_2025 (Form 8936 line 2: Form 1040 line 11a plus excluded Puerto Rico,
    Form 2555 and Form 4563 income), magi_2024 (line 4), claimed_as_dependent, tax_line_18 (Form 1040 line 18),
    schedule_3 {line: amount} (credits already figured: 1-4, 5b, 6d, 6l), vehicles [{description, vin, kind: "new" | "used" |
    "commercial", acquired (contract and payment date), placed_in_service, transferred_to_dealer (amount on the seller's report),
    resold_within_30_days, for_resale, leased_from_other, tentative_credit (new: the seller's report), business_use_percent,
    sales_price (used), model_year (used), prior_used_credit_within_3_years (used)}]."""
    c = load_rules(tax_year)
    base = {"skill": "form-8936", "tax_year": tax_year, "rules_status": c["status"]}
    vs = facts.get("vehicles") or []
    rows, gaps, oos = [], [], []
    for v in vs:
        r, g, o = vehicle(v, facts, c)
        rows.append(r); gaps += g; oos += o
    s3 = {k: dollars(x) for k, x in (facts.get("schedule_3") or {}).items()}
    t18 = dollars(facts.get("tax_line_18"))
    L = {"2": dollars(facts.get("magi_2025"))}
    if facts.get("magi_2024") is not None:
        L["4"] = dollars(facts["magi_2024"])
    L["6"] = sum(r["business"] for r in rows)
    L["8"] = L["6"]
    L["14"] = sum(r["used"] for r in rows)                                  # Part IV first: line 11 subtracts line 6m
    L["15"] = t18
    L["16"] = sum(s3.get(k, 0) for k in c["line_16_credits"]["value"])
    L["17"] = max(0, L["15"] - L["16"])
    L["18"] = min(L["14"], L["17"])
    L["9"] = sum(r["personal"] for r in rows)
    L["10"] = t18
    L["11"] = sum(s3.get(k, 0) for k in c["line_11_credits"]["value"] if k != "6m") + L["18"]
    L["12"] = max(0, L["10"] - L["11"])
    L["13"] = min(L["9"], L["12"])
    notes = []
    if L["13"] < L["9"]:
        notes.append(f"{L['9'] - L['13']} of the new clean vehicle credit can't be used because of the tax limit; it's lost (no carryforward).")
    if L["18"] < L["14"]:
        notes.append(f"{L['14'] - L['18']} of the previously owned clean vehicle credit can't be used because of the tax limit; it's lost.")
    repay_new, repay_used = sum(r["repay_new"] for r in rows), sum(r["repay_used"] for r in rows)
    return {**base, "required": bool(vs), "lines": L, "vehicles": rows, "notes": notes,
            "basis_reduction": {r["description"]: r["lines"].get("9") or r["lines"].get("17") or (r["transferred"] if not (r["repay_new"] or r["repay_used"]) else 0)
                                for r in rows},
            "gives_lines": {"schedule_3.line_6f": L["13"], "schedule_3.line_6m": L["18"], "form_3800.line_1y": L["8"],
                            "schedule_2.line_1b": repay_new, "schedule_2.line_1c": repay_used},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not [g for g in gaps if "question" in g]}
