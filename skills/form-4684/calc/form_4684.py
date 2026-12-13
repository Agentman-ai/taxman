"""Form 4684 (2025; 2026 draft) Section A: casualties and thefts of personal-use property.

Facts:
  casualties: [{description, kind: "federal_disaster" | "state_disaster" (2026 on) | "qualified_disaster" | "other",
                properties: [{description, basis (line 2), reimbursement (line 3),
                              fmv_before (line 5), fmv_after (line 6), theft (bool)}]}]
  agi (Form 1040 line 11b)
One Form 4684 per casualty event; line 11 ($100, or $500 for a qualified disaster) applies per event.
Losses that are not from a federally declared disaster count only up to personal casualty gains
(i4684 Worksheet 1-1 is applied as that cap). A net gain (line 13 more than line 14) goes to
Schedule D and is referred out. Business and income-producing property (Section B) is not built.
"""
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rules(tax_year):
    return json.load(open(os.path.join(HERE, "rules", str(tax_year), "constants.json")))

def dollars(x):
    return int(round(float(x or 0)))

def required(facts):
    return bool(facts.get("casualties"))

KINDS = ("federal_disaster", "state_disaster", "qualified_disaster", "other")

def run(facts, tax_year=2025):
    c = rules(tax_year)
    oos, gaps, forms = [], [], []
    for ev in facts.get("casualties") or []:
        kind = ev.get("kind")
        if kind == "state_disaster" and not c.get("state_declared_disasters"):
            kind = "other"   # before 2026 a state-declared disaster is not a federally declared disaster
        if kind not in KINDS:
            gaps.append({"item": f"{ev.get('description')}.kind", "question": f"Was {ev.get('description')} in a federally declared{' or state-declared' if c.get('state_declared_disasters') else ''} disaster area, and was it a qualified disaster (declared by September 2, 2025)?"})
            continue
        L = {"cols": []}
        for p in ev.get("properties") or []:
            col = {"description": p.get("description")}
            col["2"] = dollars(p.get("basis")); col["3"] = dollars(p.get("reimbursement"))
            col["4"] = max(0, col["3"] - col["2"])
            if p.get("theft"):
                col["5"] = col["6"] = None; col["7"] = col["2"]   # theft: FMV after is zero; loss is basis
                col["8"] = col["2"]
            else:
                if p.get("fmv_before") is None or p.get("fmv_after") is None:
                    gaps.append({"item": f"{p.get('description')}.fmv", "question": f"What was {p.get('description')} worth just before and just after the casualty?"})
                col["5"] = dollars(p.get("fmv_before")); col["6"] = dollars(p.get("fmv_after"))
                col["7"] = max(0, col["5"] - col["6"]); col["8"] = min(col["2"], col["7"])
            col["9"] = max(0, col["8"] - col["3"]) if col["4"] == 0 else 0
            L["cols"].append(col)
        L["10"] = sum(x["9"] for x in L["cols"])
        L["11"] = min(L["10"], c["per_casualty_reduction_qualified_disaster"] if kind == "qualified_disaster" else c["per_casualty_reduction"])
        L["12"] = max(0, L["10"] - L["11"])
        forms.append({"description": ev.get("description"), "kind": kind, "lines": L})
    gains = sum(x["4"] for f in forms for x in f["lines"]["cols"])
    fed = sum(f["lines"]["12"] for f in forms if f["kind"] != "other")
    other = sum(f["lines"]["12"] for f in forms if f["kind"] == "other")
    q = sum(f["lines"]["12"] for f in forms if f["kind"] == "qualified_disaster")
    S = {"13": gains, "14": fed + min(other, gains)}
    if S["13"] > S["14"]:
        S["15"] = S["13"] - S["14"]
        oos.append({"item": "net_casualty_gain", "why": "A net personal casualty gain goes to Schedule D; not built."})
        S["16"] = S["17"] = S["18"] = 0; qd = 0
    else:
        S["15"] = min(S["14"] - S["13"], q) if q else 0
        qd = S["15"]
        S["16"] = S["14"] - (S["13"] + S["15"])
        if facts.get("agi") is None and S["16"]:
            gaps.append({"item": "agi", "question": "Form 4684 line 17 needs your adjusted gross income (Form 1040 line 11b)."})
        S["17"] = dollars(float(facts.get("agi") or 0) * c["agi_share"])
        S["18"] = max(0, S["16"] - S["17"])
    return {"skill": "form-4684", "tax_year": tax_year, "rules_status": c.get("status", "final"),
            "required": required(facts), "forms": forms, "lines": S,
            "gives_lines": {"schedule_a.line_15": S["18"], "schedule_a.line_16_net_qualified_disaster_loss": qd,
                            "form_1040.standard_deduction_increase": qd},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
