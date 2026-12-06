"""Form 8283 (Rev. December 2025): noncash charitable contributions. Works out the deductible amount of each noncash gift
(Pub. 526, 2025), sorts gifts into Section A or Section B, checks the columns and attachments the instructions require,
and gives Schedule A line 12 (gifts other than by cash or check). Standard library only; whole dollars, rounded half up."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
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


def held_more_than_one_year(acquired, contributed):
    """Held more than 1 year: given after the anniversary of the acquisition date. "VARIOUS" or "INHERITED" count as long."""
    if acquired in ("INHERITED",):
        return True
    if not acquired or acquired == "VARIOUS":
        return None
    a, c = date.fromisoformat(acquired), date.fromisoformat(contributed)
    try:
        anniv = a.replace(year=a.year + 1)
    except ValueError:            # February 29
        anniv = date(a.year + 1, 3, 1)
    return c > anniv


def item_amount(it, c):
    """Deductible amount of one gift and any reason it is limited or refused. it: kind, fmv, basis, date_acquired,
    date_contributed, held_over_12_months (for VARIOUS), good_used_condition, gross_proceeds, vehicle_exception,
    acknowledgment_attached, related_use, inventory."""
    fmv, basis, kind = dollars(it.get("fmv")), dollars(it.get("basis")), it.get("kind", "other")
    notes, refer = [], []
    if kind == "vehicle":
        gp = it.get("gross_proceeds")
        if it.get("vehicle_exception"):     # significant use or material improvement, or given to a needy individual
            amt = fmv
        elif gp is not None and dollars(gp) <= c["vehicle_small_cap"]["value"]:
            amt = min(c["vehicle_small_cap"]["value"], fmv)
        elif gp is not None:
            amt = min(fmv, dollars(gp))
        else:
            return 0, ["The charity's Form 1098-C (or other acknowledgment) shows whether it sold the vehicle and for how much; the deduction depends on it."], refer, True
        if amt > c["filing_threshold"]["value"] and not it.get("acknowledgment_attached"):
            return 0, ["A vehicle deduction over $500 needs the contemporaneous written acknowledgment (Form 1098-C, Copy B) attached to Form 8283."], refer, True
        return amt, notes, refer, False
    if kind in ("clothing", "household") and not it.get("good_used_condition", True):
        if fmv > c["filing_threshold"]["value"] and it.get("qualified_appraisal"):
            notes.append("Not in good used condition: deductible only because it is a single item over $500 with a qualified appraisal (Section B).")
            return fmv, notes, refer, False
        return 0, ["Clothing and household items not in good used condition or better aren't deductible (unless a single item over $500 with a qualified appraisal)."], refer, False
    if it.get("bargain_sale"):
        refer.append({"item": "form_8283_bargain_sale", "why": f"{it.get('description')}: a bargain sale splits basis between the sale and the gift; not built."})
        return 0, notes, refer, False
    long = it.get("held_over_12_months") if it.get("date_acquired") in (None, "VARIOUS") else held_more_than_one_year(it.get("date_acquired"), it["date_contributed"])
    if long is None:
        return 0, ["Was the property held more than 1 year? Property held 1 year or less is limited to its basis."], refer, True
    if it.get("inventory") or not long:
        return min(fmv, basis) if fmv > basis else fmv, notes, refer, False      # ordinary income property: FMV less the short-term gain
    if fmv > basis:     # capital gain property that went up in value: FMV, under the 30% (or 20%) limit in schedule-a
        if kind == "tangible" and it.get("related_use") is False:
            notes.append("Tangible personal property put to an unrelated use: reduced to basis.")
            return basis, notes, refer, False
        if it.get("donee_private_foundation") and kind != "public_security":
            refer.append({"item": "charity_special_gifts", "why": f"{it.get('description')}: appreciated property other than publicly traded stock given to a private nonoperating foundation is reduced by its appreciation; not built."})
            return 0, notes, refer, False
        it["_capital_gain"] = True
    return fmv, notes, refer, False


def run(facts, tax_year):
    """facts: noncash_gifts: [{description, donee, donee_private_foundation, kind ("clothing"|"household"|"vehicle"|
    "public_security"|"nonpublic_security"|"art"|"tangible"|"real_estate"|"other"), similar_group, fmv, basis, date_contributed,
    date_acquired ("YYYY-MM-DD"|"VARIOUS"|"INHERITED"), how_acquired, fmv_method, good_used_condition, qualified_appraisal,
    gross_proceeds, vehicle_exception, acknowledgment_attached, vin, related_use, inventory, bargain_sale, partial_interest}]."""
    c = load_rules(tax_year)
    gifts = facts.get("noncash_gifts") or []
    oos, gaps, rows, notes = [], [], [], []
    for i, it in enumerate(gifts):
        if it.get("partial_interest") or it.get("kind") == "real_estate":
            oos.append({"item": "form_8283_partial_interest_or_real_estate", "why": f"{it.get('description')}: partial interests, restricted use and real estate (Section B Part II, conservation rules) aren't built."})
        it = dict(it)
        amt, n, refer, ask = item_amount(it, c)
        oos += refer
        for x in n:
            (gaps.append({"gap_id": f"8283_{i}", "question": x}) if ask else notes.append(f"{it.get('description')}: {x}"))
        rows.append({**it, "deduction": amt, "_i": i})
    groups = {}
    for r in rows:
        groups.setdefault(r.get("similar_group") or r.get("description"), []).append(r)
    sec_a, sec_b = [], []
    for g, items in groups.items():
        total = sum(r["deduction"] for r in items)
        claimed = sum(dollars(r.get("fmv")) for r in items)
        not_good = any(r.get("kind") in ("clothing", "household") and not r.get("good_used_condition", True) and r["deduction"] > c["filing_threshold"]["value"] for r in items)
        if total <= c["filing_threshold"]["value"] and not not_good:
            continue
        always_a = all(r.get("kind") == "public_security" or (r.get("kind") == "vehicle" and r.get("acknowledgment_attached")) or r.get("inventory") for r in items)
        b = not_good or (total > c["section_b_threshold"]["value"] and not always_a)
        (sec_b if b else sec_a).append({"group": g, "items": [r.get("description") for r in items], "deduction": total})
        for r in items:
            j = r["_i"]
            need = ["date_contributed", "fmv"] + ([] if b else ["fmv_method"])
            need += ["date_acquired", "how_acquired"]
            if not (r.get("kind") == "public_security" and (r.get("date_acquired") == "INHERITED" or held_more_than_one_year(r.get("date_acquired"), r["date_contributed"]) or r.get("held_over_12_months"))):
                need.append("basis")
            if r.get("kind") == "vehicle" and not r.get("acknowledgment_attached") and not r.get("vin"):
                need.append("vin")
            miss = [k for k in need if r.get(k) in (None, "")]
            if miss:
                gaps.append({"gap_id": f"8283_{j}_columns", "question": f"{r.get('description')}: Form 8283 needs {', '.join(miss)}."})
        if b:
            if not all(r.get("qualified_appraisal") for r in items):
                gaps.append({"gap_id": f"8283_{g}_appraisal", "question": f"{g}: a deduction over $5,000 needs a qualified appraisal (signed no earlier than 60 days before the gift, received by the return's due date) and the appraiser's and charity's signatures in Section B. Do you have it?"})
            if total > c["attach_appraisal_over"]["value"] or not_good or any(r.get("kind") == "art" and r["deduction"] >= c["art_attach_appraisal_at"]["value"] for r in items):
                notes.append(f"{g}: attach a complete copy of the signed appraisal to the return.")
    total = sum(r["deduction"] for r in rows)
    required = bool(sec_a or sec_b)
    special = any(o["item"] == "charity_special_gifts" for o in oos)
    hard = oos
    by_kind = {"noncash_50": 0, "capital_gain_50": 0, "noncash_other_orgs": 0, "capital_gain_other_orgs": 0}
    for r in rows:      # Pub. 526 Worksheet 2 categories: capital gain property and other noncash gifts, 50% limit organizations or not
        k = ("capital_gain" if r.get("_capital_gain") else "noncash") + ("_other_orgs" if r.get("donee_private_foundation") else "_50")
        by_kind[k] += r["deduction"]
    return {"skill": "form-8283", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "items": [{"description": r.get("description"), "deduction": r["deduction"]} for r in rows],
            "section_a": sec_a, "section_b": sec_b, "notes": notes,
            "gives_lines": {"schedule_a.charitable_noncash": by_kind["noncash_50"], "schedule_a.charitable_capital_gain_50": by_kind["capital_gain_50"],
                            "schedule_a.charitable_noncash_other_orgs": by_kind["noncash_other_orgs"],
                            "schedule_a.charitable_capital_gain_other_orgs": by_kind["capital_gain_other_orgs"],
                            "schedule_a.noncash_total": total, "schedule_a.charity_special_gifts": special,
                            "schedule_a.form_8283_completed": required or not gifts},
            "out_of_scope": oos, "open_items": gaps,
            "ready": not hard and not [g for g in gaps if "question" in g]}
