"""Download a tax year's IRS PDFs into forms/<year>/ and record each file's URL and sha256 in maps/<year>/maps.json.

    python download.py 2026                 # every form listed in maps/2025/maps.json, for 2026
    python download.py 2026 f8863 f2441     # only these

Annual forms come from https://www.irs.gov/pub/irs-prior/<name>--<year>.pdf once the year is over (the IRS posts
the year's final revision there in January). Before that, the current-year copy is at /pub/irs-pdf/<name>.pdf.
Forms revised less often than yearly (for example 7203 Rev. 12-2022, 8582-CR Rev. 12-2024) are not in irs-prior
under the year: they are fetched from /pub/irs-pdf/ and saved under the year's name, with the revision recorded.
Nothing is overwritten: a file already present with a different sha256 stops the run.
Run it where irs.gov is reachable. irs.gov may refuse requests without a browser user agent; this sends one.
"""
import hashlib, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (tax-skills irs-forms downloader)"}


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            data = r.read()
        return data if data[:5] == b"%PDF-" else None
    except Exception:
        return None


def main(year, names):
    prev = os.path.join(HERE, "maps", str(year - 1), "maps.json")
    path = os.path.join(HERE, "maps", str(year), "maps.json")
    mp = json.load(open(path)) if os.path.exists(path) else {"tax_year": year, "sources": {"forms": {}}, "forms": {}}
    if not names:
        names = sorted(n.split("--")[0] for n in json.load(open(prev))["sources"]["forms"])
    os.makedirs(os.path.join(HERE, "forms", str(year)), exist_ok=True)
    for n in names:
        fn = f"{n}--{year}.pdf"
        dest = os.path.join(HERE, "forms", str(year), fn)
        tries = [f"https://www.irs.gov/pub/irs-prior/{fn}", f"https://www.irs.gov/pub/irs-pdf/{n}.pdf"]
        url, data = next(((u, d) for u in tries for d in [fetch(u)] if d), (None, None))
        if not data:
            print(f"{n}: not found at {tries}"); continue
        sha = hashlib.sha256(data).hexdigest()
        if os.path.exists(dest) and hashlib.sha256(open(dest, "rb").read()).hexdigest() != sha:
            sys.exit(f"{fn}: already present with a different sha256; move it aside to replace it")
        open(dest, "wb").write(data)
        entry = {"url": url, "sha256": sha}
        if "irs-pdf/" in url:
            entry["note"] = "current revision from irs-pdf; check the revision date printed on the form before mapping"
        mp["sources"]["forms"][fn] = entry
        print(f"{n}: {url} {sha[:16]}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(mp, open(path, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2:])
