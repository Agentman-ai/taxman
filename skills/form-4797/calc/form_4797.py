"""Form 4797 (2025): sales of business and rental property. Part I (section 1231), Part II (ordinary),
Part III (sections 1245 and 1250 recapture), and lines 1-9 of the Unrecaptured Section 1250 Gain Worksheet
(Schedule D instructions). Rules per year in rules/{year}/constants.json."""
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

def held_more_than_one_year(acquired, sold):
    """More than 1 year: sold after the anniversary of the acquisition date (holding period starts the day after)."""
    a, s = date.fromisoformat(acquired), date.fromisoformat(sold)
    try:
        anniv = a.replace(year=a.year + 1)
    except ValueError:
        anniv = a.replace(year=a.year + 1, day=28)
    return s > anniv

def run(facts, tax_year):
    """facts: dispositions [{description, kind: "1250" (buildings, residential or nonresidential) | "1245" (appliances, furniture,
    equipment, land improvements other than buildings) | "land" | "1231_other" (other nondepreciable business property) |
    "open_account_repayment" (S corporation open account loan repaid above its basis: sales_price = the Form 7203 line 34 gain, Part II line 10),
    date_acquired, date_sold, sales_price (gross, line 20 / column d), cost_basis (cost plus improvements), selling_expenses,
    depreciation (allowed or allowable through the date of sale, including 2025), accelerated_depreciation (bool: anything
    other than straight line on a building, or a special allowance), reported_on_1099s (bool), activity (schedule-e property name),
    section_121 (bool: ever your main home), installment (bool), related_party (bool), casualty (bool)}],
    prior_1231_losses (line 8: nonrecaptured net section 1231 losses from the 5 preceding years), k1_1231 (K-1 box 10 / box 9),
    form_6252_line_4 / form_6252_line_10 (installment sale gain from Form 6252 line 26 or 37), form_6252_recapture (Form 6252 line 12)."""
    c = load_rules(tax_year)
    oos, gaps = [], []
    if dollars(facts.get("k1_1231")):
        oos.append({"item": "4797_k1_1231", "why": "Section 1231 gain or loss from a K-1 (1065 box 10 or 1120-S box 9) isn't built."})
    p1, p2, p3 = [], [], []
    by_activity = {}
    for d in facts.get("dispositions") or []:
        name = d.get("description", "property")
        for k, why in (("section_121", "a home that was ever your main home (section 121 exclusion, Pub. 523)"), ("installment", "an installment sale (Form 6252)"),
                       ("related_party", "a sale to a related party (section 1239 and installment rules)"), ("casualty", "a casualty or theft (Form 4684)"),
                       ("like_kind", "a like-kind exchange (Form 8824)")):
            if d.get(k):
                oos.append({"item": f"4797_{name}_{k}", "why": f"{name}: {why} isn't built."})
        kind = d.get("kind")
        if kind not in ("1250", "1245", "land", "1231_other", "open_account_repayment"):
            gaps.append({"gap_id": f"4797_{name}_kind", "question": f"{name}: is it a building, land, or equipment and furnishings? Buildings and land are reported separately (Form 4797 instructions)."})
            continue
        if kind == "1250" and d.get("accelerated_depreciation"):
            oos.append({"item": f"4797_{name}_additional_depreciation", "why": f"{name}: depreciation faster than straight line (line 26a additional depreciation) isn't built."})
        if not d.get("date_acquired") or not d.get("date_sold"):
            gaps.append({"gap_id": f"4797_{name}_dates", "question": f"{name}: when did you buy it and when did you sell it?"})
            continue
        dep = dollars(d.get("depreciation")) if kind in ("1250", "1245") else 0
        if kind in ("1250", "1245") and d.get("depreciation") is None:
            gaps.append({"gap_id": f"4797_{name}_depreciation", "question": f"{name}: how much depreciation was allowed or allowable from when it was placed in service through the sale date (including {tax_year})?"})
        price = dollars(d.get("sales_price"))
        basis = dollars(d.get("cost_basis")) + dollars(d.get("selling_expenses"))
        adj = basis - dep
        gain = price - adj
        row = {"description": name, "kind": kind, "date_acquired": d["date_acquired"], "date_sold": d["date_sold"], "activity": d.get("activity"),
               "reported_on_1099s": bool(d.get("reported_on_1099s")), "price": price}
        long = held_more_than_one_year(d["date_acquired"], d["date_sold"])
        if kind == "open_account_repayment":    # S corporation open account debt repaid above its reduced basis: ordinary gain (i7203, line 34)
            row.update({"part": "II", "line": "10", "d": price, "e": 0, "f": basis, "g": gain})
            p2.append(row)
        elif not long:
            row.update({"part": "II", "line": "10", "d": price, "e": dep, "f": basis, "g": gain})
            p2.append(row)
        elif kind in ("1250", "1245") and gain > 0:
            col = {"20": price, "21": basis, "22": dep, "23": adj, "24": gain}
            if kind == "1245":
                col["25a"] = dep
                col["25b"] = min(gain, dep)
                ordinary = col["25b"]
            else:
                col["26a"] = 0
                col["26b"] = col["26e"] = col["26f"] = 0
                col["26g"] = 0     # straight line: no section 1250 recapture (Form 4797 line 26)
                ordinary = 0
            row.update({"part": "III", "column": col, "ordinary": ordinary})
            p3.append(row)
        else:
            row.update({"part": "I", "line": "2", "d": price, "e": dep, "f": basis, "g": gain})
            p1.append(row)
        if d.get("activity"):
            by_activity[d["activity"]] = by_activity.get(d["activity"], 0) + gain
    L = {}
    L["1a"] = sum(r["price"] for r in p1 + p2 + p3 if r["reported_on_1099s"])
    L["2"] = sum(r["g"] for r in p1)
    L["30"] = sum(r["column"]["24"] for r in p3)
    L["31"] = sum(r["ordinary"] for r in p3)
    L["32"] = L["30"] - L["31"]
    L["4"] = dollars(facts.get("form_6252_line_4"))          # Form 6252 line 26 or 37, section 1231 property held more than 1 year
    L["6"] = L["32"]
    L["7"] = L["2"] + L["4"] + L["6"]
    to_sched_d, L["11"], L["12"] = 0, 0, 0
    prior = dollars(facts.get("prior_1231_losses"))
    if L["7"] <= 0:
        L["11"] = L["7"]
    elif prior:
        L["8"] = prior
        L["9"] = max(0, L["7"] - L["8"])
        L["12"] = L["7"] if L["9"] == 0 else L["8"]
        to_sched_d = L["9"]
    else:
        to_sched_d = L["7"]
    L["10"] = sum(r["g"] for r in p2) + dollars(facts.get("form_6252_line_10"))   # "From Form 6252" for property held 1 year or less
    L["13"] = L["31"] + dollars(facts.get("form_6252_recapture"))         # Form 6252 line 12 (year of sale)
    L["17"] = L["10"] + L["11"] + L["12"] + L["13"]
    L["18b"] = L["17"]
    # Unrecaptured Section 1250 Gain Worksheet, lines 1-9 (Schedule D instructions); lines 10-18 are in schedule-d
    W = {}
    if L["7"] > 0:
        W["1"] = sum(min(r["column"]["22"], r["column"]["24"]) for r in p3 if r["kind"] == "1250")
        W["2"] = sum(r["column"]["26g"] for r in p3 if r["kind"] == "1250")
        W["3"] = W["1"] - W["2"]
        W["4"] = W["5"] = 0
        W["6"] = W["3"] + W["4"] + W["5"]
        W["7"] = min(W["6"], L["7"])
        W["8"] = L.get("8", 0)
        W["9"] = max(0, W["7"] - W["8"])
    required = bool(p1 or p2 or p3 or L["4"] or L["10"] or L["13"])
    return {"skill": "form-4797", "tax_year": tax_year, "rules_status": c["status"], "required": required,
            "lines": L, "part_i": p1, "part_ii": p2, "part_iii": p3, "unrecaptured_1250_worksheet": W,
            "gain_by_activity": by_activity,
            "gives_lines": {"schedule_d.line_11": to_sched_d, "schedule_1.line_4": L["18b"],
                            "schedule_d.unrecaptured_1250_worksheet_line_9": W.get("9", 0)},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
