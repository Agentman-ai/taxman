"""Builds the self-contained engine inside skills/taxman/engine/agentman_taxman/skills from the form skills and evals.

The form skills under skills/ are the single source of truth. This copies their calc/ and rules/ code, the IRS PDFs
and filler, and the benchmark (harness, fixtures, frozen hashes) into the taxman skill, so the taxman skill works on
its own: uploaded as one skill to claude.ai, attached alone to an agent, or installed with pip from a release tag.

    python scripts/build_engine.py          rebuild the copy
    python scripts/build_engine.py --check  exit 1 if the copy is out of date (run in CI before every release)
"""
import filecmp, os, shutil, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(REPO, "skills")
YEAR = "2025"
DEST = os.path.join(SKILLS, "taxman", "engine", "agentman_taxman", "skills")
SKIP_SKILLS = {"taxman", "taxman-intake", "taxman-review"}
# SKILL.md is left out so skill importers that scan the repo find each skill once, in skills/<slug>.
# The engine never reads SKILL.md.
IGNORE = shutil.ignore_patterns("SKILL.md", "__pycache__", ".pytest_cache", "tests", "test_*.py", "*.expected.json", "results", "integration")


def sources():
    for d in sorted(os.listdir(SKILLS)):
        if d not in SKIP_SKILLS and os.path.isdir(os.path.join(SKILLS, d)):
            yield d, os.path.join(SKILLS, d)
    yield "tax-benchmark", os.path.join(REPO, "evals", YEAR)   # the engine's `verify` reruns these


def build(dest):
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    for name, src in sorted(sources(), key=lambda x: x[0] != "tax-benchmark"):
        shutil.copytree(src, os.path.join(dest, name), ignore=IGNORE)
        data = os.path.join(src, "tests", "data")
        if os.path.isdir(data):                        # state skills' test households, which `verify` reruns too
            shutil.copytree(data, os.path.join(dest, "tax-benchmark", "fixtures", "states-2025", name), ignore=shutil.ignore_patterns("tax_table_*"))


def same(a, b):
    c = filecmp.dircmp(a, b, ignore=["__pycache__"])
    return not (c.left_only or c.right_only or c.diff_files or c.funny_files) and all(
        same(os.path.join(a, s), os.path.join(b, s)) for s in c.common_dirs)


if __name__ == "__main__":
    if "--check" in sys.argv:
        tmp = os.path.join(REPO, ".engine-check")
        build(tmp)
        ok = same(tmp, DEST)
        shutil.rmtree(tmp)
        print("engine copy is current" if ok else "engine copy is out of date: run python scripts/build_engine.py")
        sys.exit(0 if ok else 1)
    build(DEST)
    print(f"built {DEST}")
