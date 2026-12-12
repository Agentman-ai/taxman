"""FBAR (FinCEN Form 114): whether each person must file, and the account details to enter in FinCEN's BSA E-Filing
System. The FBAR isn't part of the tax return and can't be mailed with it. Rules per year in rules/{year}/."""
from decimal import Decimal, ROUND_CEILING
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
FINANCIAL = ("deposit", "custodial")


def load_rules(tax_year, name="constants.json"):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), name)
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def up(x):
    """FBAR values are in whole U.S. dollars, rounded up."""
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_CEILING))


def rate_for(acct, rates):
    cur = str(acct.get("currency") or "USD").strip()
    if cur.upper() in ("USD", "US DOLLAR", "U.S. DOLLAR"):
        return Decimal(1), "USD"
    name = rates["iso_codes"]["value"].get(cur.upper(), cur)
    if acct.get("exchange_rate"):
        return Decimal(str(acct["exchange_rate"])), name
    r = rates["units_per_usd"].get(name)
    return (Decimal(r) if r else None), name


def run(facts, tax_year):
    """facts: filing_status, foreign_accounts (same records as form-8938; owner taxpayer|spouse|joint|joint_other,
    signature_only and signer (taxpayer|spouse) for accounts with signature authority but no financial interest,
    financial_account (bool) for an 'other' asset that is an account at a foreign institution, such as a pension or
    an insurance policy with cash value), in_us (bool: the account is located in the U.S.). An account at a foreign branch of a
    U.S. bank (us_payer, not in_us) is a foreign account here even though Form 8938 leaves it out."""
    c, rates = load_rules(tax_year), load_rules(tax_year, "treasury_rates.json")
    limit = c["aggregate_threshold"]["value"]
    st = facts.get("filing_status", "single")
    people = ["taxpayer", "spouse"] if st in ("mfj", "mfs") else ["taxpayer"]
    gaps, notes, rows = [], [], []
    for i, a in enumerate(facts.get("foreign_accounts") or []):
        if a.get("in_us"):
            continue   # an account located in the U.S. isn't a foreign account, even at a foreign bank's U.S. branch
        kind = a.get("kind", "deposit")
        if kind not in FINANCIAL:
            if a.get("financial_account") is None:
                gaps.append({"gap_id": f"fbar_account_{i}", "question": (
                    f"Is {a.get('description') or a.get('institution') or 'this foreign asset'} an account held at a foreign financial "
                    "institution (for example a pension or an insurance policy with a cash value), or an asset held directly (such as "
                    "shares in a foreign company)? Only accounts count for the FBAR.")})
                continue
            if not a.get("financial_account"):
                continue
        rate, name = rate_for(a, rates)
        if a.get("max_value") is None or rate is None:
            gaps.append({"gap_id": f"fbar_value_{i}", "question": f"For the FBAR: the highest balance of {a.get('institution') or 'this account'} during the year, and an exchange rate for {name} if the Treasury table has none."})
            continue
        own = a.get("owner", "taxpayer")
        holders = [a.get("signer", "taxpayer")] if a.get("signature_only") else (people if own == "joint" else [own if own in people else "taxpayer"])
        rows.append({"index": i, "holders": [p for p in holders if p in people], "institution": a.get("institution"),
                     "country": a.get("country"), "account_number": a.get("account_number"), "kind": kind,
                     "joint": own in ("joint", "joint_other"), "signature_only": bool(a.get("signature_only")),
                     "currency": name, "max_value_usd": max(0, up(Decimal(str(a["max_value"])) / rate)),
                     "pension": bool(a.get("pension"))})
    out = {}
    for p in people:
        mine = [r for r in rows if p in r["holders"]]
        total = sum(r["max_value_usd"] for r in mine)
        # FinCEN: an FBAR is required when the maximum value of one account, or the sum of the accounts' maximum values, exceeds $10,000
        out[p] = {"required": total > limit, "aggregate_of_highest_values": total, "accounts": mine,
                  "countries": sorted({r["country"] for r in mine if r["country"]})}
        if out[p]["required"] and any(r["pension"] for r in mine):
            notes.append("Only U.S. IRAs and U.S. tax-qualified retirement plans are exempt from the FBAR. Whether a foreign pension is a "
                         "reportable account depends on how it's held, which Taxman doesn't decide: it counted yours because you said it's "
                         "an account. Check this with a tax professional.")
    any_req = any(v["required"] for v in out.values())
    if st == "mfj" and all(out[p]["required"] for p in people):
        if rows and all(r["joint"] and set(r["holders"]) == set(people) for r in rows):
            notes.append("Every foreign account is held jointly by the two of you, so one spouse can file a single FBAR for both: the other signs "
                         "FinCEN Form 114a (kept with your records, not filed).")
    due = c["due"]["value"]
    return {"skill": "fincen-114", "tax_year": tax_year, "rules_status": c["status"], "required": any_req, "by_person": out,
            "threshold": limit, "due": due["date"], "automatic_extension": due["automatic_extension"], "how": c["how"]["value"],
            "schedule_b": {"7a_required": any_req, "7b_countries": sorted({x for v in out.values() for x in v["countries"]})},
            "open_items": gaps, "notes": notes, "out_of_scope": [],
            "rates_record_date": rates["record_date"]}
