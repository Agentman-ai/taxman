"""Review a prepared return before the person files it.

Two parts, both read-only:
  form_gaps(facts, result)  boxes the forms need that the facts don't answer. They don't change the tax,
                            but a form filed with them blank can be sent back. Each gap carries the question to ask.
  review(facts, result, ...) everything the person should see before signing: the gaps, figures that don't
                            trace back to their documents, what the PDFs actually print, what Taxman left out,
                            and the filing checklist.

Every item has a kind:
  fix      something is wrong or missing that changes the return; don't file until it's resolved
  ask      a question for the person; the answer fills a box (or, for the estimated-tax penalty, may change a figure)
  write_in left blank on purpose (SSNs, address): the person writes it on the printed form
  note     information the person should read; nothing to answer
"""
import datetime, json, os

DUE = datetime.date(2026, 4, 15)          # 2025 returns (no extension)
EXTENDED = datetime.date(2026, 10, 15)    # with Form 4868
REFUND_CLAIM_BY = datetime.date(2029, 4, 15)


def _n(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _item(kind, area, message, question=None, fact=None):
    d = {"kind": kind, "area": area, "message": message}
    if question:
        d["question"] = question
    if fact:
        d["fact"] = fact
    return d


def form_gaps(facts, result):
    """Boxes on the printed forms that the facts leave empty. Nothing here changes a figure."""
    facts = facts.get("facts", facts)
    out = []
    nm = facts.get("names") or {}
    if not (nm.get("taxpayer_first") and nm.get("taxpayer_last")):
        out.append(_item("ask", "Form 1040", "Your name isn't on the return.",
                         "What is your full name as it appears on your Social Security card?", "names.taxpayer_first, names.taxpayer_last"))
    if facts.get("filing_status") == "mfj" and not nm.get("spouse_first"):
        out.append(_item("ask", "Form 1040", "Your spouse's name isn't on the joint return.",
                         "What is your spouse's full name?", "names.spouse_first, names.spouse_last"))
    if facts.get("main_home_in_us") is None:
        out.append(_item("ask", "Form 1040", "The new 2025 box \"main home was in the U.S. for more than half of 2025\" is unanswered.",
                         "Was your main home" + (" (and your spouse's)" if facts.get("filing_status") == "mfj" else "") +
                         " in the United States for more than half of 2025?", "main_home_in_us"))
    if facts.get("filing_status") == "mfs" and facts.get("spouse_name_mfs") is None and not nm.get("spouse_first"):
        out.append(_item("ask", "Form 1040", "Married filing separately needs your spouse's full name next to the filing status.",
                         "What is your spouse's full name?", "names.spouse_first, names.spouse_last"))
    for i, c in enumerate((result.get("forms") or {}).get("schedule_c") or []):
        b = next((x for x in facts.get("businesses") or [] if x.get("name") == c.get("name")), {})
        tag = f"Schedule C ({c.get('name') or f'business {i + 1}'})"
        key = f"businesses[{i}]"
        if not b.get("principal_business"):
            out.append(_item("ask", tag, "Line A, the principal business or profession, is blank.",
                             "In a few words, what does the business do or sell?", key + ".principal_business"))
        if not b.get("accounting_method"):
            out.append(_item("ask", tag, "Line F, the accounting method, is unanswered.",
                             "Do you record income when you're paid and expenses when you pay them (cash), or when you bill and are billed (accrual)? Most small businesses use cash.",
                             key + ".accounting_method"))
        if b.get("materially_participates") is None:
            out.append(_item("ask", tag, "Line G, material participation, is unanswered.",
                             "Did you work in the business regularly and substantially during 2025 (for example, more than 500 hours)?",
                             key + ".materially_participates"))
        if b.get("made_1099_payments") is None:
            out.append(_item("ask", tag, "Line I is unanswered.",
                             "Did the business pay any person or unincorporated business $600 or more in 2025 for services, rent or similar (payments that need a Form 1099)?",
                             key + ".made_1099_payments"))
        elif b.get("made_1099_payments") and b.get("filed_required_1099s") is None:
            out.append(_item("ask", tag, "Line J is unanswered.",
                             "Did you file, or will you file, the required Forms 1099?", key + ".filed_required_1099s"))
        other = _n((c.get("lines") or {}).get("27b"))
        rows = b.get("other_expenses_detail") or []
        if other and not rows:
            out.append(_item("ask", tag, f"Part V must list the ${other:,.0f} of other expenses by type; it is blank.",
                             f"What were the ${other:,.0f} of other expenses? List each type and amount (for example: software 1,200; subscriptions 300).",
                             key + ".other_expenses_detail"))
        elif rows and abs(sum(_n(r.get("amount")) for r in rows) - other) >= 1:
            out.append(_item("fix", tag, f"The other-expense rows add up to ${sum(_n(r.get('amount')) for r in rows):,.0f}, but line 27b is ${other:,.0f}.",
                             "Which is right: the list of other expenses, or the total?", key + ".other_expenses_detail"))
        if len(rows) > 9:
            out.append(_item("note", tag, f"Part V holds 9 rows; you have {len(rows)}. Attach a statement listing the rest."))
    return out


def _sum(rows, key):
    return sum(_n(r.get(key)) for r in rows or [] if isinstance(r, dict))


def trace(facts, result):
    """Figures on Form 1040 that should equal a total from the person's documents. A difference means a document
    was keyed into the wrong place or left out; each check runs only when the facts give that document."""
    facts = facts.get("facts", facts)
    L = result.get("lines") or {}
    rows = []

    def chk(line, label, want, why_skip=None):
        if why_skip:
            return
        got = sum(_n(L.get(x)) for x in line.split("+"))
        rows.append({"line": line, "label": label, "documents": round(want, 2), "return": round(got, 2), "ok": abs(got - want) < 1})

    if "wages_w2" in facts:
        chk("1a", "W-2 box 1 wages", _n(facts["wages_w2"]))
    if "withholding_w2" in facts:
        chk("25a", "W-2 box 2 federal tax withheld", _n(facts["withholding_w2"]))
    r1099 = facts.get("forms_1099r") or []
    if r1099:
        chk("25b", "1099-R box 4 federal tax withheld", _sum(r1099, "box4_withheld"),
            why_skip=any(k in facts for k in ("withholding_1099", "unemployment")) or _sum(facts.get("interest"), "box4_withheld") or _sum(facts.get("dividends"), "box4_withheld"))
        # a fully taxable distribution goes on 4b or 5b only, with 4a or 5a left blank (Form 1040 instructions)
        got = sum(_n(L.get(a)) or _n(L.get(b)) for a, b in (("4a", "4b"), ("5a", "5b")))
        want = _sum(r1099, "box1_gross")
        rows.append({"line": "4a/4b + 5a/5b", "label": "1099-R box 1 gross distributions", "documents": round(want, 2),
                     "return": round(got, 2), "ok": abs(got - want) < 1})
    if facts.get("interest"):
        chk("2b", "1099-INT box 1 interest", _sum(facts["interest"], "box1_interest"),
            why_skip=any(k in facts for k in ("form_8814_children", "kiddie_tax", "schedule_1_other_lines")) or any(
                set(r) - {"payer", "box1_interest"} for r in facts["interest"]))
    if facts.get("dividends"):
        chk("3b", "1099-DIV box 1a ordinary dividends", _sum(facts["dividends"], "box1a_ordinary"),
            why_skip="form_8814_children" in facts)
    ssb = facts.get("social_security_benefits")
    if ssb and all(isinstance(x, (int, float)) for x in ssb):
        chk("6a", "SSA-1099 box 5 benefits", sum(ssb))
    est = facts.get("estimated_tax_payments")
    if est is not None:   # an extension payment goes on Schedule 3, not here
        chk("26", "2025 estimated tax payments", _sum(est, "amount") + _n((facts.get("prior_year") or {}).get("overpayment_applied")))
    for i, c in enumerate((result.get("forms") or {}).get("schedule_c") or []):
        b = next((x for x in facts.get("businesses") or [] if x.get("name") == c.get("name")), {})
        if "gross_receipts" in b:
            got = _n((c.get("lines") or {}).get("1"))
            rows.append({"line": "Schedule C line 1", "label": f"{c.get('name') or 'business'} gross receipts", "documents": _n(b["gross_receipts"]),
                         "return": got, "ok": abs(got - _n(b["gross_receipts"])) < 1})
    return rows


def readback(result, out_dir, stem="return"):
    """What the filled Form 1040 PDF actually prints, against the computed lines."""
    path = os.path.join(out_dir, f"{stem}-form_1040.pdf")
    if not os.path.exists(path):
        return None
    import sys
    from .cli import FILLER
    if FILLER not in sys.path:
        sys.path.insert(0, FILLER)
    import fill_pdf
    from pypdf import PdfReader
    v = {k.split(".")[-1]: x.get("/V") for k, x in (PdfReader(path).get_fields() or {}).items()}
    mp = fill_pdf.load_map("form_1040", 2025)["lines"]
    bad, n = [], 0
    for ln, want in (result.get("lines") or {}).items():
        fld = mp.get(ln)
        if not fld or not isinstance(want, (int, float)):
            continue
        n += 1
        if str(v.get(fld) or "") != fill_pdf.money(want):
            bad.append({"line": ln, "computed": want, "printed": v.get(fld)})
    return {"lines_checked": n, "mismatches": bad}


def review(facts, result, out_dir=None, today=None, skipped=None):
    facts_in = facts.get("facts", facts)
    from .cli import from_w2s
    facts = from_w2s(facts_in)
    today = today or datetime.date.today()
    L = result.get("lines") or {}
    items = []

    from .cli import check
    for w in check(facts_in):
        items.append(_item("fix", "facts", w))
    for r in result.get("refer_out") or result.get("out_of_scope") or []:
        items.append(_item("fix", "scope", "Taxman doesn't handle this part; a tax professional should: " + (r if isinstance(r, str) else json.dumps(r))))
    for s in skipped or []:
        items.append(_item("fix", "forms", f"{s.get('form')}: {s.get('why')}. The figures are in result.json, but the form isn't in the packet."))
    t = trace(facts, result)
    for r in t:
        if not r["ok"]:
            items.append(_item("fix", f"Form 1040 line {r['line']}",
                               f"{r['label']} total ${r['documents']:,.2f} from your documents, but the return shows ${r['return']:,.2f}. A document may be missing or entered in the wrong place."))
    rb = readback(result, out_dir) if out_dir else None
    if rb and rb["mismatches"]:
        items.append(_item("fix", "packet", f"The printed Form 1040 differs from the computed return on {len(rb['mismatches'])} line(s): "
                           + ", ".join(m["line"] for m in rb["mismatches"]) + ". Don't file this packet; report it on GitHub."))
    items += form_gaps(facts, result)

    owed = _n(L.get("37"))
    penalty = _n(L.get("38"))
    f2210 = result.get("form_2210") or {}
    if penalty:
        req = _n((f2210.get("lines") or {}).get("9"))
        paid = _n(L.get("33"))
        items.append(_item("note", "Form 2210",
                           f"The ${penalty:,.0f} estimated-tax penalty (line 38) is already in the amount owed. Payments during 2025 (${paid:,.0f}) were less than "
                           + (f"the ${req:,.0f} required: " if req else "the required amount: ")
                           + "the smaller of 90% of your 2025 tax or your 2024 tax (110% of it if 2024 AGI was over $150,000), so the prior-year exception doesn't apply."
                           + ("" if f2210.get("file_form_2210") else " Form 2210 isn't attached: the IRS doesn't need it for this return.")))
    if owed >= 1000 and not penalty and "prior_year" not in facts:
        items.append(_item("ask", "Form 2210", f"You owe ${owed:,.0f}. When $1,000 or more is owed after withholding, an underpayment penalty can apply unless an exception does (for example, paying at least your 2024 tax through withholding and estimated payments).",
                           "What was your total tax on your 2024 return (Form 1040, line 24) and your 2024 AGI (line 11)? Taxman uses them to check whether the penalty applies.",
                           "prior_year.tax, prior_year.agi"))
    ss = facts.get("ssns") or {}
    if not ss.get("taxpayer") or (facts.get("filing_status") == "mfj" and not ss.get("spouse")):
        items.append(_item("write_in", "Form 1040", "Social Security numbers are blank by design. Write them in on page 1 (and on every schedule's header) before you mail the return."))
    flags = result.get("dependents") or []
    for i, d in enumerate(facts.get("dependents") or []):
        listed = (flags[i] if i < len(flags) else {}).get("dependent", True)
        if listed and not d.get("ssn"):
            items.append(_item("write_in", "Form 1040", f"Write in {d.get('first_name') or d.get('name') or 'each dependent'}'s SSN in the Dependents section."))
    ad = facts.get("address") or {}
    if not (ad.get("street") and ad.get("city")):
        items.append(_item("write_in", "Form 1040", "Your home address is blank. Write it in on page 1."))

    refund = _n(L.get("35a")) or _n(L.get("34"))
    if today > DUE:
        if owed:
            items.append(_item("note", "deadline",
                               f"2025 returns were due April 15, 2026 (October 15, 2026 with an extension). Filed now with ${owed:,.0f} owed, the IRS adds interest and may add late-filing and late-payment penalties; Taxman doesn't figure those. Pay as soon as you can at irs.gov/payments."))
        else:
            items.append(_item("note", "deadline",
                               f"2025 returns were due April 15, 2026. There's no late-filing penalty when you're owed a refund, but you must file by April 15, 2029 to get it."))
    else:
        items.append(_item("note", "deadline", "Due April 15, 2026 (October 15, 2026 with Form 4868)."))

    attach = []
    if _n(L.get("25a")):
        attach.append("Copy B of each W-2")
    if _n(L.get("25b")):
        attach.append("each Form 1099 that shows federal tax withheld")
    checklist = ["Compare every figure on the summary with your documents.",
                 "Write in the SSNs and anything else listed under write_in.",
                 "Sign and date page 2" + (" (both spouses)" if facts.get("filing_status") == "mfj" else "") + ", and add your occupation.",
                 ("Attach " + " and ".join(attach) + " to the front of Form 1040.") if attach else "Nothing needs attaching for withholding.",
                 "Mail to the address for your state in the Form 1040 instructions (\"Where do you file?\"); it differs when you include a payment."
                 + (f" Pay the ${owed:,.0f} at irs.gov/payments or with a check to \"United States Treasury\"." if owed else ""),
                 "Keep a copy of the return and your documents."]
    blocking = [i for i in items if i["kind"] in ("fix", "ask")]
    return {"ready_to_file": not blocking,
            "summary": {"adjusted_gross_income": L.get("11a"), "taxable_income": L.get("15"), "total_tax": L.get("24"),
                        "total_payments": L.get("33"), "refund": refund or 0, "amount_owed": owed},
            "counts": {k: sum(1 for i in items if i["kind"] == k) for k in ("fix", "ask", "write_in", "note")},
            "items": items,
            "traced": t,
            "packet_readback": rb,
            "checklist": checklist}
