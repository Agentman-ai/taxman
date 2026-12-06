"""Form 8582 (2025): passive activity loss limitations. Parts I-III and the allocation in Parts IV-VIII.
Rules per year in rules/{year}/constants.json."""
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

def modified_agi(agi_without_passive, taxable_social_security=0, ira_deduction=0, deductible_se_tax=0, student_loan_interest=0,
                 savings_bond_exclusion=0, adoption_benefits_exclusion=0):
    """Line 6: AGI figured without any passive activity loss, then without taxable social security, the IRA deduction, the
    deductible part of SE tax, the student loan interest deduction and the savings bond and adoption benefit exclusions.
    Pass only the items that were actually used in agi_without_passive."""
    return max(0, dollars(agi_without_passive) - dollars(taxable_social_security) + dollars(ira_deduction) + dollars(deductible_se_tax)
               + dollars(student_loan_interest) - dollars(savings_bond_exclusion) - dollars(adoption_benefits_exclusion))

def _split(total, weights):
    """Allocate a whole-dollar total by ratio (column (b)); rounding remainder to the largest loss so the column total matches."""
    tw = sum(weights.values())
    if not tw or not total:
        return {k: 0 for k in weights}
    out = {k: dollars(Decimal(total) * Decimal(w) / Decimal(tw)) for k, w in weights.items()}
    diff = total - sum(out.values())
    if diff:
        big = max(weights, key=lambda k: weights[k])
        out[big] += diff
    return out

def run(facts, tax_year):
    """facts: filing_status, lived_apart_all_year (MFS), magi (line 6, see modified_agi), activities [{id, name, part IV|V,
    net (current year net income + / loss -), prior_unallowed (positive, from 2024 Part VII column (c)), report_on,
    entire_disposition (fully taxable, to an unrelated person), disposition_gain (Form 4797 gain or loss on it)}],
    passive_credits (bool: any passive activity credits, which form-8582-cr limits; they rule out the rental-only exception), crd (bool), limited_partner_or_beneficiary_rental (bool)."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    oos = []
    for k, why in (("crd", "Prior-year commercial revitalization deductions"),
                   ("ptp", "Publicly traded partnership losses")):
        if facts.get(k):
            oos.append({"item": f"8582_{k}", "why": f"{why} aren't built."})
    acts = facts.get("activities") or []
    for a in acts:
        if a.get("partial_disposition"):
            oos.append({"item": f"8582_disposition_{a['id']}", "why": f"{a['name']}: a partial disposition isn't built."})
    mfs_together = st == "mfs" and not facts.get("lived_apart_all_year")
    parts = {"IV": [], "V": []}
    allowed, unallowed, freed = {}, {}, {}
    for a in acts:
        p = "V" if (mfs_together or a["part"] != "IV") else "IV"
        net, prior = dollars(a["net"]), dollars(a.get("prior_unallowed"))
        gain = dollars(a.get("disposition_gain")) if a.get("entire_disposition") else 0
        if a.get("entire_disposition") and net + gain - prior < 0:
            # Entire disposition, fully taxable, overall loss: the losses aren't passive (instructions, Dispositions)
            allowed[a["id"]] = max(0, -net) + prior
            freed[a["id"]] = net + gain - prior
            continue
        row = {"id": a["id"], "name": a["name"], "report_on": a.get("report_on"), "a": max(0, net) + max(0, gain), "b": max(0, -net) + max(0, -gain), "c": prior, "own_loss": max(0, -net)}
        o = row["a"] - row["b"] - row["c"]
        row["d" if o >= 0 else "e"] = abs(o)
        parts[p].append(row)
    tot = lambda part, k: sum(r.get(k, 0) for r in parts[part])
    L = {"1a": tot("IV", "a"), "1b": tot("IV", "b"), "1c": tot("IV", "c")}
    L["1d"] = L["1a"] - L["1b"] - L["1c"]
    L.update({"2a": tot("V", "a"), "2b": tot("V", "b"), "2c": tot("V", "c")})
    L["2d"] = L["2a"] - L["2b"] - L["2c"]
    L["3"] = L["1d"] + L["2d"]
    rows = parts["IV"] + parts["V"]
    VI, VII, VIII = [], [], []
    if L["3"] >= 0:
        for r in rows:
            allowed[r["id"]] = r["own_loss"] + r["c"]
    else:
        loss3 = -L["3"]
        L["9"] = 0
        if L["1d"] < 0 and not mfs_together:
            L["4"] = min(-L["1d"], loss3)
            L["5"] = c["phaseout_end"]["value"]["mfs" if st == "mfs" else "other"]
            L["6"] = max(0, dollars(facts.get("magi")))
            if L["6"] >= L["5"]:
                L["9"] = 0
            else:
                L["7"] = L["5"] - L["6"]
                L["8"] = min(dollars(Decimal(L["7"]) * Decimal(c["special_allowance_rate"]["value"])), c["max_special_allowance"]["value"]["mfs" if st == "mfs" else "other"])
                L["9"] = min(L["4"], L["8"])
        L["10"] = L["1a"] + L["2a"]
        L["11"] = L["9"] + L["10"]
        # Part VI: special allowance among Part IV activities with an overall loss
        lossIV = {r["id"]: r["e"] for r in parts["IV"] if r.get("e")}
        col_a7 = {}
        if L["9"]:
            sa = _split(L["9"], lossIV)
            for r in parts["IV"]:
                if r.get("e"):
                    VI.append({"name": r["name"], "a": r["e"], "b": f"{Decimal(r['e']) / sum(lossIV.values()):.4f}", "c": sa[r["id"]], "d": r["e"] - sa[r["id"]]})
                    if r["e"] - sa[r["id"]]:
                        col_a7[r["id"]] = r["e"] - sa[r["id"]]
        else:
            col_a7.update(lossIV)
        col_a7.update({r["id"]: r["e"] for r in parts["V"] if r.get("e")})
        # Part VII: unallowed loss = loss on line 3 less line 9 (Form 8582 instructions, Part VII), allocated by column (a)
        L["unallowed_total"] = loss3 - L["9"]
        un = _split(L["unallowed_total"], col_a7)
        for r in rows:
            if r["id"] in col_a7:
                VII.append({"name": r["name"], "a": col_a7[r["id"]], "b": f"{Decimal(col_a7[r['id']]) / sum(col_a7.values()):.4f}", "c": un[r["id"]]})
                VIII.append({"name": r["name"], "report_on": r["report_on"], "a": r["b"] + r["c"], "b": un[r["id"]], "c": r["b"] + r["c"] - un[r["id"]]})
                unallowed[r["id"]] = un[r["id"]]
                allowed[r["id"]] = r["own_loss"] + r["c"] - un[r["id"]]
            else:
                allowed[r["id"]] = r["own_loss"] + r["c"]      # overall gain, or loss fully covered by the special allowance
    # Who must file: the exception in the Form 8582 instructions
    rental_only = all(r in parts["IV"] for r in rows)
    lim = c["exception"]["value"]["mfs" if st == "mfs" else "other"]
    exception = (rental_only and not any(r["c"] for r in rows) and not facts.get("passive_credits") and not facts.get("limited_partner_or_beneficiary_rental")
                 and (L["1d"] >= 0 or (-L["1d"] <= lim["loss"] and dollars(facts.get("magi")) <= lim["magi"] and (st != "mfs" or facts.get("lived_apart_all_year")))))
    has_loss = any(r["b"] or r["c"] for r in rows)
    required = has_loss and not exception
    return {"skill": "form-8582", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "exception_applies": has_loss and exception, "lines": L, "part_iv": parts["IV"], "part_v": parts["V"],
            "part_vi": VI, "part_vii": VII, "part_viii": VIII,
            "allowed": allowed, "unallowed_to_2026": {k: v for k, v in unallowed.items() if v}, "nonpassive_dispositions": freed,
            "gives_lines": {"schedule_e.passive_allowed": allowed},
            "out_of_scope": oos, "open_items": [], "ready": not oos}
