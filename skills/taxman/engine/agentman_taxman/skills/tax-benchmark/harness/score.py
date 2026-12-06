"""Line-by-line scoring against an expected answer.
exact | off_by_rounding (<= $1 and the expected value has cents) | wrong | missing | extra"""
from decimal import Decimal

def score(expected, got, in_scope):
    rows = []
    for line in in_scope:
        e, g = expected.get(line), got.get(line)
        if e is None and g in (None, 0):
            continue
        if g is None:
            rows.append((line, e, g, "missing")); continue
        if e is None:
            rows.append((line, e, g, "extra")); continue
        d = abs(Decimal(str(e)) - Decimal(str(g)))
        if d == 0: verdict = "exact"
        elif d <= 1 and Decimal(str(e)) % 1 != 0: verdict = "off_by_rounding"
        else: verdict = "wrong"
        rows.append((line, e, g, verdict))
    passed = all(r[3] in ("exact", "off_by_rounding") for r in rows)
    return rows, passed
