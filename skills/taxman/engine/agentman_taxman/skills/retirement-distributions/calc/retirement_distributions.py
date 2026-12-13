"""Form 1099-R distributions to Form 1040 lines 4a-4c (IRAs) and 5a-5c (pensions and
annuities). Rules per year in rules/{year}/constants.json."""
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

def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def age_on(dob, on):
    d = date.fromisoformat(dob)
    years = on.year - d.year - ((on.month, on.day) < (d.month, d.day))
    half = (on.month - d.month) % 12 >= 6 if (on.month, on.day) >= (d.month, d.day) else (on.month + 12 - d.month) % 12 >= 6
    return Decimal(years) + (Decimal("0.5") if half else 0)

def one(form, c, tax_year, i, route_8606=()):
    """form: payer, box1_gross, box2a_taxable, box2b_not_determined, box2b_total_distribution,
    box4_withheld, box5_employee_contributions, box7_codes ("7" or "7G"), ira_sep_simple (bool),
    recipient_dob, distribution_date,
    answers: rolled_over (amount rolled over within 60 days or directly), rolled_to_roth (bool),
             qcd (amount paid directly to charity from an IRA), nondeductible_basis (bool),
             roth_contribution_2020_or_earlier (bool, for code T),
             owner (taxpayer|spouse, default taxpayer), early_exception {code, amount} (Form 5329 line 2).
    route_8606: owners whose traditional IRA distributions go through Form 8606 (they have basis)."""
    gaps, oos = [], []
    name = form.get("payer", f"1099-R #{i + 1}")
    codes = list(str(form.get("box7_codes", "")).upper())
    gross, box2a, box5 = dollars(form.get("box1_gross")), form.get("box2a_taxable"), dollars(form.get("box5_employee_contributions"))
    for k in codes:
        if k in c["codes_refer_out"]["value"]:
            oos.append({"item": f"{name}_code_{k}", "why": f"Distribution code {k} ({c['codes_refer_out']['value'][k]}) is not built yet."})
        elif k not in c["codes_supported"]["value"]:
            gaps.append({"gap_id": f"{name}_code", "question": f"The distribution code on the {name} statement ('{k}') isn't recognized. Please check box 7."})
    roth_ira = "Q" in codes or "T" in codes or "J" in codes
    is_ira = bool(form.get("ira_sep_simple")) or roth_ira or "S" in codes
    owner = form.get("owner", "taxpayer")
    exceptions = set()
    to8606 = None
    if "Q" in codes or "H" in codes:
        taxable = 0
        if "H" in codes: exceptions.add("rollover")
    elif "T" in codes and form.get("roth_contribution_2020_or_earlier") is None:
        gaps.append({"gap_id": f"{name}_roth5", "question": f"For the Roth IRA distribution from {name}: did you (or the original owner) first contribute to any Roth IRA for 2020 or earlier?"}); taxable = 0
    elif "T" in codes and form["roth_contribution_2020_or_earlier"]:
        taxable = 0
    elif "T" in codes or "J" in codes:
        to8606 = {"line": "19", "amount": max(0, gross - dollars(form.get("rolled_over")))}; taxable = 0   # Form 8606 Part III
        if form.get("rolled_over"): exceptions.add("rollover")
    elif is_ira and (owner in route_8606 or form.get("nondeductible_basis")) and owner not in route_8606:
        gaps.append({"gap_id": f"{name}_ira_basis", "question": f"You have nondeductible contributions in your traditional IRAs. What is your total basis from your last Form 8606 (line 14) and the value of all your traditional IRAs on December 31, {tax_year}?"}); taxable = gross
    else:
        if box2a in (None, "") and not is_ira:
            if form.get("box2b_not_determined"):
                oos.append({"item": f"{name}_simplified_method", "why": "The payer did not figure the taxable amount. The Simplified Method worksheet is not built yet."})
            taxable = gross - box5
        else:
            taxable = gross if (is_ira and box2a in (None, "")) else dollars(box2a)
    rolled = form.get("rolled_over")
    if "G" in codes and rolled is None:
        if box2a not in (None, "") and dollars(box2a) == 0:
            rolled = gross - box5
        else:
            gaps.append({"gap_id": f"{name}_rollover", "question": f"The {name} payment was a direct rollover. How much went into the new account, and was the new account a Roth IRA or Roth plan account?"}); rolled = 0
    if to8606 is None and is_ira and not roth_ira and "H" not in codes and (owner in route_8606 or (rolled and form.get("rolled_to_roth"))):
        conv = dollars(rolled) if (rolled and form.get("rolled_to_roth")) else 0
        back = 0 if form.get("rolled_to_roth") else dollars(rolled)
        to8606 = {"line": "7", "amount": max(0, gross - conv - back - min(dollars(form.get("qcd")), c["qcd_annual_limit"]["value"])), "conversion": conv}
        if back: exceptions.add("rollover")
        taxable = 0; rolled = 0
    if rolled:
        exceptions.add("rollover")
        if form.get("rolled_to_roth"):
            pass        # rollover to a Roth is taxable: keep the payer's taxable amount
        elif "G" in codes and box2a not in (None, ""):
            taxable = dollars(box2a)   # payer's 2a already excludes the part rolled into a non-Roth account
        else:
            taxable = max(0, (gross - box5 if not is_ira else taxable) - dollars(rolled))
    qcd = dollars(form.get("qcd"))
    if qcd:
        if not is_ira:
            raise ValueError("A qualified charitable distribution must come from an IRA")
        when = date.fromisoformat(form["distribution_date"]) if form.get("distribution_date") else None
        if not (form.get("recipient_dob") and when):
            gaps.append({"gap_id": f"{name}_qcd_age", "question": "What is your date of birth and the date of the charitable distribution? You must be at least 70 1/2 on that date."})
        elif age_on(form["recipient_dob"], when) < Decimal(c["qcd_minimum_age"]["value"]):
            oos.append({"item": f"{name}_qcd_age", "why": "You were under 70 1/2 on the distribution date, so it can't be treated as a charitable distribution."})
        qcd = min(qcd, c["qcd_annual_limit"]["value"])
        if to8606 is None: taxable = max(0, taxable - qcd)
        exceptions.add("qcd")
    early = None
    if "1" in codes or "S" in codes or "J" in codes:
        ex = form.get("early_exception") or {}
        when = form.get("distribution_date")
        if not ex and form.get("recipient_dob") and when and age_on(form["recipient_dob"], date.fromisoformat(when)) >= Decimal(c["early_distribution_age"]["value"]):
            ex = {"code": "12", "amount": None}   # code 1 shown but the recipient was 59 1/2 or older
        early = {"exception_code": ex.get("code"), "exception_amount": ex.get("amount"), "simple_first_two_years": "S" in codes, "is_ira": is_ira,
                 "code_1_only": "1" in codes and "J" not in codes and "S" not in codes}
    return {"payer": name, "owner": owner, "kind": "ira" if is_ira else "pension", "gross": gross, "taxable": max(0, taxable),
            "withheld": dollars(form.get("box4_withheld")), "exceptions": sorted(exceptions), "codes": "".join(codes),
            "to_8606": to8606, "early": early}, gaps, oos

def share(total, parts):
    """Split total across parts in proportion, rounding so the pieces add back to total."""
    s = sum(parts)
    if not s: return [0] * len(parts)
    out = [int((Decimal(total) * p / s).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for p in parts]
    if out: out[-1] += total - sum(out)
    return out

def run(facts, tax_year):
    """facts: forms_1099r [see one()], route_8606 [owners with traditional IRA basis],
    form_8606 {owner: Form 8606 lines} on the second pass, once form-8606 has run."""
    c = load_rules(tax_year)
    rows, gaps, oos = [], [], []
    route = set(facts.get("route_8606") or [])
    for i, f in enumerate(facts.get("forms_1099r", [])):
        r, g, o = one(f, c, tax_year, i, route); rows.append(r); gaps += g; oos += o
    inputs = {}
    for r in rows:
        t = r["to_8606"]
        if not t: continue
        d = inputs.setdefault(r["owner"], {"distributions": 0, "conversions": 0, "roth_distributions": 0})
        if t["line"] == "19": d["roth_distributions"] += t["amount"]
        else: d["distributions"] += t["amount"]; d["conversions"] += t.get("conversion", 0)
    done = facts.get("form_8606") or {}
    pending = sorted(o for o in inputs if o not in done)
    for owner, L in done.items():
        mine = [r for r in rows if r["owner"] == owner and r["to_8606"]]
        for key, line, tax_line in ((lambda t: t["amount"] if t["line"] == "7" else 0, "7", "15c"),
                                    (lambda t: t.get("conversion", 0), "8", "18"), (lambda t: t["amount"] if t["line"] == "19" else 0, "19", "25c")):
            parts = [key(r["to_8606"]) for r in mine]
            for r, x in zip(mine, share(dollars(L.get(tax_line, 0)), parts)):
                r["taxable"] += x
                if line != "8" and r["early"] is not None: r["early"]["amount"] = r["early"].get("amount", 0) + x
        if any(r["early"] and "J" in r["codes"] for r in mine) and dollars(L.get("23")) and dollars(L.get("24")):
            oos.append({"item": f"{owner}_roth_conversion_recapture", "why": "Part of this early Roth IRA distribution may come from conversions in the last 5 years, which adds to Form 5329 line 1. Not built yet."})
    for r in rows:
        if r["early"] is not None and not r["to_8606"]:
            r["early"]["amount"] = r["taxable"]
    out = {}
    for kind, a, b, box in (("ira", "4a", "4b", "4c"), ("pension", "5a", "5b", "5c")):
        rs = [r for r in rows if r["kind"] == kind]
        if not rs: continue
        gross, tax = sum(r["gross"] for r in rs), sum(r["taxable"] for r in rs)
        boxes = sorted({e for r in rs for e in r["exceptions"] if e in ("rollover", "qcd")})
        out[a] = None if gross == tax else gross     # fully taxable: total on line b, line a blank
        out[b] = tax
        out[box] = boxes
    v = {"ira_distributions": out.get("4a") or 0, "ira_taxable": out.get("4b", 0), "pensions": out.get("5a") or 0,
         "pensions_taxable": out.get("5b", 0), "withholding_1099r": sum(r["withheld"] for r in rows)}
    return {"skill": "retirement-distributions", "tax_year": tax_year, "rules_status": c["status"], "per_form": rows, "lines": out,
            "gives_lines": {f"form_1040.{k}": v[k] for k in v} | {"form_1040.line_4c": out.get("4c", []), "form_1040.line_5c": out.get("5c", [])},
            "form_8606_inputs": inputs, "form_8606_pending": pending,
            "early_distributions": {o: [r["early"] for r in rows if r["owner"] == o and r["early"] is not None and r["early"].get("amount")] for o in {r["owner"] for r in rows}},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps and not pending}
