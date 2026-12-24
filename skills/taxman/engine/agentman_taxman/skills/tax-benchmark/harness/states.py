"""Frozen state returns. Every state skill's test households (skills/<state>/tests/data) go through the federal pipeline
and every state return they need, and each return's figures are checked against fixtures/states-2025-sha256.txt.

  python states.py            compare; prints each changed return, exits 1 on any change
  python states.py --update   rewrite the hashes (only after checking the change)

The hash covers every line and schedule and which questions and exclusions came up, not the wording of notes.
In the packaged engine the households are in fixtures/states-2025 (scripts/build_engine.py copies them there).
"""
import glob, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FIX = os.path.join(HERE, "..", "fixtures")
PACKED = os.path.join(FIX, "states-2025")
HASHES = os.path.join(FIX, "states-2025-sha256.txt")


def households():
    """[(name, path)], name being <state skill>/<household>."""
    import pipeline
    if os.path.isdir(PACKED):
        paths = glob.glob(os.path.join(PACKED, "*", "*.json"))
        return sorted((os.path.relpath(p, PACKED)[:-5].replace(os.sep, "/"), p) for p in paths)
    paths = glob.glob(os.path.join(pipeline.ROOT, "*", "tests", "data", "*.json"))
    paths = [p for p in paths if not os.path.basename(p).startswith("tax_table_")]      # a state's published table, not a household
    return sorted((p.split(os.sep)[-4] + "/" + os.path.basename(p)[:-5], p) for p in paths)


def figures(r):
    import snapshot
    keep = {k: v for k, v in r.items() if k not in ("notes", "open_items", "out_of_scope")}
    keep["asks"] = [o.get("gap_id") for o in r["open_items"]]
    keep["excludes"] = [o.get("item") for o in r["out_of_scope"]]
    return snapshot.norm(keep)


def compute(from_w2s, SC):
    """{"<state skill>/<household> <state>": hash} for every return."""
    import pipeline
    out = {}
    for name, p in households():
        f = json.load(open(p))
        fed = pipeline.run({"tax_year": 2025, "facts": from_w2s(f)})
        done = {}
        for st in SC.states_for(f):
            r = done[st["state"]] = SC.run_state(st, f, fed, 2025, done)
            s = json.dumps(figures(r), sort_keys=True)
            out[f"{name} {st['state']}"] = hashlib.sha256(s.encode()).hexdigest()[:16]
    return out


def frozen():
    return {k: h for h, k in (l.split(None, 1) for l in open(HASHES).read().split("\n") if l.strip())} if os.path.exists(HASHES) else {}


def changed(got):
    want = frozen()
    return sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))


def main(argv):
    import pipeline
    sys.path.insert(0, os.path.join(pipeline.ROOT, "taxman", "engine"))
    from agentman_taxman import cli
    got = compute(cli.from_w2s, cli.state_common())
    bad = changed(got)
    if "--update" in argv:
        with open(HASHES, "w") as f:
            f.writelines(f"{h}  {k}\n" for k, h in sorted(got.items()))
    for k in bad:
        print("CHANGED", k)
    print(f"{len(got)} state returns, {len(bad)} changed")
    return 1 if bad and "--update" not in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
