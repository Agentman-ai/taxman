"""Checks cross-references between skills: related-skills entries, skill names mentioned in SKILL.md and provenance.md,
files a SKILL.md points to, and the folders calc code loads from. Exit 1 on any broken reference."""
import glob, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)
SKILLS = {d for d in os.listdir("skills") if os.path.isfile(f"skills/{d}/SKILL.md")}
NAME = r"(?<![\w/.-])((?:form|schedule)-[0-9a-z]+(?:-[a-z0-9]+)?)(?![\w.-])"
FUTURE = re.compile(r"/2026/")   # instructions for adding next year's forms may name folders that don't exist yet
OK_FILES = {"facts.json", "result.json", "review.json", "filed.json", "compare.json", "estimate.json", "SKILL.md", "DISCLAIMER.md", "intake.md", "review.md", "maps.json"}
bad = []
for d in sorted(SKILLS):
    s = open(f"skills/{d}/SKILL.md").read()
    fm, body = s.split("---")[1], s.split("---", 2)[2]
    m = re.search(r"related-skills:(.*?)(\n[a-z_-]+:|\Z)", fm, re.S)
    for r in re.findall(r"(?:slug:\s*|\"|- )([a-z0-9-]+)", m.group(1)) if m else []:
        if r not in SKILLS and r != "slug":
            bad.append(f"{d}: related-skills names missing skill '{r}'")
    for p in [f"skills/{d}/SKILL.md", f"skills/{d}/provenance.md"]:
        if os.path.exists(p):
            for r in set(re.findall(NAME, open(p).read())):
                if r not in SKILLS:
                    bad.append(f"{p}: mentions missing skill '{r}'")
    for f in set(re.findall(r"`((?:calc|rules|tests|forms|maps|tools)/[^`\s]+)`", body)):
        if not any(c in f for c in "*<{") and not FUTURE.search("/" + f) and not os.path.exists(f"skills/{d}/{f}"):
            bad.append(f"{d}: SKILL.md points to missing file {f}")
    for f in set(re.findall(r"`([a-z_]+\.(?:json|md|py))`", body)) - OK_FILES:
        if not glob.glob(f"skills/{d}/**/{f}", recursive=True):
            bad.append(f"{d}: SKILL.md points to missing file {f}")
for p in glob.glob("skills/*/calc/*.py"):
    for r in re.findall(r'"([a-z0-9]+(?:-[a-z0-9]+)+)", "calc"', open(p).read()):
        if r not in SKILLS:
            bad.append(f"{p}: loads code from missing skill '{r}'")
print("\n".join(bad) or "all cross-references resolve")
sys.exit(1 if bad else 0)
