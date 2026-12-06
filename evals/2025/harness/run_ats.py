import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline, score
HERE = os.path.dirname(os.path.abspath(__file__))
out = []
for p in sorted(q for q in glob.glob(os.path.join(HERE, "..", "fixtures", "ats-2025", "*.json")) if not q.endswith(".expected.json")):
    fx = json.load(open(p))
    r = pipeline.run(fx)
    disp = {k: v for k, v in fx.get("disputed", {}).items() if not k.startswith("_")}
    expected = {**fx["expected_form_1040"], **{k: v["ours"] for k, v in disp.items()}}
    rows, ok = score.score(expected, r["lines"], fx["in_scope_lines"])
    print(f"\n{fx['id']}  {'PASS' if ok else 'FAIL'}   handed over from unbuilt skills: {', '.join(fx['handed_over']) or 'none'}")
    for line, e, g, v in rows:
        note = f"   (IRS test return shows {disp[line]['irs']}; disputed, see fixture)" if line in disp else ""
        print(f"  {line:>4}  expected {str(e):>10}  got {str(g):>10}  {v}{note}")
    print("  skills run:", " > ".join(r["skills_run"]))
    print("  refer out / open:", [x.get("item") or x.get("gap_id") for x in r["refer_out"]] or "none")
    out.append({"id": fx["id"], "passed": ok, "rows": [dict(zip(("line", "expected", "got", "verdict"), x)) for x in rows], "refer_out": r["refer_out"]})
json.dump(out, open(os.path.join(HERE, "..", "results", "ats-2025.json"), "w"), indent=1, default=str)
