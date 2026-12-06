"""Frozen output ("golden files") for every test household.

For each fixture in fixtures/ats-2025 and fixtures/households-2025, run the pipeline and
compare everything it returns with <fixture>.expected.json next to the fixture.

  python snapshot.py            compare; prints each changed line, exits 1 on any change
  python snapshot.py --update   rewrite the .expected.json files (only after checking the change)
  python snapshot.py --pdf DIR  also fill the IRS PDFs for every household into DIR

fixtures/expected-2025-sha256.txt lists the first 16 hex digits of the SHA-256 of every frozen file. A checkout that
lacks the .expected.json files rebuilds them on the first run and checks each against that
list, so the rebuilt files are byte-for-byte the ones frozen on 2026-12-06.
"""
import glob, json, os, sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FIX = os.path.join(HERE, "..", "fixtures")


def fixtures():
    out = []
    for d in ("ats-2025", "households-2025"):
        for p in sorted(glob.glob(os.path.join(FIX, d, "*.json"))):
            if not p.endswith(".expected.json"):
                out.append(p)
    return out


def norm(v):
    """Make the result JSON-stable: Decimals and floats to fixed strings, keys as strings."""
    if isinstance(v, dict):
        return {str(k): norm(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    if isinstance(v, Decimal):
        return format(v.normalize(), "f") if v == v.to_integral() else str(v)
    if isinstance(v, float):
        r = round(v, 6)
        return int(r) if r == int(r) else r
    if isinstance(v, set):
        return sorted(norm(x) for x in v)
    return v


HASHES = os.path.join(FIX, "expected-2025-sha256.txt")


def frozen_hashes():
    if not os.path.exists(HASHES):
        return {}
    return dict(reversed(l.split(None, 1)) for l in open(HASHES).read().split("\n") if l.strip())


def write_hashes():
    import hashlib
    with open(HASHES, "w") as f:
        for p in fixtures():
            ep = expected_path(p)
            f.write(f"{hashlib.sha256(open(ep, 'rb').read()).hexdigest()[:16]}  {os.path.relpath(ep, FIX)}\n")


def expected_path(p):
    return p[:-5] + ".expected.json"


def diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                yield f"{path}/{k}: added {json.dumps(b[k])[:120]}"
            elif k not in b:
                yield f"{path}/{k}: removed (was {json.dumps(a[k])[:120]})"
            else:
                yield from diff(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from diff(x, y, f"{path}[{i}]")
    elif a != b:
        yield f"{path}: was {json.dumps(a)[:120]}, now {json.dumps(b)[:120]}"


def run_one(p):
    import pipeline
    fx = json.load(open(p))
    return fx, pipeline.run(fx)


def main(argv):
    update = "--update" in argv
    pdf_dir = argv[argv.index("--pdf") + 1] if "--pdf" in argv else None
    changed = 0
    for p in fixtures():
        name = os.path.relpath(p, FIX)
        fx, r = run_one(p)
        got = norm(r)
        ep = expected_path(p)
        if update or not os.path.exists(ep):
            rebuilt = not update
            with open(ep, "w") as f:
                json.dump(got, f, indent=1, sort_keys=True)
                f.write("\n")
            want = frozen_hashes().get(os.path.relpath(ep, FIX))
            if rebuilt and want:
                import hashlib
                if not hashlib.sha256(open(ep, "rb").read()).hexdigest().startswith(want):
                    changed += 1
                    print(f"CHANGED {name}: rebuilt snapshot differs from the frozen hash")
        else:
            lines = list(diff(json.load(open(ep)), got))
            if lines:
                changed += 1
                print(f"CHANGED {name}")
                for l in lines[:40]:
                    print("   ", l)
        if pdf_dir:
            import pipeline
            sys.path.insert(0, os.path.join(pipeline.ROOT, "irs-pdf-output", "calc"))
            import fill_pdf
            stem = "ours_" + os.path.basename(p)[:-5]
            if name.startswith("ats-2025"):
                stem = "ours_ats-2025-" + os.path.basename(p)[:-5]
            fill_pdf.fill_return(r, fx["facts"], 2025, os.path.join(pdf_dir, stem), stem)
    if update:
        write_hashes()
    print(f"{len(fixtures())} households, {changed} changed")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
