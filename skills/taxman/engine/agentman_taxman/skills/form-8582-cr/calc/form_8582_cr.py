"""Form 8582-CR (Rev. December 2024, for 2025): passive activity credit limits for individuals. Part I sorts each credit into
Worksheets 1-4 (rental real estate with active participation; rehabilitation and pre-1990 low-income housing; post-1989
low-income housing; all others), line 6 is the tax on net passive income, Parts II-IV are the special allowances, Part V line 37
the credit allowed, and Worksheets 5-9 split the allowed and unallowed credit by activity and credit. The allowed credits go to
Form 3800 Part I line 3 (non-specified) and Part II line 33 (specified credits). Standard library only."""
from decimal import Decimal, ROUND_HALF_UP
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ("rental_active", "rehab_or_pre1990_lihtc", "lihtc_post1989", "other")


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _split(total, items):
    """Worksheets 5-8: total x (each item's credit / total credits), whole dollars; the rounding remainder goes to the largest item."""
    tw = sum(v for _, v in items)
    if not tw:
        return {k: 0 for k, _ in items}
    out = {k: dollars(Decimal(total) * v / tw) for k, v in items}
    diff = total - sum(out.values())
    if diff and items:
        k = max(items, key=lambda kv: kv[1])[0]
        out[k] += diff
    return out


def tax_attributable(taxfn, ti, amount):
    """The instructions' worksheets for lines 6, 15, 27 and 35: tax on taxable income less tax on taxable income without the amount."""
    ti = max(0, dollars(ti))
    return max(0, taxfn(ti) - taxfn(max(0, ti - max(0, dollars(amount)))))


def run(facts, tax_year, taxfn):
    """facts: filing_status, lived_apart_all_year (MFS), credits [{activity, form_3800_line (Part III line, e.g. 1f, 4d, 4e), kind
    (rental_active | rehab_or_pre1990_lihtc | lihtc_post1989 | other), current, prior_unallowed, active_participation_prior_year
    (rental_active prior-year credits: active participation both that year and 2025), year (originating year of the prior
    unallowed credit, optional)}], net_passive_income (Form 8582 line 3 if income, or the passive income when Form 8582 isn't
    needed), disposition_overall_loss (an entire disposition's overall loss, which reduces it), taxable_income (Form 1040 line 15),
    magi (line 10), form_8582_line_9 (special allowance used by losses), specified_lines (Form 3800 Part III lines that are
    specified credits). taxfn(taxable_income) -> tax by the method used on the return."""
    c = load_rules(tax_year)
    st = facts["filing_status"]
    mfs = st == "mfs"
    together = mfs and not facts.get("lived_apart_all_year")
    k = "mfs" if mfs else "other"
    oos, notes = [], []
    spec = set(facts.get("specified_lines") or [])
    items = []
    for i, x in enumerate(facts.get("credits") or []):
        kind = x.get("kind", "other")
        if kind not in KINDS:
            raise ValueError(f"credit kind must be one of {KINDS}")
        if x.get("ptp"):
            oos.append({"item": f"8582cr_{x.get('activity')}_ptp", "why": "Credits from a publicly traded partnership use separate worksheets (PTP rules); not built."})
        cur, prior = dollars(x.get("current")), dollars(x.get("prior_unallowed"))
        line = str(x.get("form_3800_line") or "1zz")
        if line == "3" or x.get("empowerment_zone"):
            oos.append({"item": f"8582cr_{x.get('activity')}_8844", "why": "A passive empowerment zone credit (Form 3800 lines 23-24) isn't built."})
        ws = kind
        if together:
            ws = "other"           # MFS living together: Worksheet 4, and no Parts II-IV
        if ws == "rental_active" and prior and x.get("active_participation_prior_year") is False:
            # a prior-year credit without active participation in both years goes to Worksheet 4 (line 1 note)
            items.append({"id": f"{i}p", "activity": x.get("activity"), "line": line, "ws": "other", "current": 0, "prior": prior, "year": x.get("year")})
            prior = 0
        items.append({"id": str(i), "activity": x.get("activity"), "line": line, "ws": ws, "current": cur, "prior": prior, "year": x.get("year")})
    for it in items:
        it["total"] = it["current"] + it["prior"]
    tot = lambda ws, key: sum(it[key] for it in items if it["ws"] == ws)
    L = {}
    for n, ws in (("1", "rental_active"), ("2", "rehab_or_pre1990_lihtc"), ("3", "lihtc_post1989"), ("4", "other")):
        L[n + "a"], L[n + "b"] = tot(ws, "current"), tot(ws, "prior")
        L[n + "c"] = L[n + "a"] + L[n + "b"]
    L["5"] = L["1c"] + L["2c"] + L["3c"] + L["4c"]
    ti = dollars(facts.get("taxable_income"))
    npi = max(0, dollars(facts.get("net_passive_income")) - max(0, dollars(facts.get("disposition_overall_loss"))))
    L["6"] = tax_attributable(taxfn, ti, npi) if npi else 0
    L["7"] = max(0, L["5"] - L["6"])
    magi = max(0, dollars(facts.get("magi")))
    l9_8582 = dollars(facts.get("form_8582_line_9"))
    L["16"] = L["30"] = L["36"] = 0
    if L["7"] == 0:
        notes.append("The tax on net passive income covers all the passive credits, so they are all allowed (line 7 is zero).")
        L["37"] = L["5"]
    else:
        part2 = False
        if L["1c"] and not together:
            part2 = True
            L["8"] = min(L["1c"], L["7"])
            L["9"] = c["part_ii_phaseout_start"]["value"][k]
            L["10"] = magi
            if L["10"] >= L["9"]:
                L["16"] = 0
            else:
                L["11"] = L["9"] - L["10"]
                L["12"] = min(dollars(Decimal(L["11"]) * Decimal(c["phaseout_rate"]["value"])), c["max_special_allowance"]["value"][k])
                L["13"] = l9_8582
                L["14"] = max(0, L["12"] - L["13"])
                L["15"] = tax_attributable(taxfn, ti, L["14"])
                L["16"] = min(L["8"], L["15"])
        part3 = False
        if L["2c"] and not together:
            part3 = True
            L["17"] = L["7"]; L["18"] = L["16"]; L["19"] = max(0, L["17"] - L["18"])
            if L["19"] == 0:
                L["30"] = L["36"] = 0
            else:
                L["20"] = min(L["2c"], L["19"])
                if part2 and magi <= c["part_iii_skip_magi"]["value"][k] and "15" in L:
                    L["27"] = L["15"]
                else:
                    L["21"] = c["part_iii_phaseout_start"]["value"][k]
                    L["22"] = magi
                    if L["22"] >= L["21"]:
                        L["27"] = None
                    else:
                        L["23"] = L["21"] - L["22"]
                        L["24"] = min(dollars(Decimal(L["23"]) * Decimal(c["phaseout_rate"]["value"])), c["max_special_allowance"]["value"][k])
                        L["25"] = l9_8582
                        L["26"] = max(0, L["24"] - L["25"])
                        L["27"] = tax_attributable(taxfn, ti, L["26"])
                if L["27"] is None:
                    L["30"] = 0
                else:
                    L["28"] = L["18"]
                    L["29"] = max(0, L["27"] - L["28"])
                    L["30"] = min(L["20"], L["29"])
        if L["3c"] and not together and not (part3 and L.get("19") == 0):
            L["31"] = L["19"] if part3 else max(0, L["7"] - L["16"])
            L["32"] = L["30"]
            L["33"] = max(0, L["31"] - L["32"])
            if L["33"] == 0:
                L["36"] = 0
            else:
                L["34"] = min(L["3c"], L["33"])
                cap = c["max_special_allowance"]["value"][k]
                W = {"A": ti, "B": taxfn(ti), "C": cap, "D": l9_8582}
                W["E"] = max(0, W["C"] - W["D"]); W["F"] = max(0, W["A"] - W["E"]); W["G"] = taxfn(W["F"])
                W["H"] = W["B"] - W["G"]; W["I"] = L["16"] + L["30"]; W["J"] = max(0, W["H"] - W["I"])
                L["line_35_worksheet"] = W
                L["35"] = W["J"]
                L["36"] = min(L["34"], L["35"])
        L["37"] = min(L["5"], L["6"] + L["16"] + L["30"] + L["36"])
    # Worksheets 5-9: allocate
    allowed = {it["id"]: 0 for it in items}
    ws8 = []
    for ws, line in (("rental_active", "16"), ("rehab_or_pre1990_lihtc", "30"), ("lihtc_post1989", "36")):
        grp = [it for it in items if it["ws"] == ws and it["total"]]
        if not grp:
            continue
        share = _split(L[line], [(it["id"], it["total"]) for it in grp])
        for it in grp:
            allowed[it["id"]] += share[it["id"]]
            d = it["total"] - share[it["id"]]
            if d:
                ws8.append((it["id"], d))
    ws8 += [(it["id"], it["total"]) for it in items if it["ws"] == "other" and it["total"]]
    unallowed_total = L["5"] - L["37"]
    un = _split(unallowed_total, ws8) if ws8 else {}
    for iid, a in ws8:
        allowed[iid] += a - un.get(iid, 0)
    rows = []
    for it in items:
        rows.append({"activity": it["activity"], "form_3800_line": it["line"], "worksheet": it["ws"], "credit": it["total"],
                     "allowed": allowed[it["id"]], "unallowed": it["total"] - allowed[it["id"]], "year": it.get("year")})
    by = lambda pred, key: sum(r[key] for r in rows if pred(r))
    is_spec = lambda r: r["form_3800_line"] in spec or r["form_3800_line"].startswith("4")
    g = {"form_3800.line_2": by(lambda r: not is_spec(r), "credit"), "form_3800.line_3": by(lambda r: not is_spec(r), "allowed"),
         "form_3800.line_32": by(is_spec, "credit"), "form_3800.line_33": by(is_spec, "allowed"),
         "form_3800.passive_allowed_items": [{"line": r["form_3800_line"], "year": r.get("year") or tax_year, "amount": r["allowed"]} for r in rows if r["allowed"]]}
    if unallowed_total:
        notes.append(f"${unallowed_total:,} of passive activity credit isn't allowed for {tax_year}; it carries forward by activity (keep Worksheet 9).")
    return {"skill": "form-8582-cr", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["5"]), "lines": L,
            "allocation": rows, "unallowed_to_2026": [{"activity": r["activity"], "form_3800_line": r["form_3800_line"], "kind": r["worksheet"], "amount": r["unallowed"]}
                                                      for r in rows if r["unallowed"]],
            "gives_lines": g, "notes": notes, "out_of_scope": oos, "open_items": [], "ready": not oos}
