"""Form 8862 (Rev. Dec 2025): information to claim EIC, CTC/ACTC/ODC or AOTC after an earlier
disallowance. Decides, per credit, whether the form is needed, whether a ban applies, and fills the
yes/no lines. It never computes a credit; the credit skills do, using the status returned here."""
import calendar, json, os
_HERE = os.path.dirname(os.path.abspath(__file__))

def load_rules(tax_year):
    p = os.path.join(_HERE, "..", "rules", str(tax_year), "constants.json")
    if not os.path.exists(p):
        raise ValueError(f"No rules for tax year {tax_year}")
    with open(p) as fh:
        return json.load(fh)

QUESTIONS_14_17 = {
    "14": "Did {name} live with you for more than half of {year}?",
    "15": "Did {name} meet the requirements to be your qualifying child for the child tax credit (including being under 17 at the end of {year})?",
    "16": "Is {name} your dependent?",
    "17": "Is {name} a U.S. citizen, national or resident?"}

def credit_status(rec, tax_year, c, claiming_eic_without_child=False):
    """rec: {credit, year, reason: math_error|other, allowed_since_after_8862, only_child_not_qualifying, ban: reckless|fraud,
    ban_determination_year, appealing_ban}. Returns not_needed | file_8862 | banned | ban_appeal."""
    if rec.get("ban"):
        n = c["ban_years"][rec["ban"]]
        y = rec.get("ban_determination_year", rec.get("year"))
        if 0 < tax_year - y <= n:
            return "ban_appeal" if rec.get("appealing_ban") else "banned"
    if rec.get("reason") == "math_error" or rec.get("allowed_since_after_8862"):
        return "not_needed"
    if rec["credit"] == "eic" and claiming_eic_without_child and rec.get("only_child_not_qualifying"):
        return "not_needed"
    return "file_8862"

def run(facts, tax_year):
    """facts: filing_status, prior_disallowance [records], answers:
    eic_only_income_misreported (line 3), taxpayer_qualifying_child_of_another / spouse_... (line 4),
    eic_children [{name, days_lived_in_us, born_or_died: 'MM-DD' or None}] (lines 5-8),
    days_main_home_in_us_taxpayer / _spouse (line 9), taxpayer_age / spouse_age (line 10),
    taxpayer_claimable_as_dependent / spouse_... (line 11),
    ctc_children / other_dependents [{name, lived_with_over_half_year, qualifying_child_tests_met, is_dependent, us_citizen_national_resident}] (12-17),
    aotc_students [{name, eligible_student, aotc_claimed_4_prior_years}] (18-19)."""
    c = load_rules(tax_year)
    mfj = facts["filing_status"] == "mfj"
    a = facts
    days_req = c["days_required"]["leap" if calendar.isleap(tax_year) else "normal"]
    claiming_eic_kids = bool(a.get("eic_children"))
    status, gaps, oos = {}, [], []
    for rec in facts.get("prior_disallowance") or []:
        s = credit_status(rec, tax_year, c, claiming_eic_without_child=not claiming_eic_kids)
        prev = status.get(rec["credit"])
        rank = ["not_needed", "file_8862", "ban_appeal", "banned"]
        status[rec["credit"]] = s if prev is None or rank.index(s) > rank.index(prev) else prev
    for cr, s in status.items():
        if s == "ban_appeal":
            oos.append({"item": f"form_8862_ban_appeal_{cr}", "why": "Contesting a ban period: the return must be mailed with Form 8862 and follow the IRS notice. An e-filed return claiming a credit during a ban is rejected."})
    L = {"1": tax_year, "2": sorted(k for k, s in status.items() if s == "file_8862")}
    allowed = {k: s in ("not_needed", "file_8862") for k, s in status.items()}
    blocked_eic, blocked_ctc, blocked_students, why = [], [], [], {}
    def need(gid, q, val):
        if val is None:
            gaps.append({"gap_id": gid, "question": q})
        return val
    if status.get("eic") == "file_8862":
        L["3"] = bool(a.get("eic_only_income_misreported"))
        if not L["3"]:
            L["4"] = bool(need("8862_line_4", f"Could you (or your spouse, if filing jointly) be claimed as a qualifying child of another taxpayer for {tax_year}?",
                               a.get("taxpayer_qualifying_child_of_another")) or (mfj and a.get("spouse_qualifying_child_of_another")))
            if L["4"]:
                allowed["eic"] = False; why["eic"] = "Line 4: you (or your spouse) could be someone's qualifying child."
            elif claiming_eic_kids:
                L["6"] = True; L["5"] = [k.get("name") for k in a["eic_children"]]
                L["7"], L["8"] = {}, {}
                for k in a["eic_children"]:
                    d = need(f"8862_line_7_{k.get('name')}", f"How many days did {k.get('name')} live with you in the United States in {tax_year}?", k.get("days_lived_in_us"))
                    L["7"][k.get("name")] = d
                    if k.get("born_or_died"):
                        L["8"][k.get("name")] = k["born_or_died"]
                    elif d is not None and d < days_req:
                        blocked_eic.append(k.get("name"))
            else:
                L["6"] = False
                L["9a"] = need("8862_line_9a", f"How many days in {tax_year} was your main home in the United States?", a.get("days_main_home_in_us_taxpayer"))
                if mfj:
                    L["9b"] = need("8862_line_9b", f"How many days in {tax_year} was your spouse's main home in the United States?", a.get("days_main_home_in_us_spouse"))
                L["10a"] = a.get("taxpayer_age"); L["10b"] = a.get("spouse_age") if mfj else None
                L["11a"] = bool(a.get("taxpayer_claimable_as_dependent")); L["11b"] = bool(mfj and a.get("spouse_claimable_as_dependent"))
                ages = [x for x in (L["10a"], L["10b"]) if x is not None]
                lo, hi = c["eic_childless_age"]["min"], c["eic_childless_age"]["under"]
                if any(x is not None and x < days_req for x in (L.get("9a"), L.get("9b"))):
                    allowed["eic"] = False; why["eic"] = "Line 9: main home in the U.S. fewer than 183 days."
                elif ages and not any(lo <= x < hi for x in ages):
                    allowed["eic"] = False; why["eic"] = "Line 10: neither you nor your spouse was at least 25 but under 65."
                elif L["11a"] or L["11b"]:
                    allowed["eic"] = False; why["eic"] = "Line 11: you (or your spouse) can be claimed as someone's dependent."
    if status.get("ctc") == "file_8862":
        kids, others = a.get("ctc_children") or [], a.get("other_dependents") or []
        L["12"] = [k.get("name") for k in kids]; L["13"] = [k.get("name") for k in others]
        L["14-17"] = {}
        for k in kids + others:
            is_child = k in kids
            ans = {"14": k.get("lived_with_over_half_year") if is_child else None, "15": k.get("qualifying_child_tests_met") if is_child else None,
                   "16": k.get("is_dependent"), "17": k.get("us_citizen_national_resident")}
            for ln, v in ans.items():
                if v is None and (is_child or ln in ("16", "17")):
                    gaps.append({"gap_id": f"8862_line_{ln}_{k.get('name')}", "question": QUESTIONS_14_17[ln].format(name=k.get("name"), year=tax_year)})
            L["14-17"][k.get("name")] = ans
            if any(v is False for v in ans.values()):
                blocked_ctc.append(k.get("name"))
    if status.get("aotc") == "file_8862":
        st = a.get("aotc_students") or []
        L["18"] = [s.get("name") for s in st]; L["19"] = {}
        for s in st:
            L["19"][s.get("name")] = {"19a": s.get("eligible_student"), "19b": s.get("aotc_claimed_4_prior_years")}
            if s.get("eligible_student") is False or s.get("aotc_claimed_4_prior_years"):
                blocked_students.append(s.get("name"))
    for cr, s in status.items():
        if s == "banned":
            why[cr] = f"Ban period applies for {tax_year}: the credit can't be claimed."
    return {"skill": "form-8862", "tax_year": tax_year, "rules_status": c["status"], "required": bool(L["2"]),
            "status": status, "allowed": allowed, "not_allowed_because": why, "lines": L,
            "blocked_eic_children": blocked_eic, "blocked_ctc_dependents": blocked_ctc, "blocked_students": blocked_students,
            "gives_lines": {"attach_form_8862": bool(L["2"])},
            "out_of_scope": oos, "open_items": gaps, "ready": not oos and not gaps}
