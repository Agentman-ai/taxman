"""Draft a field map for one IRS fillable PDF, to start a maps.json entry.

    python map_form.py forms/2026/f8863--2026.pdf form_8863 > draft.json

Rules (the ones used for the 2025 maps):
- A text field takes the line number printed to its left on the same row, within 45 points; a box label within
  20 points wins over a line number further left (so "go to line 15" text does not label the field next to it).
- The first two text fields at the top of page 1 are the header: name, then SSN or identifying number.
- A line number claimed by more than one field goes under "ambiguous", not "lines": tables, columns and repeated
  boxes need mapping by hand (rows and columns from the field rectangles; see form_7203, schedule_eic, form_8283).
- A field with a printed "(" at its left edge goes under "paren_fields": the filler strips the parentheses it would add.
The draft is marked auto_mapped. Check it with overlay.py and by filling test returns before using it.
"""
import json, os, sys
import pdfplumber
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from lineorder import key


def parens(path, fl):
    out = []
    with pdfplumber.open(path) as pdf:
        for f in fl:
            if f["type"] != "/Tx":
                continue
            pg = pdf.pages[f["page"]]; H = pg.height
            x0, y0, x1, y1 = f["rect"]; top, bot = H - y1, H - y0
            if any(ch["text"] == "(" and x0 - 6 <= ch["x0"] <= x0 + 4 and ch["top"] < bot + 1 and ch["bottom"] > top - 1 for ch in pg.chars):
                out.append(f["name"])
    return out


def draft(path):
    fl = geo.label(path)
    tx = [f for f in fl if f["type"] == "/Tx"]
    top = sorted([f for f in tx if f["page"] == 0], key=lambda f: (-round(f["rect"][3]), f["rect"][0]))[:2]
    header = {"name": top[0]["name"], "ssn": top[1]["name"]} if len(top) == 2 else {}
    by_ln = {}
    for f in tx:
        if f["ln"] and f["name"] not in header.values():
            by_ln.setdefault(f["ln"], []).append(f["name"])
    lines = {ln: v[0] for ln, v in sorted(by_ln.items(), key=lambda kv: key(kv[0])) if len(v) == 1}
    ambiguous = {ln: v for ln, v in sorted(by_ln.items(), key=lambda kv: key(kv[0])) if len(v) > 1}
    pf = [n for n in parens(path, tx) if n in lines.values()]
    out = {"pdf": os.path.basename(path), "header": header, "lines": lines, "auto_mapped": True}
    if pf: out["paren_fields"] = pf
    if ambiguous: out["ambiguous"] = ambiguous
    checks = [{"page": f["page"], "name": f["name"], "on": f["on"], "x": round(f["rect"][0]), "y": round(f["rect"][1]), "near": f["ctx"][-40:]}
              for f in fl if f["type"] == "/Btn"]
    if checks: out["checkboxes_found"] = checks   # map the ones a return needs by hand into "checkboxes"
    return out


if __name__ == "__main__":
    d = draft(sys.argv[1])
    print(json.dumps({sys.argv[2] if len(sys.argv) > 2 else d["pdf"]: d}, indent=1))
