"""Expat intake helpers: pay from a non-calendar tax year (such as the U.K.'s, April 6 to April 5) moved onto the calendar
year from payslip year-to-date figures; amounts in a foreign currency converted to dollars; and foreign-currency share lots
turned into Schedule D sales in dollars. Rates per year in rules/{year}/irs_yearly_average.json."""
from decimal import Decimal, ROUND_HALF_UP
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))


def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "irs_yearly_average.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)


def cents(x):
    return Decimal(str(x or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def dollars(x):
    return int(Decimal(str(x or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calendar_year(pay):
    """pay: {fields: [...], prior_fiscal_year_total: {field: amount} (the year-end statement, e.g. the U.K. P60, for the
    tax year that ended in this calendar year), prior_year_ytd_at_december: {field: amount} (the year-to-date on the last
    payslip of the previous December), ytd_at_december: {field: amount} (the year-to-date on this December's last payslip)}.
    Calendar year = (year-end total - last December's year-to-date) + this December's year-to-date, field by field.
    A job that started during the year leaves the missing parts out (zero)."""
    fields = pay.get("fields") or sorted(set(pay.get("ytd_at_december") or {}) | set(pay.get("prior_fiscal_year_total") or {}))
    out, gaps = {}, []
    prior_total, prior_dec, dec = (pay.get(k) or {} for k in ("prior_fiscal_year_total", "prior_year_ytd_at_december", "ytd_at_december"))
    for f in fields:
        early = cents(prior_total.get(f)) - cents(prior_dec.get(f))
        if early < 0:
            gaps.append(f"{f}: last December's year-to-date ({prior_dec.get(f)}) is more than the year-end total ({prior_total.get(f)}); check both documents.")
        out[f] = {"january_to_fiscal_year_end": str(early), "fiscal_year_start_to_december": str(cents(dec.get(f))),
                  "calendar_year": str(early + cents(dec.get(f)))}
    return out, gaps


def rate_for(currency, tax_year, rate=None):
    """(units per dollar, source). A given rate (one posted rate, used consistently) wins; otherwise the IRS yearly average."""
    if rate:
        return Decimal(str(rate)), "rate given"
    r = load_rules(tax_year)
    name = r["iso_codes"]["value"].get(str(currency).upper(), currency)
    v = r["units_per_usd"].get(name)
    return (Decimal(v), f"IRS yearly average {tax_year}") if v else (None, None)


def to_usd(amount, currency, tax_year, rate=None):
    if str(currency).upper() in ("USD", ""):
        return cents(amount), "USD"
    r, src = rate_for(currency, tax_year, rate)
    if r is None:
        return None, None
    return cents(Decimal(str(amount)) / r), src


def lots(rows):
    """rows: [{description, date_acquired, cost (foreign currency, including fees), rate_acquired (units per dollar on that
    date), date_sold, proceeds (foreign currency, after fees), rate_sold, currency}]. Each side is converted at its own date's
    rate, so the dollar gain includes the currency's move. Gives Schedule D sales rows."""
    out, gaps = [], []
    for i, x in enumerate(rows):
        miss = [k for k in ("date_acquired", "cost", "rate_acquired", "date_sold", "proceeds", "rate_sold") if x.get(k) in (None, "")]
        if miss:
            gaps.append({"gap_id": f"lot_{i}", "question": f"For {x.get('description') or 'lot ' + str(i + 1)}: give {', '.join(miss)} "
                         "(the exchange rate on each date, in units of the currency per dollar)."})
            continue
        basis = cents(Decimal(str(x["cost"])) / Decimal(str(x["rate_acquired"])))
        proceeds = cents(Decimal(str(x["proceeds"])) / Decimal(str(x["rate_sold"])))
        out.append({"description": x.get("description"), "date_acquired": x["date_acquired"], "date_sold": x["date_sold"],
                    "proceeds": float(proceeds), "basis": float(basis), "basis_reported": False, "reported_on": "none",
                    "gain_in_dollars": float(proceeds - basis),
                    "gain_in_currency": float(cents(Decimal(str(x["proceeds"])) - Decimal(str(x["cost"]))))})
    return out, gaps


def _tax_rate_ok(item, res, label):
    """Foreign tax converts at the rate on the day it was paid or withheld; the yearly average only when the person accounts
    for foreign taxes on the accrual basis (Instructions for Form 1116, Foreign Currency Conversion)."""
    basis = item.get("foreign_tax_basis") or item.get("basis")
    if str(str(item.get("currency", "")).upper()) in ("USD", "") or basis == "accrual" or item.get("rate_on_payment_dates"):
        return True
    res["open_items"].append({"gap_id": f"foreign_tax_rate_{label}", "question": (
        f"{label}: foreign tax converts at the exchange rate on each day it was paid or withheld (for tax taken from pay, each payday), "
        "not the yearly average, unless you account for foreign taxes on the accrual basis (an election on Form 1116 that applies to "
        "later years too). Give the dollar amount figured payday by payday, or say you use the accrual basis.")})
    return False


def run(facts, tax_year):
    """facts: fiscal_pay (see calendar_year; currency, rate, foreign_tax_fields: the fields that are foreign tax withheld,
    foreign_tax_basis: cash|accrual), amounts: [{label, amount, currency, rate, kind ('foreign_tax' for tax paid abroad),
    foreign_tax_basis, rate_on_payment_dates (bool: the rate given already reflects each payment date)}], lots: [...]."""
    r = load_rules(tax_year)
    res = {"skill": "foreign-currency", "tax_year": tax_year, "rules_status": r["status"], "open_items": [], "out_of_scope": [], "notes": []}
    fp = facts.get("fiscal_pay")
    if fp:
        cal, gaps = calendar_year(fp)
        res["open_items"] += [{"gap_id": "fiscal_pay", "question": g} for g in gaps]
        cur = fp.get("currency", "USD")
        tax_fields = set(fp.get("foreign_tax_fields") or [])
        for f, v in cal.items():
            if f in tax_fields and not _tax_rate_ok(fp, res, f):
                v["usd"], v["rate_source"] = None, None
                continue
            usd, src = to_usd(v["calendar_year"], cur, tax_year, fp.get("rate"))
            v["usd"] = float(usd) if usd is not None else None
            v["rate_source"] = src
            if usd is None:
                res["open_items"].append({"gap_id": f"rate_{cur}", "question": f"Which exchange rate should convert {cur}? "
                                          "The IRS yearly average isn't available for it; give one posted rate and use it consistently."})
        res["calendar_year_pay"] = cal
    conv = []
    for a in facts.get("amounts") or []:
        if a.get("kind") == "foreign_tax" and not _tax_rate_ok(a, res, a.get("label") or "foreign tax"):
            continue
        usd, src = to_usd(a.get("amount"), a.get("currency", "USD"), tax_year, a.get("rate"))
        if usd is None:
            res["open_items"].append({"gap_id": f"rate_{a.get('currency')}", "question": f"Which exchange rate should convert {a.get('label') or a.get('currency')}?"})
            continue
        conv.append({**a, "usd": float(usd), "usd_whole": dollars(usd), "rate_source": src})
    res["amounts"] = conv
    if facts.get("lots"):
        rows, gaps = lots(facts["lots"])
        res["sales"], res["open_items"] = rows, res["open_items"] + gaps
        res["notes"].append("A gain or loss on the foreign currency itself (for example, cash held in pounds and then spent) is a separate "
                            "section 988 item that these rows don't include.")
    if r["status"] != "final":
        res["notes"].append(f"There are no IRS yearly averages for {tax_year} yet; amounts convert only with a rate you give.")
    return res
